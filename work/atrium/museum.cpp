// Offline renderer for the survey of the saved Bedrock layout.
// DDA traversal, per-block UV quads, diffuse occlusion and indoor / outdoor light.
#include <vector>
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <atomic>
#include <thread>
#include <cstring>
using namespace std;
constexpr int SY=72,DZ=SY;
static int SX=640,SZ=320,DX=SZ*SY,COUNT=SX*SZ*SY;
extern "C" __declspec(dllexport) void grid_size(int x,int z){
 SX=x;SZ=z;DX=SZ*SY;COUNT=SX*DX;
}
constexpr float INF=1.e17f;
struct V{
 float x=0,y=0,z=0;
 V(){} V(float a,float b,float c):x(a),y(b),z(c){}
 inline float& operator[](int i){return (&x)[i];}
 inline V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 inline V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 inline V operator*(float c)const{return {x*c,y*c,z*c};}
 inline V operator/(float c)const{return (*this)*(1.f/c);}
 inline V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 inline V operator-()const{return {-x,-y,-z};}
};
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V norm(V a){return a/sqrtf(max(dot(a,a),1.e-18f));}
inline V lerp(V a,V b,float t){return a+(b-a)*t;}
inline float sat(float a){return max(0.f,min(a,1.f));}
inline float smooth(float a){float s=sat(a);return s*s*(3-2*s);}
struct Mat{int kind,light,first,n;};
struct T{int w,h,start;};
struct Q{V o,u,v,n;float s0,t0,s1,t1,s2,t2;int image,twoside;};
struct Rgba{uint8_t r,g,b,a;};
static uint16_t* field;
static Mat *mat;
static T* images;
static Rgba* pixels;
static vector<Q> faces;
static vector<uint8_t> block,sky,occ;
static int upper=72;
static V sun,clearBlue,lowSky,solar;
static float light=1,exposure=1,fog=.002f,weather=0;
static uint32_t hash32(uint32_t i){
 i^=i>>16;i*=0x7feb352d;i^=i>>15;i*=0x846ca68b;return i^(i>>16);
}
static inline float uniform(uint32_t &h){h^=h<<13;h^=h>>17;h^=h<<5;return (h>>8)*.000000059604644775390625f;}
static inline int index(int x,int y,int z){return x*DX+z*DZ+y;}
inline bool in(int x,int y,int z){return (unsigned)x<SX&&(unsigned)z<SZ&&(unsigned)y<upper;}
inline V reciprocal(V d){return {fabsf(d.x)<1.e-9f?INF:1/d.x,fabsf(d.y)<1.e-9f?INF:1/d.y,fabsf(d.z)<1.e-9f?INF:1/d.z};}
struct March{
 int x,y,z,sx,sy,sz,side;
 float tx,ty,tz,dx,dy,dz,entry;
 bool enter(V o,V d){
  V inv=reciprocal(d);
  float a=0,b=INF;int axis=0;
  for(int k=0;k<3;k++){
   float limit=float(k==0?SX:k==1?upper:SZ);
   if(fabsf(d[k])<1.e-9){if(o[k]<0||o[k]>=limit)return false;continue;}
   float near1=-o[k]*inv[k],far1=(limit-o[k])*inv[k];
   if(near1>far1)swap(near1,far1);
   if(near1>a){a=near1;axis=k;}
   b=min(b,far1);
  }
  if(b<=a)return false;
  V from=o+d*(a+.00007f);
  x=max(0,min(SX-1,int(from.x)));y=max(0,min(upper-1,int(from.y)));z=max(0,min(SZ-1,int(from.z)));
  entry=a;side=a>0?(axis*2+int(d[axis]<0)):-1;
  sx=(d.x<0)?-1:1;sy=(d.y<0)?-1:1;sz=(d.z<0)?-1:1;
  dx=fabsf(inv.x);dy=fabsf(inv.y);dz=fabsf(inv.z);
  tx=dx<INF?(float(x+(sx>0))-o.x)*inv.x:INF;
  ty=dy<INF?(float(y+(sy>0))-o.y)*inv.y:INF;
  tz=dz<INF?(float(z+(sz>0))-o.z)*inv.z:INF;
  return true;
 }
 inline float exitT(){return min(tx,min(ty,tz));}
 inline void step(){
  if(tx<=ty&&tx<=tz){entry=tx;tx+=dx;x+=sx;side=(sx<0);}
  else if(ty<=tz){entry=ty;ty+=dy;y+=sy;side=2+(sy<0);}
  else{entry=tz;tz+=dz;z+=sz;side=4+(sz<0);}
 }
};
static void spread(vector<uint8_t>&grid,vector<int>&seeds){
 const int nb[]={DX,-DX,DZ,-DZ,1,-1};
 for(size_t a=0;a<seeds.size();a++){
  int i=seeds[a];int strength=grid[i];
  if(strength<=1)continue;
  int y=i%SY,z=(i%DX)/SY;
  for(int d=0;d<6;d++){
   const int j=i+nb[d];
   if(j<0||j>=COUNT||grid[j]>=strength-1||occ[j]==255)continue;
   if((d==2&&z==SZ-1)||(d==3&&!z)||(d==4&&y==upper-1)||(d==5&&!y))continue;
   int lev=strength-1-(occ[j]>=100);
   if(grid[j]<lev){grid[j]=lev;if(lev>1)seeds.push_back(j);}
  }
 }
}
static void lighting(){
 sky.assign(COUNT,0);block.assign(COUNT,0);occ.assign(COUNT,0);
 vector<int> emit,outer;
 for(int x=0;x<SX;x++)for(int z=0;z<SZ;z++){
  int skyl=15;
  for(int y=upper-1;y>=0;y--){
   int i=index(x,y,z);Mat b=mat[field[i]];
   if(b.kind==1){skyl=0;occ[i]=255;}
   if(b.kind==5){skyl=max(0,skyl-2);occ[i]=172;}
   if(b.kind==3){skyl=max(0,skyl-2);occ[i]=50;}
   if(b.kind==2){skyl=max(0,skyl-1);occ[i]=74;}
   if(b.kind==4){occ[i]=22;}
   sky[i]=skyl;
   if(b.light){block[i]=b.light;emit.push_back(i);}
  }
 }
 for(int i=DX+DZ;i<COUNT-DX-DZ;i++){
  if(sky[i]<2)continue;
  if(sky[i]-1>min(min(sky[i-DX],sky[i+DX]),min(sky[i-DZ],sky[i+DZ])))outer.push_back(i);
 }
 spread(block,emit);spread(sky,outer);
}
extern "C" __declspec(dllexport) void bake(uint16_t* v,Mat* m,T* atlas,Rgba* rgba,float* polys,int n,int h){
 field=v;mat=m;images=atlas;pixels=rgba;upper=min(h,SY);faces.resize(n);
 for(int i=0;i<n;i++){
  float *p=polys+i*17;
  V a{p[3],p[4],p[5]},b{p[6],p[7],p[8]};
  Q& f=faces[i];f.o={p[0],p[1],p[2]};f.n=norm(cross(b,a));
  f.u=a/dot(a,a);f.v=b/dot(b,b);
  f.s0=p[9];f.t0=p[10];f.s1=p[11];f.t1=p[12];f.s2=p[13];f.t2=p[14];f.image=int(p[15]);f.twoside=int(p[16]);
 }
 lighting();
}
inline Rgba colorAt(const Q& f,float a,float b){
 T t=images[f.image];
 int u=int((f.s0+a*f.s1+b*f.s2)*t.w);
 int v=int((f.t0+a*f.t1+b*f.t2)*t.h);
 return pixels[t.start+min(t.h-1,max(0,v))*t.w+min(t.w-1,max(0,u))];
}
struct Hit{V n;float dist;Rgba c;};
inline bool hit(Mat b,V lo,V d,int side,float t0,float t1,Hit& out){
 if(b.kind!=2&&side>=0){
  const Q& f=faces[b.first+side];
  V p=lo+d*t0-f.o;
  Rgba c=colorAt(f,dot(p,f.u),dot(p,f.v));
  if(c.a<10)return false;
  out={f.n,t0,c};return true;
 }
 bool got=false;
 out.dist=t1+.0012f;
 for(int id=b.first;id<b.first+b.n;id++){
  const Q& f=faces[id];
  float dn=dot(f.n,d);
  if(dn>-.000003f&&(!f.twoside||dn<.000003f))continue;
  V rel=lo-f.o;
  float t=-dot(f.n,rel)/dn;
  if(t<max(.00001f,t0-.0012f)||t>out.dist)continue;
  V p=rel+d*t;
  float i=dot(p,f.u),j=dot(p,f.v);
  if(i<-.0001f||i>1.0001f||j<-.0001f||j>1.0001f)continue;
  Rgba c=colorAt(f,i,j);
  if(c.a<12)continue;
  got=true;out={dn<0?f.n:-f.n,t,c};
 }
 return got;
}
static inline float shadow(V o,V d,float limit){
 March m;
 if(!m.enter(o,d))return 1;
 float bit=1;
 while(in(m.x,m.y,m.z)&&m.entry<limit){
  auto id=field[index(m.x,m.y,m.z)];
  if(id){
   const Mat b=mat[id];
   if(b.kind==1)return 0;
   if(b.kind==5){bit*=.38f;if(bit<.08f)return .04f;}
   if(b.kind==4)bit*=.86f;
   if(b.kind==2){
    Hit r;
    if(hit(b,o-V(float(m.x),float(m.y),float(m.z)),d,m.side,m.entry,m.exitT(),r)&&r.dist<limit){
     if(r.c.a>=220)return 0;
     bit*=1-r.c.a*.0025f;
    }
   }
  }
  m.step();
 }
 return bit;
}
// Interpolate light across the vertices on the outward side of a surface.
// Solid samples contribute ambient occlusion, never zero-valued light.
static inline V irradiance(V p){
 p=p-V(.5f,.5f,.5f);
 int x=int(floorf(p.x)),y=int(floorf(p.y)),z=int(floorf(p.z));
 if(x<0||x>=SX-1||z<0||z>=SZ-1||y<0||y>=upper-1)return {1,0,0};
 p=p-V(float(x),float(y),float(z));
 float w=0,u=0,v=0,q=0;
 int start=index(x,y,z);
 for(int a=0;a<2;a++)for(int c=0;c<2;c++)for(int b=0;b<2;b++){
  int k=start+a*DX+c*DZ+b;
  float t=(a?p.x:1-p.x)*(b?p.y:1-p.y)*(c?p.z:1-p.z);
  q+=t*occ[k];
  if(occ[k]<255||block[k]==15){w+=t;u+=t*sky[k];v+=t*block[k];}
 }
 return {u/max(.01f,w*15),v/max(.01f,w*15),q/255};
}
float wave(float x,float y){
 return sinf(x+.6f*sinf(y*.6f))+cosf(y-.5f*cosf(1.3f*x))*.64f+sinf(x*2.5f-y*1.7f)*.32f;
}
V skyline(V d){
 float h=sat(d.y);
 V color=lerp(lowSky,clearBlue,smooth(h*1.95f));
 if(h>.025f){
  float u=d.x/(h+.10f),v=d.z/(h+.10f);
  float cl=wave(u*2.45f+62,v*3.22f)+wave(u*5-4,v*7)*.37f+wave(u*12,v*16)*.13f;
  color=lerp(color,V(1.17f,1.12f,1)*(.32f+.69f*light),smooth((cl-.47f)*.87f)*smooth(h*7)*.65f);
 }
 color=color+V(1,.83,.56)*(.34f*powf(max(0.f,dot(d,sun)),12)+.46f*powf(max(0.f,dot(d,sun)),76))*light;
 return color;
}
static V sample(V o,V d,uint32_t& seed,int quality){
 March m;
 V rgb;float left=1,dist=0;
 if(m.enter(o,d)){
  int lastKind=0,layers=0;
  while(in(m.x,m.y,m.z)){
   const int cell=index(m.x,m.y,m.z);
   const int id=field[cell];
   if(!id){lastKind=0;m.step();continue;}
   const Mat b=mat[id];
   if(lastKind==b.kind&&(b.kind==3||b.kind==4)){m.step();continue;}
   lastKind=b.kind;
   Hit h;
   if(!hit(b,o-V(float(m.x),float(m.y),float(m.z)),d,m.side,m.entry,m.exitT(),h)){m.step();continue;}
   V pos=o+d*h.dist;
   V tex=V(h.c.r,h.c.g,h.c.b)*(1.f/255);
   float alpha=h.c.a*(1.f/255);
   const V n=h.n;
   V energy=irradiance(pos+n*(b.kind==2?.18f:.501f));
   const float skyFactor=energy.x,lantern=energy.y,corner=energy.z;
   const float angle=max(0.f,dot(n,sun));
   V out=pos+n*.003f;
   float direct=0;
   if(angle>.0001f&&light>.05f&&skyFactor>.025f){
    V wobble=V(uniform(seed)-.5f,uniform(seed)-.5f,uniform(seed)-.5f);
    direct=shadow(out,sun+wobble*(quality?.022f:.005f),190)*angle;
   }
   float ao=1;
   if(quality&&b.kind!=3&&b.kind!=4){
    for(int k=0;k<quality;k++){
     float cz=uniform(seed)*2-1,theta=6.2831853f*uniform(seed);
     float len=sqrtf(max(.0f,1-cz*cz));
     V hemi=norm(n+V(len*cosf(theta),cz,len*sinf(theta)));
     ao-=(1-shadow(out,hemi,.38f+uniform(seed)*2.45f))*.4f/quality;
    }
   }
   ao*=1-(b.kind==2?.17f:.39f)*corner;
   float top=.85f+.15f*n.y+.05f*n.x;
   float base=.45f*top*ao;
   float skyl=top*skyFactor*ao;
   V factor=V(.97f,.80f,.675f)*base+V(.52f,.64f,.82f)*skyl*(.26f+.74f*light);
   factor=factor+V(1.f,.70f,.36f)*((.91f+.68f*weather)*lantern*lantern*(.44f+.56f*ao));
   factor=factor+solar*(direct*light*(.51f+ao*.49f));
   if(b.kind==5)factor=factor+V(.09f,.14f,.03f)*light;
   V lit=tex*tex*factor;
   if(b.light){
    float glow=(b.light*.071f)*max(0.f,(tex.x+tex.y+tex.z)*.46f-.28f);
    lit=lit+tex*V(1.42f,1.04f,.61f)*(glow*glow);
   }
   if(b.kind==3){
    float fres=.12f+.57f*powf(1-fabsf(dot(d,n)),3);
    lit=lerp(lit,V(.40f,.64f,.73f)*(.24f+skyFactor*.76f),fres+wave(pos.x*3,pos.z*6)*.032f);
   }else if(b.kind==4&&alpha<.2f)lit=lit+V(.14f,.22f,.23f);
   rgb=rgb+lit*(alpha*left);left*=1-alpha;
   if(layers==0 || alpha>.58f)dist=h.dist;
   if(left<.012f||++layers>14)break;
   m.step();
  }
 }
 if(left>.012f){
  V bg=skyline(d);
  if(d.y<-.0001f){
   float t=max(0.f,-o.y/d.y);
   V p=o+d*t;
   bg=lerp(V(.22f,.315f,.104f)*(.88f+.06f*wave(.17f*p.x,.26f*p.z)),lowSky,smooth(t/330));
  }
  rgb=rgb+bg*left;
 }
 float haze=1-expf(-fog*max(0.f,dist-5));
 return lerp(rgb,lowSky,haze*.75f);
}
extern "C" __declspec(dllexport) void camera(float *arr,int W,int H,int aa,int quality,int threads,float *buf){
 V eye{arr[0]+160,arr[1]+2,arr[2]+160},look{arr[3]+160,arr[4]+2,arr[5]+160};
 V ahead=norm(look-eye),rt=norm(cross(ahead,V(0,1,0))),up=cross(rt,ahead);
 float focus=arr[6],ortho=arr[7],bias=arr[8];
 light=arr[9];exposure=arr[10];fog=arr[11];weather=1-light;
 sun=norm(V(arr[12],arr[13],arr[14]));
 clearBlue=lerp(V(.027f,.045f,.12f),V(.25f,.54f,.79f),light);
 lowSky=lerp(V(.22f,.17f,.27f),V(.96f,.90f,.79f),light);
 solar=lerp(V(1.7f,.48f,.18f),V(1.04f,.85f,.65f),light);
 atomic<int> line{0};
 auto worker=[&](){
  int y;
  while((y=line.fetch_add(1))<H){
   for(int x=0;x<W;x++){
    V c;uint32_t seed=hash32(x+y*W+13)|1;
    for(int u=0;u<aa;u++)for(int v=0;v<aa;v++){
     const float a=aa==1?.5f:uniform(seed)*.84f+.08f,b=aa==1?.5f:uniform(seed)*.84f+.08f;
     float dx=(x+(u+a)/aa-W*.5f)/H,dy=.5f-(y+(v+b)/aa)/H+bias;
     V offset=rt*dx+up*dy;
     if(ortho<0){
      const float a=dx*3.14159265f,b=dy*3.14159265f;
      V d=(ahead*cosf(a)+rt*sinf(a))*cosf(b)+up*sinf(b);
      c=c+sample(eye,d,seed,quality);
     }else c=c+sample(ortho>0?eye+offset*ortho:eye,ortho>0?ahead:norm(ahead+offset*focus),seed,quality);
    }
    c=c*(exposure/(aa*aa));int i=(y*W+x)*3;
    buf[i]=c.x;buf[i+1]=c.y;buf[i+2]=c.z;
   }
  }
 };
 vector<thread> team;for(int j=1;j<threads;j++)team.emplace_back(worker);
 worker();for(auto& th:team)th.join();
}
