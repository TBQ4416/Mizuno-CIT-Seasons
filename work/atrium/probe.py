from baker import *
code="""import {system,world,BlockPermutation,BlockTypes,Player} from "@minecraft/server";
system.afterEvents.scriptEventReceive.subscribe(e=>{
 if(e.id!=='atlas:probe')return;
 let dim=world.getDimension("overworld"), r=[];
 let types=BlockTypes.getAll();
 for(let b of types){
  if(!b.id.startsWith('minecraft:'))continue;
  try{const p=BlockPermutation.resolve(b.id);r.push([b.id.substring(10),p.type.id.substring(10),p.getAllStates()]);}catch{}
 }
 while(r.length)console.log("VOX "+JSON.stringify(r.splice(0,3)));
 console.log("SEASONS PLAYER "+Object.getOwnPropertyNames(Player.prototype).filter(x=>/usic|eleport/.test(x)));
 console.log('SEASONS DONE');
})"""
def go(s):
 s.command('scriptevent atlas:probe');s.until('SEASONS DONE',30)
 r={}
 for l in s.lines:
  if 'VOX ' in l:
   for k,a,v in json.loads(l.split('VOX ')[1]):r[k]=[a,v]
 print('Vanilla lookup',len(r))
 save(WORK/'vanilla.json',r)
Session(startworld('registry',code)).run(go)

