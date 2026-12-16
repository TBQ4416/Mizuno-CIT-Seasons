from baker import *
def clone(key,src=None,experiment=False):
 w=newdir(key)
 src=src or last('twilight')
 shutil.copytree(src/'db',w/'db')
 level(w/'level.dat',src/'level.dat');save(w/'levelname.txt',TITLE)
 staging=w/'behavior_packs/guide'
 shutil.copytree(D/'guide',staging)
 if experiment:simulate(w)
 stack(w,{'guide':None,'mzc':BP},{'score':D/'score','mzc':RP,'mizuno':WORK/'mizuno'})
 return w
def simulate(w):
 f=w/'level.dat'
 n=nbt(f);n['experiments']=nbt(D.parent/'bed121/lab.dat')['experiments']
 dest=io.BytesIO();n.write(dest,byteorder='little')
 save(f,struct.pack('<II',10,len(dest.getvalue()))+dest.getvalue())
 p=w/'behavior_packs/guide'
 m=read(p/'manifest.json')
 m['dependencies'].append({'module_name':'@minecraft/server-gametest','version':'1.0.0-beta'})
 save(p/'manifest.json',m)
 f=p/'scripts/main.js'
 save(f,f.read_text('utf-8-sig')+'\nimport "./lab.js";\n')
 save(p/'scripts/lab.js',(D/'lab.js').read_text('utf-8-sig'))
def sim(w,case='all'):
 def go(s):
  if case=='rays':
   for x in [-96,0]:
    for z in [-96,0]:s.command(f'tickingarea add {x} 0 {z} {x+95} 120 {z+95} a{x}b{z} true')
  else:s.command('tickingarea add -10 0 -10 12 100 23 centre true')
  time.sleep(2)
  s.command('scriptevent seasons:verify '+case)
  s.until('SEASONS SUCCESS',140)
  s.command('tickingarea remove_all')
  time.sleep(.5)
 issues=Session(w,'lab').run(go)
 print('issues',issues[:3])
if __name__=='__main__':sim(clone('lab',None,True),sys.argv[1]if len(sys.argv)>1 else 'all')
