from pathlib import Path
from functools import lru_cache
import sys,os,json,csv,io,zipfile,hashlib,re,collections,struct,uuid,math,random,shutil,subprocess
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
ROOT=D.parent.parent
RELEASE=ROOT/'outputs/1.2.5'
GALLERY=RELEASE/'Mizuno_Gallery_1.2.5.mcworld'
ADDON=RELEASE/'Mizuno_CIT_1.2.5.mcaddon'
INPUTS=D/'inputs'
SOURCE=INPUTS/'original.mcpack'
BDS=ROOT/'work/server/dedicated'
WORK=D/'build';WORK.mkdir(exist_ok=True)
REF=WORK/'base125'
ORIG_BP=REF/'BP'
ORIG_RP=REF/'RP'
# MZC_PACK_ROOT can point at a separate historical reconstruction.
DEV_PACKS=(ROOT/'packs').resolve()
WINDOW=(D/(os.environ.get('MZC_PACK_ROOT') or DEV_PACKS)).resolve()
BP=WINDOW/'BP'
RP=WINDOW/'RP'
OUT=ROOT/'outputs/水野四季馆'
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def save(p,data):
 p=Path(p);p.parent.mkdir(exist_ok=True,parents=True)
 if isinstance(data,bytes):p.write_bytes(data)
 else:p.write_text(data if isinstance(data,str) else js(data),'utf-8')
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.read_bytes()).hexdigest()
BASE_SHA256='5d7765a341f67619e959dfa5ed871a6af821fe71df1c66d25edbc4306fc73e10'
def previous_addon(version):
 """Read a missing historical build from the local checkout without restoring it to outputs."""
 assert version in ('1.2.8','1.2.9','1.2.10')
 path=OUT/f'Mizuno_CIT_{version}.mcaddon'
 if path.is_file():return path
 blob='HEAD:'+path.relative_to(ROOT).as_posix()
 return io.BytesIO(subprocess.check_output(['git','show',blob],cwd=ROOT))

def ensure_baseline():
 """Unpack the pinned 1.2.5 fixture only for migration tests and legacy builds."""
 import tempfile
 stamp=REF/'archive.sha256'
 if REF.exists():
  if (stamp.is_file() and stamp.read_text('ascii').strip()==BASE_SHA256
      and all((d/'manifest.json').is_file() for d in (ORIG_BP,ORIG_RP))):
   return
  raise RuntimeError(f'Incomplete or stale baseline cache: {REF}')
 data=ADDON.read_bytes()
 if sha(data)!=BASE_SHA256:
  raise ValueError(f'Unexpected 1.2.5 archive: {ADDON}')
 # Commit a complete pair of packs in one rename. A partial extraction never
 # becomes the input to a later run. Only ordinary files are written.
 with tempfile.TemporaryDirectory(dir=WORK) as tmp, zipfile.ZipFile(io.BytesIO(data)) as outer:
  stage=Path(tmp)/'base125'
  for folder in ('BP','RP'):
   root=stage/folder
   bundle=outer.read(f'mizuno_cit_{folder.lower()}.mcpack')
   with zipfile.ZipFile(io.BytesIO(bundle)) as pack:
    for entry in pack.infolist():
     name=entry.filename
     if entry.is_dir():continue
     if ':' in name or '\\' in name or any(p in ('','.','..') for p in name.split('/')):
      raise ValueError(f'Unsafe pack path: {name}')
     dest=root/name
     dest.parent.mkdir(parents=True,exist_ok=True)
     with dest.open('xb') as f:f.write(pack.read(entry))
   if read(root/'manifest.json')['header']['version']!=[1,2,5]:
    raise ValueError(f'Unexpected {folder} version in {ADDON}')
  (stage/stamp.name).write_text(BASE_SHA256+'\n','ascii')
  stage.rename(REF)
def rows(p):return list(csv.DictReader(p.read_text('utf-8-sig').splitlines()))
CAT={r['方块 ID'].split(':')[1]:r for r in rows(RELEASE/'Mizuno_Catalog.csv')}
for k,r in CAT.items():
 if r['分类']=='连接花窗' and k!='glass_cyan':
  r['用法']='同色上下叠放延长侧面花纹，单块使用 3 号图，两块用 2、0，三块用 2、1、0。平铺时顶底也沿同色长条使用原图，双向相邻优先南北，东西单排自动转向。'
groups=collections.defaultdict(list)
for k,r in CAT.items():groups[r['分类']].append(k)
@lru_cache(None)
def bp(k):return read(BP/'blocks'/f'{k}.json')['minecraft:block']
if __name__=='__main__':
 ensure_baseline()
 with zipfile.ZipFile(SOURCE) as z:
  print(z.testzip(),len(z.namelist()),sha(SOURCE),z.namelist()[:5])
  for f in z.namelist():
   if f.lower().endswith('manifest.json'):print(f,z.read(f).decode('utf-8-sig')[:1200])
  print(collections.Counter(x.split('/')[0]for x in z.namelist()).most_common(26))
 with zipfile.ZipFile(GALLERY) as z:
  print(z.read('behavior_packs/guide/manifest.json').decode())
  g=z.read('behavior_packs/guide/scripts/main.js').decode()
  save(WORK/'original.js',g)
  print('original',len(g),[s[:60]for s in g.splitlines()if len(s)>1000][:12])
 print(len(CAT),collections.Counter(r['放置方式'] for r in CAT.values()).most_common(10))
 for i,(g,ks)in enumerate(groups.items()):print(i,g,len(ks),','.join(dict.fromkeys(re.sub(r'_\d+[a-z]*$','',k) for k in ks))[:300])
 print('in BP only',set(f.stem for f in (BP/'blocks').glob('*.json'))-CAT.keys())
 print('not in BP',CAT.keys()-set(f.stem for f in (BP/'blocks').glob('*.json')))
 print('Original src hash',sha(ADDON),(REF/'archive.sha256').read_text())

sys.path.insert(0,str(D/'libs'))
