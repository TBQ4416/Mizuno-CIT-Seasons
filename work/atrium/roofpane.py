"""Caps for the twelve Java 'faces=sides' glass patterns, delivered in 1.2.8.
The old 2-bit vertical state survives.  The two additional 3-bit properties store
only the 47 meaningful planar cases, rather than repeating the full 3D table.
"""
from common import *
from copy import deepcopy
VERSION=[1,2,8]
TABLE=read(D.parent/'life/ctm/table.json')
COLS=[k[6:]for k,r in CAT.items()if r['分类']=='连接花窗'and k!='glass_cyan']
assert len(COLS)==12
A='minecraft:material_instances'
ITEM='minecraft:item_visual'
NB='minecraft:neighbor_change'
props=['mzc:glass_join','mzc:cap_a','mzc:cap_b']
def code(n):return dict(zip(props,[n&3,(n>>2)&7,(n>>5)&7]))
def capmap():
 # Any horizontal pattern with the top and bottom exposed contains a pair
 # of CTM tile numbers, two opposite views of precisely the same aperture.
 mirror={};ids={}
 for mask,(base,ds)in enumerate(TABLE['plans']):
  if mask&3:continue
  for j in range(2**len(ds)):
   up,down=TABLE['rows'][base+j][:2]
   assert mirror.setdefault(up,down)==down
   ids[base+j]=up
 assert len(mirror)==len(ids)==47 and all(mirror[mirror[t]]==t for t in range(47))
 return mirror,ids
mirror,tiles=capmap()
def replace(p,data):
 assert p.resolve().is_relative_to(WINDOW.resolve())
 temp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.writing')
 save(temp,data);os.replace(temp,p)
def corners():
 ensure_baseline()
 sig=[]
 for n in range(47):
  with Image.open(ORIG_RP/f'textures/blocks/mzc/ctm/cyan_{n}.png')as im:
   plane=im.convert('RGBA').getchannel('A')
   sig.append([not plane.getpixel(pt)for pt in [(7,0),(7,15),(0,7),(15,7),(0,0),(15,0),(0,15),(15,15)]])
 assert len(set(map(tuple,sig)))==47
 return sig
def runtime():
 script=(ORIG_BP/'scripts/ctm.js').read_text('utf-8-sig')
 a=script.index('function getIndex(')
 b=script.index('const todo =',a)
 script=script[:a]+'''// The vertical flower pattern and the horizontal fanlight are independent.
const caps = '''+js(tiles)+''';
const capStates = [verticalState, "mzc:cap_a", "mzc:cap_b"];
function getIndex(full, same) {
    let mask=0;
    for (let i=0;i<6;i++) if (same(faces[i])) mask |= 1<<i;
    const vertical=mask & 3;
    // Both caps are hidden in the middle of a solid stack.
    if (!full && vertical===3) return vertical;
    const [base,diagonal]=plans[full ? mask : mask & 60];
    let value=base;
    for (let i=0;i<diagonal.length;i++) if (same(diagonal[i])) value+=1<<i;
    return full ? value : vertical + (caps[value]<<2);
}

'''+script[b:]
 a=script.index('        if (perm.getState(verticalState)')
 b=script.index('    }',a)
 script=script[:a]+'''        const stored=perm.getState(capStates[0])+(perm.getState(capStates[1])<<2)+(perm.getState(capStates[2])<<5);
        if (stored===index) return true;
        perm=perm.withState(capStates[0],index&3).withState(capStates[1],(index>>2)&7).withState(capStates[2],(index>>5)&7);
'''+script[b:]
 # Planar neighbours including all four diagonals are relevant, as well as
 # the two vertical neighbours. Full blocks also inspect vertical diagonals.
 script=script.replace('const count = full ? offsets.length : 2;', 'const count = offsets.length;')
 script=script.replace('i<count;i++) queue(dim,shift(p,offsets[i]));','i<count;i++) if (full || i<6 || offsets[i][1]===0) queue(dim,shift(p,offsets[i]));')
 script=script.replace('if (fullTiles.has(id)) for (const d of faces)', 'for (const d of faces)')
 assert 'i<6 || offsets' in script
 script=script.replace('import { system }','import { system, world, BlockVolume }')
 # If a previously unconnected cap is joined, visit the four direct horizontal neighbours.
 # The stored value changes first. A healthy cap never propagates again.
 script=script.replace('    let perm = block.permutation;', '    let perm = block.permutation, extend=false;')
 token='        if (stored===index) return true;\n        perm=perm.withState(capStates[0]'
 assert token in script
 script=script.replace(token,'        if (stored===index) return true;\n        extend=stored<4 && index>=4;\n        perm=perm.withState(capStates[0]')
 token='    block.setPermutation(perm);'
 assert script.count(token)==1
 script=script.replace(token,token+"""
    if (extend) for(let j=2;j<6;j++){
        const np=shift(p,faces[j]),adj=dim.getBlock(np);
        if(adj?.typeId===id)consider(dim,np);
    }""")
 script=script.replace('const plans =','/** @type {Array<[number,number[][]]>} */\nconst plans =')
 script=script.replace('const shift =','/** @param {number[]} delta */\nconst shift =').replace('const shift = (p,[x,y,z]) => ({x:p.x+x,y:p.y+y,z:p.z+z});','const shift = (p,delta) => ({x:p.x+delta[0],y:p.y+delta[1],z:p.z+delta[2]});')
 # The installed 2.10.0 declarations omit the optional notification. All direct
 # edits and the 1.2.5 survey run independently of this extra callback.
 token='    blockComponentRegistry.registerCustomComponent("mzc:ctm",{'
 assert token in script and script.rstrip().endswith('    });\n});')
 script=script.replace(token,"""    /** @type {import('@minecraft/server').BlockCustomComponent & {onNeighborChanged: (event: {block: import('@minecraft/server').Block, dimension: import('@minecraft/server').Dimension, getChanges: () => {previousPermutation: import('@minecraft/server').BlockPermutation, blockPermutation: import('@minecraft/server').BlockPermutation}[]}) => void}} */
    const hooks={""")
 script=script.rstrip()[:-len('    });\n});')]+'    };\n    blockComponentRegistry.registerCustomComponent("mzc:ctm",hooks);\n});\n'
 script+='\n'+(D/'legacy.js').read_text('utf-8-sig')+'\n'
 replace(BP/'scripts/ctm.js',script)
