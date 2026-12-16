"""Mizuno CIT 本地模型回写器。Python 3.10+，只使用标准库。"""
import json, hashlib, io, zipfile, sys, re, math, traceback, copy
from pathlib import Path
folder = Path(__file__).resolve().parent
addon = folder.parent / "Mizuno_CIT_1.2.5.mcaddon"
def check(ok, msg):
    if not ok: raise ValueError(msg)
def compact(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def vector(a):
    check(len(a)==3 and all(math.isfinite(v) for v in a),'坐标或旋转无效')
    return [round(i,6) for i in a]
def pivot(a):
    return vector([-a[0],a[1],a[2]])
def rotate(a):
    return vector([-a[0],-a[1],a[2]])
def floats(v):return [round(x,6) for x in v]
def as_cube(el, tex, names):
    check(el.get('type','cube')=='cube' and not el.get('box_uv'),'只支持逐面 UV 的立方体')
    a,b=el['from'],el['to']
    size=vector([j-i for i,j in zip(a,b)])
    check(min(size)>=0,'存在负尺寸')
    obj={'origin':vector([-b[0],a[1],a[2]]),'size':size,'uv':{}}
    if any(el.get('rotation',[])):
        obj.update(pivot=pivot(el['origin']),rotation=rotate(el['rotation']))
    if el.get('inflate'):obj['inflate']=el['inflate']
    for side,f in el.get('faces',{}).items():
        ref=f.get('texture',0)
        if ref is None:continue
        if isinstance(ref,str) and not ref.isdigit():ref=next((i for i,t in enumerate(tex) if t.get('uuid')==ref),-1)
        ref=int(ref)
        check(0<=ref<len(tex),'无法识别贴图编号')
        mat=tex[ref]['name']
        check(mat in names,'请保留原始贴图名和材质槽，发现 '+mat)
        u,v,U,V=f['uv']
        if side in ('up','down'):u,v,U,V=U,V,u,v
        uv={'uv':floats([u,v]),'uv_size':floats([U-u,V-v]),'material_instance':'mat'+str(names.index(mat))}
        if f.get('rotation'):uv['uv_rotation']=f['rotation']%360
        obj['uv'][side]=uv
    return obj
def bones(doc,names):
    check(doc['meta']['model_format']=='bedrock_block' and doc['resolution']['width']==doc['resolution']['height']==16,'请保留基岩版方块工程及 16 × 16 UV')
    elements={e['uuid']:e for e in doc['elements']}
    groups={g['uuid']:g for g in doc.get('groups',[])}
    bs=[]; seen=set()
    def visit(group,children,parent=None):
        if group.get('export') is False:return
        bone={'name':'g'+str(len(bs)),'pivot':pivot(group.get('origin',[0,0,0]))}
        if parent:bone['parent']=parent
        if any(group.get('rotation',[])):bone['rotation']=rotate(group['rotation'])
        bs.append(bone)
        for c in children:
            if isinstance(c,dict):
                visit(groups.get(c['uuid'],c),c['children'],bone['name'])
            else:
                check(c not in seen,'重复模型编号')
                seen.add(c)
                el=elements[c]
                if el.get('export') is False:continue
                cube=as_cube(el,doc['textures'],names)
                if cube['uv']:bone.setdefault('cubes',[]).append(cube)
    visit({},doc['outliner'])
    check(any(x.get('cubes') for x in bs),'工程没有可导出的面')
    return bs
def unpack(src):
    with zipfile.ZipFile(src) as z:return {k:z.read(k) for k in z.namelist()}
def pack(d):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for k,data in d.items():z.writestr(k,data)
    return b.getvalue()
def path(n):return 'models/blocks/mzc/'+n+'.geo.json'
def assemble(rp,n,meta):
    if path(n+'_item') not in rp:return
    g=json.loads(rp[path(n+'_item')])
    target=g['minecraft:geometry'][0]
    allbones=[]; k=meta['scale']
    for j in range(meta['count']):
        src=n+('_part'+str(j+1) if j else '')
        bs=json.loads(rp[path(src)])['minecraft:geometry'][0]['bones']
        off=[(j*dv-ct)*k+dest for dv,ct,dest in zip(meta['step'],meta['center'],[0,8,0])]
        def tr(v):return vector([a*k+b for a,b in zip(v,off)])
        for bone in bs:
            if n.startswith('clock_') and bone['name'].startswith('hand_'):continue
            for label in ('name','parent'):
                if label in bone:bone[label]='p'+str(j)+'_'+bone[label]
            bone['pivot']=tr(bone['pivot'])
            for c in bone.get('cubes',[]):
                c['origin']=tr(c['origin'])
                c['size']=vector([x*k for x in c['size']])
                if 'pivot' in c:c['pivot']=tr(c['pivot'])
                if 'inflate' in c:c['inflate']*=k
            allbones.append(bone)
    target['bones']=allbones
    rp[path(n+'_item')]=compact(g)
"""Blockbench 5 • directly editable state models in the 1.2.5 resource pack."""
import struct, zlib, binascii

def png(data):
    # Accept standard and Adam7 PNG images only. Validate structure before writing.
    if data[:8]!=b'\x89PNG\r\n\x1a\n' or len(data)>524288: raise ValueError('请导出为 16 × 16 的 PNG 图像。')
    j=8
    payload=b''
    while j<len(data):
        size=struct.unpack('>I',data[j:j+4])[0]
        key=data[j+4:j+8]
        body=data[j+8:j+8+size]
        if binascii.crc32(key+body)!=struct.unpack('>I',data[j+8+size:j+12+size])[0]:
            raise ValueError('PNG 校验失败')
        if j==8:
            if key!=b'IHDR' or body[:8]!=struct.pack('>II',16,16) or body[12] not in (0,1):
                raise ValueError('连接方块需要 16 × 16 PNG。')
        if key==b'IDAT':payload+=body
        j+=12+size
        if key==b'IEND':
            obj=zlib.decompressobj()
            pixels=obj.decompress(payload,2200)
            if pixels and obj.eof and j==len(data):return data
    raise ValueError('PNG 文件不完整')

def direct(doc,entry,g,bp,rp):

    import copy,json,re
    check(doc['meta']['model_format']=='bedrock_block' and doc['resolution']['width']==doc['resolution']['height']==16,'请保留基岩版方块工程及 16 × 16 UV')
    el={x['uuid']:x for x in doc['elements']}
    groups={x['uuid']:x for x in doc.get('groups',[])}
    result=[]
    used=set()
    slots=entry['slots']
    glass=entry['mode']=='glass'
    original=g['bones']
    def visit(node,parent=None):
        check(isinstance(node,dict),'请将立方体保留在原组中')
        group=groups.get(node['uuid'],node)
        if group.get('export') is False:return
        name=group['name']
        check(re.fullmatch('[a-zA-Z0-9_]+',name) and name not in [b['name'] for b in result],'骨骼名称重复或含特殊字符')
        bone={'name':name,'pivot':pivot(group.get('origin',[0]*3))}
        result.append(bone)
        if parent:bone['parent']=parent
        if any(group.get('rotation',[])):bone['rotation']=rotate(group['rotation'])
        for c in node['children']:
            if isinstance(c,dict):
                visit(c,name)
                continue
            check(c not in used,'重复模型编号')
            used.add(c)
            if el[c].get('export') is False:continue
            cube=as_cube(el[c],doc['textures'],list(slots))
            for side,f in cube['uv'].items():
                f['material_instance']='pane_'+side if glass else list(slots.values())[int(f['material_instance'][3:])]
            if cube['uv']:bone.setdefault('cubes',[]).append(cube)
    for node in doc['outliner']:visit(node)
    count=sum(len(b.get('cubes',[])) for b in result)
    check(0<count<=50,'可导出的立方体数量必须为 1 至 50')
    check({b['name'] for b in original}<={b['name'] for b in result},'请保留原骨骼和名称，以兼容连接或显隐状态')
    if glass:
        # Only UVs may change. Keep culling, shape and face-specific materials.
        norm=copy.deepcopy(result)
        check(len(result)==count==1 and len(result[0]['cubes'][0]['uv'])==6,'请保留连接方块的六个面和唯一立方体')
        norm[0]['cubes'][0]['uv']=original[0]['cubes'][0]['uv']
        check(norm==original,'连接方块只支持修改 UV 和 tiles 下的 PNG，不能移动或改变形状。')
        if result!=original:
            n=entry['base']
            f='blocks/'+n+'.json'
            previous=g['description']['identifier']
            g['description']['identifier']='geometry.mzc.'+n+'_custom'
            check(path(n+'_custom') not in rp and previous.encode() in bp[f],'连接方块材质索引不兼容')
            bp[f]=bp[f].replace(previous.encode(),g['description']['identifier'].encode())
    g['bones']=result
    if 'item_display_transforms' in g and 'gui' in doc.get('display',{}):
        gui=g['item_display_transforms'].setdefault('gui',{})
        src=doc['display']['gui']
        for prop in ('rotation','translation','scale','rotation_pivot','scale_pivot'):
            if prop in src:gui[prop]=vector(src[prop])
        if isinstance(src.get('fit_to_frame'),bool):gui['fit_to_frame']=src['fit_to_frame']


def refresh_leaf_trim(rp,n,g):
    forms=['spruce_leaves_0', 'spruce_leaves_1', 'spruce_leaves_1a', 'birch_leaves_2', 'birch_leaves_2a', 'oak_leaves_2', 'oak_leaves_2a']
    if n not in forms:return
    # The vanilla leaf block occupies the anchor. Rebuild its decorative
    # entity from the same edited source, split into single-texture layers.
    file='models/entity/mzc_leaf.geo.json'
    out=json.loads(rp[file])
    prefix='geometry.mzc.leaf.trim'+str(forms.index(n))+'m'
    for entry in out['minecraft:geometry']:
        ident=entry['description']['identifier']
        if not ident.startswith(prefix):continue
        slot='mat'+ident[len(prefix):]
        bones=copy.deepcopy(g['minecraft:geometry'][0]['bones'])
        for b in bones:
            keep=[]
            for e in b.get('cubes',[]):
                e['uv']={face:{k:v for k,v in uv.items() if k!='material_instance'} for face,uv in e['uv'].items() if uv.get('material_instance')==slot}
                if e['uv']:keep.append(e)
            b['cubes']=keep
        if bones[0]['name']!='root':
            # Attach the rotation animation to a new parent.
            names={b['name'] for b in bones}
            check('root' not in names,'请为外饰模型保留最外层 root 骨骼')
            for b in bones:
                if 'parent' not in b:b['parent']='root'
            bones.insert(0,{'name':'root','pivot':[0,0,0]})
        entry['bones']=bones
    rp[file]=compact(out)

def main():
    index=json.loads((folder/'index.json').read_text(encoding='utf8'))
    files=unpack(addon)
    bpname,rpname='mizuno_cit_bp.mcpack','mizuno_cit_rp.mcpack'
    rp=unpack(io.BytesIO(files[rpname]))
    bp=unpack(io.BytesIO(files[bpname]))
    for part in (bp,rp):
        check(json.loads(part['manifest.json'])['header']['version']==[1,2,5],'请使用配套的 1.2.5 原始包。')
    from diagonal108 import make_variant
    recipes=json.loads((folder/'rotation.json').read_bytes())
    from sliceglass110 import subdivide
    cuts=json.loads((folder/'glass_cuts.json').read_bytes())
    pristine=rp.copy()
    changed=set();count=0
    for rel,entry in index['tiles'].items():
        source=folder/rel
        if not source.is_file():continue
        data=source.read_bytes()
        if hashlib.sha256(data).hexdigest()==entry['sha']:continue
        print('更新连接贴图',rel)
        rp[entry['target']]=png(data)
        count+=1
    for rel,entry in index['files'].items():
        source=folder/rel
        if not source.is_file():continue
        data=source.read_bytes()
        if hashlib.sha256(data).hexdigest()==entry['sha']:continue
        print('更新模型',rel)
        doc=json.loads(data.decode('utf-8-sig'))
        n=entry['base']
        if 'mode' in entry:
            target=entry['target']
            f=path(target)
            g=json.loads(rp[f])
            geo=g['minecraft:geometry'][0]
            direct(doc,entry,geo,bp,rp)
            if entry['mode']=='glass':
                if geo['description']['identifier']=='geometry.mzc.connected_glass':continue
                f=path(n+'_custom')
            rp[f]=compact(g)
            for recipe in recipes.get(target,[]):
                rp[path(recipe['id'])]=compact(make_variant(g,recipe))
            count+=1
            continue
        f=path(source.stem)
        g=json.loads(rp[f])
        # Dynamic hand rigs. Item geometry has a pre-painted pair of hands.
        rig=[m for m in g['minecraft:geometry'][0]['bones'] if m['name'].startswith('hand_') and n.startswith('clock_')]
        body=bones(doc,index['index'][n]['textures'])
        if rig:
            check(len(rig)==37,'时钟指针骨骼不完整')
            check(sum(len(b.get('cubes',[])) for b in body+rig)<=50,'时钟含 37 个手针元件，钟体最多可保留 13 个立方体')
            for m in rig:m['parent']=body[0]['name']
        g['minecraft:geometry'][0]['bones']=body+rig
        if source.stem in cuts:subdivide(g,cuts[source.stem])
        from layers import on_export
        on_export(rp,source.stem,g,folder)
        refresh_leaf_trim(rp,source.stem,g)
        rp[f]=compact(g)
        for recipe in recipes.get(source.stem,[]):
            rotated=make_variant(g,recipe)
            rp[path(recipe['id'])]=compact(rotated)
        base_info=index['index'][n]
        if 'gui' in base_info and source.stem==n:
            gui=copy.deepcopy(base_info['gui'])
            edit=doc.get('display',{}).get('gui',{})
            for prop in ('rotation','translation','scale','rotation_pivot','scale_pivot'):
                if prop in edit:gui[prop]=vector(edit[prop])
            if isinstance(edit.get('fit_to_frame'),bool):gui['fit_to_frame']=edit['fit_to_frame']
            item_path=path(base_info['itemModel'])
            item=json.loads(rp[item_path])
            item['minecraft:geometry'][0].setdefault('item_display_transforms',{})['gui']=gui
            rp[item_path]=compact(item)
        if not re.search(r'_full\d+$',source.stem):changed.add(n)
        count+=1
    if not count:
        print('未检测到已保存的模型修改。请在 Blockbench 中保存原路径的 .bbmodel。')
        return
    def preserve_icon(n):
        # Some inventory previews include per-cube refinements after scaling.
        # Preserve each untouched coordinate. Newly edited axes still export.
        f=path(n+'_item')
        if f not in pristine:return
        def cubes(obj):
            return [c for bone in obj['minecraft:geometry'][0]['bones'] for c in bone.get('cubes',[])]
        original=cubes(json.loads(pristine[f]))
        reference=pristine.copy()
        assemble(reference,n,index['index'][n])
        baseline=cubes(json.loads(reference[f]))
        output=json.loads(rp[f])
        edited=cubes(output)
        if len(original)!=len(baseline) or len(original)!=len(edited):return
        for old,base,new in zip(original,baseline,edited):
            if old['uv'].keys()!=base['uv'].keys() or old['uv'].keys()!=new['uv'].keys():continue
            for key in ('origin','size'):
                for j in range(3):
                    if abs(new[key][j]-base[key][j])<.000005:new[key][j]=old[key][j]
        rp[f]=compact(output)
    for n in changed:
        assemble(rp,n,index['index'][n])
        preserve_icon(n)
        from bedlayers import refresh_bed
        refresh_bed(rp,n)
        from spring import refresh_plush
        refresh_plush(bp,rp,n)
    i=6
    while True:
        out=folder.parent/('Mizuno_CIT_edited_1.2.'+str(i)+'.mcaddon')
        if not out.exists():break
        i+=1
    for k,parts in [(bpname,bp),(rpname,rp)]:
        man=json.loads(parts['manifest.json'])
        for obj in [man['header']]+man['modules']+man['dependencies']:
            if 'uuid' in obj:obj['version']=[1,2,i]
        parts['manifest.json']=compact(man)
        for lang in ('texts/zh_CN.lang','texts/en_US.lang'):
            if lang in parts:parts[lang]=parts[lang].replace(b'1.2.5',('1.2.'+str(i)).encode())
        files[k]=pack(parts)
    with out.open('xb') as fp:fp.write(pack(files))
    print('已更新',count,'个工程。原始包保留。新包位于',out)
if __name__=='__main__':
    try:main()
    except Exception:
        traceback.print_exc()
        print('打包未完成，请检查上方提示。')
        sys.exit(1)
