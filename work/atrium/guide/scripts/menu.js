import {system, world} from "@minecraft/server";
import {ActionFormData, ModalFormData} from "@minecraft/server-ui";
import {CATALOG, CATEGORIES, NOTES, ROOMS, HALLS, TRACKS} from "./data.js";
import {COMPASS, prop, put, tip, tell, here, volume, fixed, soundtrack, give, marks, count, recent, remember, badge, go, back, studio, memory, CODA, CODA_TRACK, LISTEN, reprise, exitCoda} from "./visit.js";

const icons="textures/items/";
const open=new Set();
const pageSize=10;
export const idFor=new Map(CATALOG.map((r,i)=>[r[0],i+1]));
const trial=[628,444,518,182,639,1,34,807,221,42,32,451,521,206,123,31];
const kits=[
 ["日常互动","装床、剪刀、放入树叶、挂告示牌","bed_pink",["bed","shears","oak_leaves","oak_sign","apple","clock","mzc:rotator","mzc:wall_rotator"]],
 ["彩球与树叶","贴合面自动隐藏，两把杖都能旋转，剪刀取叶","shears",[["mzc:spruce_leaves_1",4],"mzc:spruce_leaves_0","mzc:spruce_leaves_1a","mzc:oak_leaves_2",["oak_leaves",8],"shears","mzc:rotator","mzc:wall_rotator"]],
 ["花器与鲜花","持花插入或换花，空手取回","seeds_wheat",["mzc:terracotta_0","mzc:terracotta_1","mzc:terracotta_4b","mzc:flower_pot_1","poppy","red_tulip","cornflower","sunflower"]],
 ["玩偶合奏","不同玩偶喜欢不同的小礼物","snowball",["noteblock","carrot","wheat","wheat_seeds","snowball","music_disc_cat","gunpowder"]],
 ["咖啡与书桌","咖啡杯、吐司机、打字机和地球仪","book_writable",["mzc:milk_bucket_4a","mzc:bread_6","mzc:book_and_quill_3","mzc:cartography_table_1a","mzc:clock_0","mzc:oak_log_1"]],
 ["建造材料","木料、屋瓦、墙面、灯具和连纹玻璃","brick",[["oak_planks",64],["spruce_stairs",64],["dark_oak_log",64],["white_terracotta",64],["smooth_sandstone",64],["lantern",16],["mzc:glass_cyan",32]]],
 ["连纹窗与栅栏","青色无缝玻璃、连纹陶瓦、云杉栅栏和门","door_spruce",[["mzc:glass_cyan",64],["mzc:glass_light_blue",24],["mzc:terracotta",32],["mzc:je_spruce_fence",32],["mzc:je_spruce_fence_gate",4]]],
 ["花窗天顶","蓝紫、琥珀、浅绿、绯红和白框玻璃，可横铺看接缝","amethyst_shard",[["mzc:glass_blue",32],["mzc:glass_purple",32],["mzc:glass_orange",32],["mzc:glass_lime",32],["mzc:glass_red",32],["mzc:glass_light_gray",32]]],
 ["试装小样","落地、壁挂、悬吊与展示","item_frame",["mzc:bed_0","mzc:torch_1","mzc:item_frame_0","mzc:oak_sign_1","mzc:poppy_0","mzc:rabbit_hide_1","mzc:spruce_leaves_0"]]
];
export function findRows(term,category=0,interactive=false){
 const raw=String(term??"").trim().toLowerCase().slice(0,85).replace(/^mzc:/,"");
 const words=raw.split(/\s+/),num=/^#?\d+$/.test(raw)?Number(raw.replace("#","")):0;
 const found=[];
 for(let j=0;j<CATALOG.length;j++){
  const r=CATALOG[j];
  if(category&&r[3]!==category-1||interactive&&!r[16])continue;
  if(num?num===j+1:words.every(w=>(r[0]+" "+r[1]+" "+r[2]+" "+CATEGORIES[r[3]]+" "+ROOMS[r[6]]+" "+HALLS[r[5]][0]+" "+r[16]).toLowerCase().includes(w))){
   found.push(j+1);
  }
 }
 const rank=i=>CATALOG[i-1][0]===raw||CATALOG[i-1][1]===raw?0:1;
 return raw?found.sort((a,b)=>rank(a)-rank(b)):found;
}
function after(p,fn){
 if(!p.isValid)return;
 system.run(()=>{if(p.isValid)invoke(p,fn);});
}
export function invoke(p,fn){
 if(!p.isValid||open.has(p.id))return;
 open.add(p.id);
 Promise.resolve().then(()=>fn(p)).catch(e=>{
  if(p.isValid){tell(p,"§7请先关掉其他界面，再点一次指南针。");console.warn("[Seasons menu] "+String(e));}
 }).finally(()=>open.delete(p.id));
}
export function closePlayer(id){open.delete(id);}
async function choose(p,title,body,rows){
 const f=new ActionFormData().title(title).body(body);
 for(const [s,icon]of rows)if(icon)f.button(s,icons+icon);else f.button(s);
 const res=await f.show(p);
 if(!p.isValid||res.canceled)return;
 const fn=rows[res.selection]?.[2];if(fn)after(p,fn);
}
/** @type {[string,string,Function]} */
const home=["返回导览","book_normal",main];
async function locate(i,p){
 const r=CATALOG[i-1];
 if(!r)return;
 remember(p,i);
 if(await go(p,[r[1],[r[10],64,r[11]],r.slice(12,15)]))tip(p,"§e"+r[1]+"   §f"+ROOMS[r[6]]+(r[16]?"   §a"+r[16]:""));
}
export async function main(p,focus=0){
 const n=here(p), inBuild=n===9, listening=n===CODA;
 const rows=[];
 if(listening)rows.push(
  ["音乐 · "+(volume(p)?volume(p)+"%":"已静音")+"\n音量与停播","record_cat",music],
  ["从头重播\n"+CODA_TRACK[1],"record_cat",reprise],
  ["返回羊毛合奏厅","door_spruce",exitCoda]
 );
 if(focus&&CATALOG[focus-1])rows.push(["查看 · "+CATALOG[focus-1][1]+"\n实物位置、领取与用法","item_frame",p=>details(p,focus)]);
 if(inBuild)rows.push([memory(p)?"返回刚才的参观位置":"返回花时中庭","door_spruce",back]);
 else rows.push(["筑梦庭院 · 自由建造\n128 × 128 格，记住当前位置","brick",studio]);
 rows.push(
  ["九馆地图 · "+count(p)+" / 9\n传送到展区与小店","map_filled",mapMenu],
  ["搜索展品 · "+CATALOG.length+" 款\n找实物、领同款","spyglass",search],
  ["人气互动与最近看过","book_written",favorites]
 );
 if(!listening)rows.push(["音乐 · "+(volume(p)?volume(p)+"%":"已静音")+"\n"+(fixed(p)<0?"随展区切换":"单曲循环"),"record_cat",music]);
 rows.push(
  ["材料与互动用品","bundle",kit],
  ["参观设置 · 时间与提示","clock_item",settings],
  ["初次参观指南","paper",guide]
 );
 const body=listening?"§b"+LISTEN[0]+"§r  ·  《"+CODA_TRACK[1]+"》"+CODA_TRACK[2]+"\n空手点黑白键可以弹琴。离开听音室后恢复原有选曲。":
  HALLS[n][1]+HALLS[n][0]+"§r  ·  "+(inBuild?"潜行用指南针点方块，回到参观处。":"潜行用指南针点方块，直达自由建造区。");
 return choose(p,"水野四季馆",body,rows);
}
async function mapMenu(p){
 /** @type {Array<[string,string,Function]>} */
 const rows=HALLS.slice(0,9).map(([name,_,text,icon],j)=>[(marks(p)&(1<<j)?"已访  ":"")+name+"\n"+text.split(" · ").slice(0,2).join(" · "),icon,p=>wing(p,j)]);
 if(count(p)===9&&!prop(p,"badge",false))rows.unshift(["领取九馆纪念星","nether_star",badge]);
 rows.push(["筑梦庭院 · 自由建造","brick",studio],home);
 return choose(p,"旅程 · "+count(p)+" / 9","北   春芽温室   晴潮鱼市   麦香食街\n      彩陶花窗   花时中庭   琥珀工坊\n南   初雪玩具   织光旅舍   暮色书院\n\n走遍九馆，可领取纪念星。",rows);
}
function wing(p,j){
 const [n,_,bio,icon,gate,sites]=HALLS[j];
 return choose(p,n,bio+"\n配乐《"+TRACKS[j][1]+"》",[
  ["到达展区入口",icon,p=>go(p,gate)],
  ...sites.map(t=>[t[0],"door_wood",p=>go(p,t)]),
  ["馆内展品","book_written",p=>results(p,n,CATALOG.map((a,b)=>a[5]===j?b+1:0).filter(Boolean),0,p=>wing(p,j))],
  ["返回九馆地图","map_filled",mapMenu]
 ]);
}
export async function search(p){
 const f=new ModalFormData().title("查找展品").textField("名称、关键词、编号或方块 ID","如 咖啡、628、rabbit_hide_1")
  .dropdown("分类",["全部 "+CATEGORIES.length+" 类",...CATEGORIES],{defaultValueIndex:0})
  .toggle("只列出有互动提示的款式",{defaultValue:false})
  .submitButton("查看结果");
 const res=await f.show(p);
 if(!p.isValid||res.canceled)return;
 const [term,group,flag]=res.formValues;
 const items=findRows(term,Number(group),Boolean(flag));
 const name=String(term).trim().replace(/§./g,"").slice(0,16)||CATEGORIES[Number(group)-1]||"全部展品";
 if(items.length===1)after(p,p=>details(p,items[0],search));
 else after(p,p=>results(p,name,items,0,search));
}
function results(p,name,items,page=0,parent=search){
 const pages=Math.max(1,Math.ceil(items.length/pageSize)),first=page*pageSize;
 const rows=items.slice(first,first+pageSize).map(i=>{
  const r=CATALOG[i-1];
  return ["#"+i+"  "+r[1]+"\n"+HALLS[r[5]][0]+" · "+ROOMS[r[6]],HALLS[r[5]][3],p=>details(p,i,p=>results(p,name,items,page,parent))];
 });
 if(page<pages-1)rows.push(["下一页","paper",p=>results(p,name,items,page+1,parent)]);
 if(page>0)rows.push(["上一页","paper",p=>results(p,name,items,page-1,parent)]);
 rows.push(["返回上一级","map_empty",parent],home);
 return choose(p,name,items.length?items.length+" 款    "+(page+1)+" / "+pages+" 页":"没有找到。可试试更短的关键词。",rows);
}
function details(p,i,parent=main){
 const r=CATALOG[i-1],item=CATALOG[r[4]-1];
 const hint=NOTES[r[15]]||r[16]||"可以领到背包，带去筑梦庭院试摆。";
 const note="§7#"+i+"   mzc:"+r[0]+"§r\n"+HALLS[r[5]][0]+" · "+ROOMS[r[6]]+"\n位置 "+r.slice(7,10).join("  ")+"  ·  "+r[17]+"\n\n"+hint;
 const take=p=>{remember(p,i);return give(p,["mzc:"+item[0]]);};
 return choose(p,r[1],note,[
  ["前往展品","map_filled",p=>locate(i,p)],
  ["领取"+(i===r[4]?"同款":"主款")+"\n"+item[1],"bundle",take],
  [here(p)===9?"回到试装木亭并领取":"领取并前往筑梦庭院","brick",p=>{if(take(p))studio(p);}],
  ["返回上一级","paper",parent],home
 ]);
}
function favorites(p){
 const rec=recent(p),rows=[];
 if(rec.length)rows.push(["最近看过 · "+rec.length,"clock_item",p=>results(p,"最近看过",rec,0,favorites)]);
 rows.push(...trial.map(i=>[CATALOG[i-1][1]+"\n"+CATALOG[i-1][16].slice(0,20),HALLS[CATALOG[i-1][5]][3],p=>details(p,i,favorites)]));
 return choose(p,"动手试一试","点选展品查看用法，或传送到它旁边。",[...rows,home]);
}
export async function music(p){
 const vol=volume(p),f=fixed(p);
 if(here(p)===CODA){
  const res=await new ModalFormData().title(LISTEN[0]+" · 音乐")
   .slider("参观音量  ·  0 为静音",0,100,{defaultValue:vol,valueStep:5})
   .toggle("暂时停播  ·  取消后从头播放",{defaultValue:prop(p,"codaStopped",false)})
   .submitButton("保存设置").show(p);
  if(!p.isValid||res.canceled||here(p)!==CODA)return;
  const [v,stop]=res.formValues;
  put(p,"volume",Number(v));put(p,"codaStopped",Boolean(stop));
  soundtrack(p);
  tell(p,!v?"展馆配乐已静音。":stop?"已停播，点右侧的重播牌可从头播放。":"§e《"+CODA_TRACK[1]+"》 "+v+"%");
  return;
 }
 const panel=new ModalFormData().title("四季馆 · 音乐")
 .slider("音量  ·  0 为静音",0,100,{defaultValue:vol,valueStep:5})
 .dropdown("播放方式",["随展区自动切换",...TRACKS.map((t,k)=>HALLS[k][0]+" · "+t[1])],{defaultValueIndex:f+1})
 .toggle("显示展区标题与曲名",{defaultValue:prop(p,"headings",true)})
 .submitButton("保存并播放");
 const res=await panel.show(p);
 if(!p.isValid||res.canceled||here(p)===CODA)return;
 const [v,fixedSlot,headings]=res.formValues.map(Number);
 put(p,"volume",Math.max(0,Math.min(100,Math.round(v))));
 put(p,"fixed",fixedSlot-1);put(p,"headings",!!headings);
 soundtrack(p,here(p),true);
 const j=fixedSlot?fixedSlot-1:here(p);
 tell(p,v?"§e《"+TRACKS[j][1]+"》 "+v+"%§r  "+TRACKS[j][2]:"展馆配乐已静音。");
}
export function kit(p){
 return choose(p,"木亭 · 自助领取","物品会放进背包，原有物品保留。自由建造区也可直接使用创造物品栏。",[
  ["装饰旋转杖\n水平旋转","mzc_rotator",p=>give(p,["mzc:rotator"])],
  ["壁挂旋转杖\n顺时针 22.5°，潜行逆时针","mzc_wall_rotator",p=>give(p,["mzc:wall_rotator"])],
  ...kits.map(([a,b,icon,list])=>[a+"\n"+b,icon,p=>give(p,list)]),
  ["补领指南针","compass_item",p=>give(p,[COMPASS])],home
 ]);
}
async function settings(p){
 const panel=new ModalFormData().title("参观设置")
 .dropdown("场景时间（全地图）",["保持当前时间","清晨","午后","夕阳","夜色"],{defaultValueIndex:0})
 .toggle("昼夜自然变化（全地图）",{defaultValue:world.gameRules.doDayLightCycle??true})
 .toggle("显示准星所指装饰的用法",{defaultValue:prop(p,"hints",true)})
 .toggle("防止误拆展馆原有方块",{defaultValue:prop(p,"guard",true)})
 .submitButton("保存设置");
 const res=await panel.show(p);
 if(!p.isValid||res.canceled)return;
 const [v,cycle,hints,guard]=res.formValues.map(Number);
 put(p,"hints",!!hints);put(p,"guard",!!guard);
 if(v>0)world.setTimeOfDay([0,600,7600,11900,17400][v]);
 world.gameRules.doDayLightCycle=!!cycle;
 tip(p,"§a已保存设置   §f筑梦庭院始终可以自由建造。");
}
function guide(p){
 return choose(p,"花时漫游","从中庭往北走是鱼市，沿环廊可抵达八个展区。空手点玩偶、灯具、窗帘和打字机，或从用品页拿床、树叶、告示牌来试装。餐点吃完约 45 秒后补齐。\n\n指南针对着展品使用可以查看同款。潜行用指南针点任意方块，在自由建造区与原参观位置间往返。草坪南面的木亭可以试挂、试吊。导览牌也能打开菜单。彩陶花窗馆的陶瓦廊可以点牌子登上琉璃露台。南门与中庭的大钟跟着游戏时间走。\n\n音乐使用游戏内的音乐音量。若听不到曲子，请同时检查游戏的主音量和音乐滑块。",[["搜索展品","spyglass",search],["展区地图","map_filled",mapMenu],["音乐音量","record_cat",music],home]);
}