def original_ends():
 # Retain every 1.2.7 state. An existing roof can be retextured on load
 # without a scan or world edit. In a grid the original upright strips run
 # from north to south. An east-west row rotates the entire pane as a unit.
 assert TABLE['labels']==['up','down','north','south','west','east']
 out={}
 for mask in range(0,64,4):
  base,diagonals=TABLE['plans'][mask]
  ns,ew=(mask>>2)&3,(mask>>4)&3
  ends=ns or ew
  entry=([3,0,2,1][ends],[3,2,0,1][ends],not ns and bool(ew))
  for j in range(1<<len(diagonals)):
   assert out.setdefault(tiles[base+j],entry)==entry
 assert len(out)==47
 return out
ends=original_ends()
def updated(col):
 path=f'blocks/glass_{col}.json';src=read(ORIG_BP/path);block=src['minecraft:block']
 orig=deepcopy(block['components'][A])
 st=block['description']['states']
 assert list(st)==props[:1]
 st[props[1]]=list(range(8));st[props[2]]=list(range(6))
 block['components'][NB]={'neighbor_directions':TABLE['labels']}
 def mats(join,tile):
  side=f'mzc_ctm_{col}_{[3,0,2,1][join]}'
  top,bottom,_=ends[tile]
  top,bottom=f'mzc_ctm_{col}_{top}',f'mzc_ctm_{col}_{bottom}'
  return {k:{**v,'texture':top if k=='pane_up'else bottom if k=='pane_down'else side}for k,v in orig.items()}
 block['permutations']=[]
 assert orig==mats(0,0)
 for t in range(47):
  for join in range(3 if t else 4):
   if not t and not join:continue
   expr=' && '.join(f"q.block_state('{prop}') == {n}"for prop,n in code((t<<2)+join).items() if join!=3 or prop==props[0])
   components={A:mats(join,t)}
   if ends[t][2]:components['minecraft:transformation']={'rotation':[0,90,0]}
   block['permutations'].append({'condition':expr,'components':components})
 assert len(block['permutations'])==141
 assert block['components'][ITEM]==read(ORIG_BP/path)['minecraft:block']['components'][ITEM]
 replace(BP/path,src)
def build():
 # Never regenerate the 1.2.8 fixture over source files or a previous run.
 if WINDOW.is_relative_to(DEV_PACKS) or WINDOW.is_relative_to(REF.resolve()):
  raise ValueError(f'Protected pack directory: {WINDOW}')
 if WINDOW.exists() and any(WINDOW.iterdir()):
  raise FileExistsError(f'Choose a fresh MZC_PACK_ROOT for the rebuild: {WINDOW}')
 ensure_baseline()
 for b,p in ((ORIG_BP,BP),(ORIG_RP,RP)):
  shutil.copytree(b,p)
  m=read(b/'manifest.json')
  for x in [m['header'],*m['modules'],*m.get('dependencies',[])]:
   if x.get('uuid'):x['version']=VERSION
  replace(p/'manifest.json',m)
  for x in (b/'texts').glob('*.lang'):
   replace(p/'texts'/x.name,x.read_bytes().replace(b'1.2.5',b'1.2.8'))
 runtime()
 # All 95 glass tiles already belong to the upstream pack. Neither the
 # images nor terrain_texture.json are generated, transformed or extended.
 for c in COLS:updated(c)
 print('updated',len(COLS),'colours using original CTM 0, 1, 2 and 3')
 assert read(ORIG_BP/'manifest.json')['header']['version']==[1,2,5]
 assert 'mzc:cap_a' not in (ORIG_BP/'scripts/ctm.js').read_text('utf8')
if __name__=='__main__':
 if not os.environ.get('MZC_PACK_ROOT'):
  WINDOW=(WORK/'rebuild128').resolve()
  BP,RP=WINDOW/'BP',WINDOW/'RP'
 build()
 print('Rebuilt 1.2.8 in',WINDOW)

