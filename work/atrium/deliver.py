"""Produce clean shareable files, keeping 1.2.5 and the input pack immutable."""
from common import *
import tempfile
def archiveTree(tree):
 return sorted([(f,f.relative_to(tree).as_posix())for f in tree.rglob('*')if f.is_file()],key=lambda rec:rec[1])
def zipfiles(files,saveAs=None,level=6):
 f=saveAs or io.BytesIO()
 with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=level)as z:
  for p,k in files:
   assert not (k.startswith('/')or '\\'in k or '..'in Path(k).parts or ':'in k)
   assert not k.endswith(('.writing','.tmp','.pyc'))
   if type(p)is bytes:z.writestr(k,p)
   else:z.write(p,k)
 if saveAs is None:return f.getvalue()
def checkzip(p):
 with zipfile.ZipFile(io.BytesIO(p)if type(p)is bytes else p)as z:
  assert len(z.namelist())==len(set(n.lower() for n in z.namelist()))
  assert not z.testzip()
  for n in z.namelist():
   assert not n.startswith('/') and '\\' not in n and '..'not in Path(n).parts
  return len(z.namelist())
def retired_files(parts):
 # The historical fixture also contained 4 command pairs for each large variant.
 commands={f'functions/mzc/assemble/{k}_{n}.mcfunction' for k in parts for n in range(4)}
 commands.update(f'functions/mzc/large/{d}{k}.mcfunction' for k in parts for d in ('','east/','north/','west/'))
 meshes={f'models/blocks/mzc/{k}_full{i}{suffix}.geo.json' for k,cells in parts.items()
         for i in range(1,len(cells)+1)
         for suffix in (('','_r1','_r2','_r3') if k.startswith('painting_') else ('',))}
 assert (len(commands),len(meshes))==(72,91)
 return commands,meshes

def regular_only(doc):
 # Compare against precisely the original piece-zero variant at every yaw.
 b=doc['minecraft:block']
 b['description']['states'].pop('mzc:piece')
 regular=[]
 for perm in b['permutations']:
  cond=perm['condition'].removesuffix(" && q.block_state('mzc:piece') == 0")
  if 'mzc:piece' not in cond:
   regular.append({**perm,'condition':cond})
 b['permutations']=regular
 return doc

