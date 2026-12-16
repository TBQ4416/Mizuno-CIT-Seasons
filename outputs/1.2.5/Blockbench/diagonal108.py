# Pure standard library helper, also supplied with Repack.cmd.
import copy,math
def vector(a):return [round(float(x),6) for x in a]
def make_variant(geometry,recipe):
    """Rotate around the local origin of the assembly and keep all original UVs."""
    out=copy.deepcopy(geometry)
    cfg=out['minecraft:geometry'][0]
    cfg['description']['identifier']='geometry.mzc.'+recipe['id']
    cfg.pop('item_display_transforms',None)
    scale,shift,pivot=recipe['scale'],recipe['shift'],recipe['pivot']
    def tr(p):return vector([x*scale+d for x,d in zip(p,shift)])
    for bone in cfg['bones']:
        bone['pivot']=tr(bone.get('pivot',[0,0,0]))
        if 'parent' not in bone:bone['parent']='mzc_rotate'
        for c in bone.get('cubes',[]):
            c['origin']=tr(c['origin'])
            c['size']=vector(v*scale for v in c['size'])
            if 'pivot' in c:c['pivot']=tr(c['pivot'])
            if 'inflate' in c:c['inflate']*=scale
    cfg['bones'].insert(0,dict(name='mzc_rotate',pivot=pivot,rotation=[0,recipe['angle'],0]))
    return out


