from legacycheck import *
from glasslab import testtable
def build():
 w=last("oldpane")
 nw=newdir("rejoin")
 shutil.copytree(w/"db",nw/"db")
 for k in ["level.dat","levelname.txt"]:shutil.copy2(w/k,nw/k)
 f=nw/"level.dat";n=nbt(f);n["experiments"]=nbt(D.parent/"bed121/lab.dat")["experiments"]
 dest=io.BytesIO();n.write(dest,byteorder="little")
 save(f,struct.pack("<II",10,len(dest.getvalue()))+dest.getvalue())
 shutil.copytree(w/'behavior_packs/builder',nw/'behavior_packs/builder')
 mf=nw/'behavior_packs/builder/manifest.json'
 m=read(mf);m['dependencies'].append({'module_name':'@minecraft/server-gametest','version':'1.0.0-beta'});save(mf,m)
 imp='import {spawnSimulatedPlayer} from "@minecraft/server-gametest";\nimport {GameMode} from "@minecraft/server";\n'
 hook="""
 const p=spawnSimulatedPlayer({x:16.5,y:89,z:16.5,dimension:d()},"ReturningGuest",GameMode.Creative);
 for(let j=0;j<ids.length;j+=2){
    p.teleport({x:15.5,y:89+8*j,z:15.5});
    await wait(27);
 }
 await wait(15);
 """
 test=imp+script.replace("await wait(85);",hook)
 test=test.replace("if(joined(t)>0)report.already++;",'''
 const dirs=[[0,-1],[0,1],[-1,0],[1,0],[-1,-1],[1,-1],[-1,1],[1,1]];
 const mask=dirs.reduce((v,[u,w],k)=>v+((x+u>=14&&x+u<=18&&z+w>=14&&z+w<=18)?1<<k:0),0);
 if(joined(t)===expected[mask][0])report.already++;''').replace("const ids=","const expected="+js(testtable()['expected'])+";\\nconst ids=".replace("\\n","\n"))
 save(nw/'behavior_packs/builder/scripts/main.js',test)
 stack(nw,dict(builder=None,mzc=BP),dict(mzc=RP))
 return nw
if __name__=='__main__':
 w=build()
 verify('updated',w)
 r=read(WORK/'legacy_updated.json')
 print(r,flush=True)
 assert r['already']==r['after']==r['match']==r['count']==300 and r['vertical']==12