def wall_addon():
 from wallcheck import verify
 import vaseart, leafart, railcheck, momentart, alchemyart
 import gardenart, pondart, postart, posecheck
 creek={}
 for art,ids in [(gardenart,gardenart.HINTS),(pondart,pondart.HINTS),(postart,postart.COUNTS)]:
  art.generate(check=True)
  assert not set(ids).intersection(creek)
  creek.update(dict.fromkeys(ids,art))
 assert len(creek)==37 and creek.keys()<=read(WORK/'HINTS.json').keys()
 import orchardart, stoveart, kitchenart
 hints=read(WORK/'HINTS.json')
 for art in (orchardart,stoveart,kitchenart):
  art.generate(check=True)
  assert not art.HINTS.keys() & creek.keys()
  assert art.HINTS.items() <= hints.items()
  creek.update(dict.fromkeys(art.HINTS,art))
 assert len(creek)==37+35
 import handcraftart, wayfinderart, voyageart
 for art in (handcraftart,wayfinderart,voyageart):
  art.generate(check=True)
  assert not art.HINTS.keys() & creek.keys()
  assert art.HINTS.items() <= hints.items()
  creek.update(dict.fromkeys(art.HINTS,art))
 assert len(creek)==37+35+39
 import winterart, sodaart, lanternart
 market={}
 for art in (winterart,sodaart,lanternart):
  art.generate(check=True)
  assert art.HINTS.keys().isdisjoint(creek.keys() | market.keys())
  assert art.HINTS.items() <= hints.items()
  market.update(dict.fromkeys(art.HINTS,art))
 assert len(market)==44
 import chalkart, topiaryart, beatart, storyart, peekart, pupart, bubblesart, keepsakeart
 for art in (chalkart,topiaryart,beatart,storyart,peekart,pupart,bubblesart,keepsakeart):
  art.generate(check=True)
  assert art.HINTS.keys().isdisjoint(creek.keys() | market.keys())
  assert art.HINTS.items() <= hints.items()
  market.update(dict.fromkeys(art.HINTS,art))
 assert len(market)==44+26+33
 import canvasart, drawerart, shopart, homeart
 for art in (canvasart,drawerart,shopart,homeart):
  art.generate(check=True)
  assert art.HINTS.keys().isdisjoint(creek.keys() | market.keys())
  assert art.HINTS.items() <= hints.items()
  market.update(dict.fromkeys(art.HINTS,art))
 assert len(market)==44+26+33+233
 momentart.generate(check=True)
 alchemyart.generate(check=True)
 posecheck.verify()
 leafart.generate(check=True)
 from leafcheck import verify as check_leaves
 check_leaves()
 railcheck.generate()
 vaseart.generate(check=True)
 from vasecheck import verify as check_vases
 check_vases()
 import sys
 sys.path.insert(0,str(ROOT/'tools'))
 import project
 verify()
 packs=project.load_packs(include_seasons=False)
 # A rolled decoration keeps its original unrolled permutations and all old yaw values.
 parts=read(WORK/'SPECIAL.json')
 commands,meshes=retired_files(parts)
 changed=[]
 with zipfile.ZipFile(previous_addon('1.2.8')) as old:
  for key,prefix in project.ADDON.items():
   with zipfile.ZipFile(io.BytesIO(old.read(key))) as prev:
    retired=commands if prefix.startswith('behavior_packs/') else meshes
    assert retired<=set(prev.namelist()) and retired.isdisjoint(packs[prefix])
    for name in prev.namelist():
     if name in retired:continue
     if name.endswith('/'):continue
     payload=packs[prefix][name]
     if name=='scripts/ctm.js' or name.startswith(('textures/blocks/','models/blocks/')):
      assert payload==prev.read(name),name
     if not name.startswith('blocks/') or payload==prev.read(name):continue
     doc=json.loads(payload)
     if name.startswith('blocks/je_') and name.endswith(('_fence.json','_fence_gate.json')):
      assert railcheck.upgrade(json.loads(prev.read(name)))==doc,name
      continue
     # Winter and the studio include wall decorations. Remove just the interaction before
     # comparing with the 1.2.8 baseline and checking the wall transforms.
     if Path(name).stem in market:
      doc=market[Path(name).stem].strip(doc)
      if doc==json.loads(prev.read(name)):continue
     if Path(name).stem in creek:
      assert creek[Path(name).stem].strip(doc)==json.loads(prev.read(name)),name
      continue
     if Path(name).stem in (*momentart.COUNTS, *momentart.HANDLERS):
      assert momentart.strip(doc)==json.loads(prev.read(name)),name
      continue
     if Path(name).stem in vaseart.VASES:
      assert vaseart.strip(doc)==json.loads(prev.read(name)),name
      continue
     baseline=json.loads(prev.read(name))
     if Path(name).stem in parts:
      baseline=regular_only(baseline)
      if doc==baseline:continue
     b=doc['minecraft:block']
     assert b['description']['states']['mzc:turn'].pop()==4
     assert 'mzc:wall_view' in b['permutations'].pop()['components']
     if Path(name).stem in leafart.FORMS:leafart.strip(b)
     if name in ['blocks/painting_decor_32'+suffix+'.json' for suffix in ('','a','b')]:
      assert b['description']['states'].pop('mzc:wall_roll')==list(range(16))
      for _ in range(60):
       assert 'mzc:wall_roll' in b['permutations'].pop()['condition']
     assert doc==baseline,name
     changed.append(name)
 assert len(changed)==438,len(changed)
 number='.'.join(map(str,read(BP/'manifest.json')['header']['version']))
 f=OUT/f'Mizuno_CIT_{number}.mcaddon'
 temp=WORK/'wall-addon.tmp'
 project.make_addon(packs,temp)
 project.verify(packs,temp,None)
 assert checkzip(temp)==2
 os.replace(temp,f)
 save(WORK/'addon.json',dict(bytes=f.stat().st_size,sha256=sha(f),walls=len(changed)))
 print(f,f.stat().st_size,sha(f))
def addon():
 OUT.mkdir(parents=True,exist_ok=True)
 version=read(BP/'manifest.json')['header']['version']
 if version in ([1,2,29],[1,2,30],[1,2,31],[1,2,32],[1,2,33]):return wall_addon()
 assert version==[1,2,8],version
 members=[];data={}
 # All files unrelated to planar glass must be byte-identical to the user's existing 1.2.5.
 with zipfile.ZipFile(ADDON)as baseline:
  for root in [BP,RP]:
   name='mizuno_cit_'+root.name.lower()+'.mcpack'
   with zipfile.ZipFile(io.BytesIO(baseline.read(name)))as before:
    original={i.filename:(i.CRC,i.file_size)for i in before.infolist()if not i.is_dir()}
   content=zipfiles(archiveTree(root),level=9)
   checkzip(content)
   members.append((content,name))
   with zipfile.ZipFile(io.BytesIO(content))as archive:
    after={i.filename:(i.CRC,i.file_size)for i in archive.infolist()}
    assert not original.keys()-after.keys()
    change=sorted(k for k,v in original.items()if v!=after[k])
    new=sorted(after.keys()-original.keys())
    for k in change:
     assert k in ['manifest.json','scripts/ctm.js','texts/zh_CN.lang','texts/en_US.lang','textures/terrain_texture.json'] or re.match('blocks/glass_(?!cyan|bottle)',k),k
    if root==RP:assert set(change)=={'manifest.json','texts/en_US.lang','texts/zh_CN.lang'} and not new
    else:assert len(change)==16 and not new,change
    for key in after:
     if key.endswith('.json'):json.loads(archive.read(key).decode('utf-8-sig'))
    data[root.name]={'files':len(after),'change':change,'new':len(new)}
 f=OUT/'Mizuno_CIT_1.2.8.mcaddon'
 temp=WORK/'addon.tmp'
 zipfiles(members,temp)
 assert checkzip(temp)==2
 os.replace(temp,f)
 data.update(bytes=f.stat().st_size,sha256=sha(f))
 save(WORK/'addon.json',data)
 print(f,f.stat().st_size,sha(f))
if __name__=='__main__':addon()

