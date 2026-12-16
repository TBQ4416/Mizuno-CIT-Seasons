"""Apply a saved subdivision plan to the original, editable cuboids.
All UV coordinates are interpolated in a face's local axes. New or
substantially changed faces remain untouched instead of applying stale UVs."""
import copy

def subdivide(model,plan):
    cubes=[(b,c) for b in model['minecraft:geometry'][0]['bones'] for c in b.get('cubes',[])]
    if len(cubes)!=len(plan):
        print('元件数量改变，保留编辑后的几何，不套用原玻璃分面布局。')
        return
    for bone in model['minecraft:geometry'][0]['bones']:
        if 'cubes' in bone:bone['cubes']=[]
    for (bone,c),recipe in zip(cubes,plan):
        dest=bone['cubes']
        if sorted(c['uv'])!=recipe['sides'] or any(c['uv'][s].get('uv_rotation',0)!=v for s,v in recipe['rotation'].items()):
            dest.append(c)
            continue
        for low,high,faces in recipe['parts']:
            part=copy.deepcopy(c)
            part['origin']=[round(o+l*d,6) for o,l,d in zip(c['origin'],low,c['size'])]
            part['size']=[round(o+h*d,6)-start for o,h,d,start in zip(c['origin'],high,c['size'],part['origin'])]
            part['size']=[round(x,6) for x in part['size']]
            part['uv']={}
            for side,(a,b,x,y) in faces.items():
                f=copy.deepcopy(c['uv'][side])
                u,v=f['uv']
                w,h=f['uv_size']
                f['uv']=[round(u+w*a,6),round(v+h*b,6)]
                f['uv_size']=[round(w*(x-a),6),round(h*(y-b),6)]
                part['uv'][side]=f
            dest.append(part)

