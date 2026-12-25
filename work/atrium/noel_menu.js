// Add the holiday route to the existing card, search, supply and music menus.
const holiday=["spruce_sapling_0","snow_block_1","painting_decor_90","cookie_2",
               "spruce_sapling_1","spruce_leaves_2","candy_cane","bamboo_0"];
const trial=[...holiday,"book_and_quill_4","oak_sapling_5","book_6a","sugar_1a",
             "egg_3","oak_sign_2","painting_decor_51","book_and_quill_3","flower_pot_1",
             "rabbit_hide_1","milk_bucket_4a","item_frame_0"].map(k=>idFor.get(k));
export function catalogId(row){return row[0].includes(":")?row[0]:"mzc:"+row[0];}
const supplies=match=>CATALOG.filter(([key])=>match.test(key)).map(row=>[catalogId(row),16]);
kits.unshift(
    ["圣诞礼袋","八件小摆设，空手轻点试试","cookie",holiday.map(k=>"mzc:"+k)],
    ["立体墙","八种墙体，试试相连和转角","brick",supplies(/^je_.*_wall$/)],
    ["连纹石材与土径","砂岩、红砂岩、錾制石材和土径","brick",supplies(/^ctm_(?!.*_double_slab$)/)],
    ["连纹双层台阶","六种整格高的双层台阶","brick",supplies(/^ctm_.*_double_slab$/)]
);

import {WeatherType} from "@minecraft/server";
import {SOURCES} from "./data.js";
import {snowfield} from "./visit.js";
import {inHall, perform, phase, theatreGain} from "./show.js";
import {feedbackTag} from "./quiet.js";

import {atlasStops,atlasTitles,atlasPages,detailTitles,sideTitles,deviceTitle} from "./atlas.js";

// A compass on the underside of a block opens the native text view for
// this visit only. Carry it across callbacks, never across visits or players.
const readers=new Set();
export function setReader(p,enabled){
    if(enabled)readers.add(p.id);
    else readers.delete(p.id);
}
export function closePlayer(id){
    readers.delete(id);
    open.delete(id);
}
function formContent(p,title,body,rows){
    if(!readers.has(p.id))return {title,body,rows};
    // Drop placeholders before constructing both the native buttons and
    // their callbacks. Avoid listing the twelve map pins twice in indexes.
    if(Object.values(sideTitles).includes(title))rows=rows.slice(0,8);
    return {title:title.replace("星灯雪镇 · ","文字导览 · "),body,rows:rows.filter(r=>r[2])};
}

// The compass, signs and nested lists all share this same map frame.
// Only the keyboard input needs a ModalForm. No native action list beneath it.
function device(p){
    const id=prop(p,"atlasDevice","");
    return id==="pc"||id==="phone"?id:"";
}
export function deviceMenu(p,focus=0){
    const select=id=>u=>{
        put(u,"atlasDevice",id);
        return main(u,focus);
    };
    return display(p,deviceTitle,"请选择你的布局，随时可在地图上更换。",[
        ["电脑 · 横版图册",null,select("pc")],["手机 · 触控大图",null,select("phone")]
    ]);
}

function stopButton([name,index,stop]){
    if(index===9)return [name,null,stop?snowfield:studio];
    const hall=HALLS[index], target=stop?hall[5].find(t=>t[0]===stop):hall[4];
    return [name,null,u=>go(u,target)];
}

function zoomMap(p,i){
    const [title,stops]=atlasPages[i];
    const shift=step=>u=>zoomMap(u,(i+step+atlasPages.length)%atlasPages.length);
    return display(p,detailTitles[device(p)]+title,"点编号或地名传送",[
        ["缩小回全镇",null,main],["上一页",null,shift(-1)],["下一页",null,shift(1)],
        ...stops.map(stopButton)
    ]);
}

function placeName(p){
    const n=here(p), {x,z}=p.location;
    return n===9?(z< -96?"东岭雪原":"筑梦庭院"):
        inHall(p.location)?"雪幕剧场":n===8&&x< -130&&Math.abs(z)<38?"圣诞水晶球":
        n===6&&z>135&&Math.abs(x)<44?"南门车站":n===CODA?LISTEN[0]:HALLS[n][0];
}

function contextButton(p,focus,n){
    if(focus&&CATALOG[focus-1])return ["查看 · "+CATALOG[focus-1][1],null,u=>details(u,focus)];
    if(inHall(p.location))return [phase()===-1?"播放音乐 · 圣诞舞会":"舞会演出中",null,u=>perform(u)];
    if(n===CODA)return ["返回羊毛合奏厅",null,exitCoda];
    if(n===9)return [memory(p)?"返回参观处":"返回星灯广场",null,back];
    return ["本馆展品",null,u=>results(u,HALLS[n][0],CATALOG.flatMap((r,i)=>r[5]===n?[i+1]:[]),0,main)];
}

export async function main(p,focus=0){
    if(!device(p))return deviceMenu(p,focus);
    const where=placeName(p), page=atlasPages.findIndex(([name])=>name===where);
    return display(p,atlasTitles[device(p)],where,[
        ...atlasStops.map(stopButton),
        ["九馆地图",null,mapMenu],["水晶球导览",null,globe],
        ["搜索展品",null,search],["人气互动",null,favorites],
        ["圣诞集章册",null,album],["材料与互动用品",null,kit],
        ["音乐",null,music],["参观设置",null,settings],
        ["导览设备",null,u=>deviceMenu(u,focus)],["初次参观指南",null,guide],
        contextButton(p,focus,here(p)),["放大所在区域",null,u=>zoomMap(u,page<0?0:page)]
    ]);
}

// Five live actions and a permanent footer. The map pins stay usable on
// every sheet. Blank slots are hidden in JSON UI and have no callback.
function choose(p,title,body,rows,page=0){
    const actions=rows.filter(r=>r!==home);
    const pages=Math.max(1,Math.ceil(actions.length/5));
    const blank=[" ",null,null];
    const openPage=i=>u=>choose(u,title,body,rows,i);
    const buttons=actions.slice(page*5,page*5+5);
    while(buttons.length<5)buttons.push(blank);
    buttons.push(page>0?["翻到上页",null,openPage(page-1)]:blank,
        ["返回总图",null,main],page+1<pages?["翻到下页",null,openPage(page+1)]:blank,
        ...atlasStops.slice(0,12).map(stopButton));
    const heading=title+(pages>1?"   "+(page+1)+" / "+pages:"");
    return display(p,sideTitles[device(p)||"pc"],heading+"\n"+body,buttons);
}

function onOff(value){return value?"开":"关";}

function settings(p,page=0,notice=""){
    const keep="mzc_keep_vanilla";
    const toggle=(key,label)=>u=>{
        const active=!prop(u,key,true);
        put(u,key,active);
        if(key==="hints"&&active)u.addTag(feedbackTag);
        return settings(u,1,label+"已"+(active?"开启":"关闭"));
    };
    const weather=(type,label)=>u=>{
        world.getDimension("overworld").setWeather(type);
        return settings(u,0,"全镇天气已切换为"+label);
    };
    const cycle=world.gameRules.doDayLightCycle;
    return choose(p,"参观设置",notice||(page?"仅影响你，点选即生效。":"天气、时间和昼夜交替会改变全镇环境。"),[
        ["下雪 · 全镇",null,weather(WeatherType.Rain,"下雪")],
        ["晴天 · 全镇",null,weather(WeatherType.Clear,"晴天")],
        ["变更时间 · 全镇",null,clockMenu],
        ["昼夜交替 · "+onOff(cycle),null,u=>{
            world.gameRules.doDayLightCycle=!world.gameRules.doDayLightCycle;
            return settings(u);
        }],
        ["飘雪特效 · "+onOff(prop(p,"snow",true)),null,u=>{
            put(u,"snow",!prop(u,"snow",true));
            return settings(u,0,"水晶球与舞台飘雪只影响你");
        }],
        ["装饰提示 · "+onOff(prop(p,"hints",true)),null,toggle("hints","装饰提示")],
        ["展馆保护 · "+onOff(prop(p,"guard",true)),null,toggle("guard","防误拆")],
        ["材料转换 · "+onOff(!p.hasTag(keep)),null,u=>{
            if(u.hasTag(keep))u.removeTag(keep);else u.addTag(keep);
            return settings(u,1,u.hasTag(keep)?"保留原版材料和新放的方块":"自动转换背包材料和新放的方块");
        }],
        ["导览设备 · "+(device(p)==="phone"?"手机":"电脑"),null,deviceMenu],
        ["初次参观指南",null,guide]
    ],page);
}

function clockMenu(p){
    const times=[["清晨",600],["午后",7600],["夕阳",11600],["夜色",17400]];
    return choose(p,"变更时间","点选后全镇同步。",[
        ...times.map(([name,time])=>[name,null,u=>{
            world.setTimeOfDay(time);
            return settings(u,0,"全镇已切换至"+name);
        }]),["返回设置",null,settings]
    ]);
}

export function music(p){
    const n=here(p), theatre=inHall(p.location), coda=n===CODA;
    const vol=volume(p), track=fixed(p);
    const name=theatre?"雪幕剧场 · 舞曲另受唱片音量控制":coda?CODA_TRACK[1]:
        (track<0?"随展区":"单曲循环")+" · "+TRACKS[track<0?n:track][1];
    const change=level=>u=>{
        put(u,"volume",Math.max(0,Math.min(100,level)));
        if(inHall(u.location))theatreGain(u);else soundtrack(u,here(u),true);
        return music(u);
    };
    const rows=[
        ["降低音量 · −5%",null,change(vol-5)],["提高音量 · +5%",null,change(vol+5)],
        [vol?"静音":"恢复音量",null,u=>{
            if(vol)put(u,"beforeMute",vol);
            return change(vol?0:prop(u,"beforeMute",55))(u);
        }]
    ];
    if(coda)rows.push([prop(p,"codaStopped",false)?"继续播放":"暂时停播",null,u=>{
        if(here(u)!==CODA)return main(u);
        put(u,"codaStopped",!prop(u,"codaStopped",false));
        soundtrack(u,CODA,true);
        return music(u);
    }],["从头重播",null,reprise]);
    else if(theatre)rows.push([phase()===-1?"播放音乐 · 圣诞舞会":"舞会演出中",null,u=>perform(u)]);
    else rows.push(["选择曲目",null,trackMenu],["显示曲名 · "+onOff(prop(p,"headings",false)),null,u=>{
        put(u,"headings",!prop(u,"headings",false));
        return music(u);
    }]);
    return choose(p,"音乐 · "+vol+"%",name,rows);
}
function trackMenu(p){
    const setTrack=index=>u=>{
        if(here(u)===CODA||inHall(u.location))return music(u);
        put(u,"fixed",index);
        soundtrack(u,here(u),true);
        return music(u);
    };
    return choose(p,"选择曲目","选择一首循环播放，或随展区切换。",[
        ["随展区自动切换",null,setTrack(-1)],
        ...TRACKS.map((t,i)=>[HALLS[i][0]+" · "+t[1],null,setTrack(i)]),["返回音乐",null,music]
    ]);
}

function globe(p){
    const sites=HALLS[8][5];
    const route=["水晶球观景台","圣诞水晶球","雪村礼拜堂","雪村邮局","姜饼小屋"].map(name=>sites.find(t=>t[0]===name));
    return choose(p,"圣诞水晶球","先在观景台看一眼，再到玻璃球里的小村走走。",[
        ...route.map((t,i)=>[t[0],["spyglass","snowball","villagebell","paper","bread"][i],p=>go(p,t)]),
        ["回到星灯广场","lantern",p=>go(p,HALLS[0][4])],home
    ]);
}

function mapMenu(p){
    const rows=HALLS.slice(0,9).map(([name,_,text,icon],j)=>[
        (marks(p)&(1<<j)?"§a已盖章 §r":"")+name+"\n"+text.split(" · ").slice(0,2).join(" · "),icon,p=>wing(p,j)
    ]);
    rows.push(["雪幕剧场 · 北境彩蛋\n圣诞舞会 · 手动开演","jukebox",p=>go(p,HALLS[2][5].find(t=>t[0]==="雪幕剧场"))]);
    rows.push(["筑梦庭院 · 自由建造","brick",studio],["东岭雪原 · 自由建造","snowball",snowfield],["圣诞集章册","nether_star",album],home);
    return choose(p,"九馆地图","北   冬青花房   银湾渔港   姜饼食街\n      彩陶花窗   星灯广场   红炉工坊\n南   初雪玩具   暖灯旅舍   雪夜书院",rows);
}

// Each visitor decides whether and in what order to stamp the nine illustrations.
const seals=["树顶星","冬青果","小帆船","姜饼人","铜铃","羽毛笔","床头灯","雪人","彩窗"];
function stamp(p,n){
    if(here(p)!==n||n>=9||marks(p)&(1<<n))return;
    put(p,"stamp",marks(p)|(1<<n));
    if(volume(p))p.playSound("note.bell",{volume:.4*volume(p)/100,pitch:.74*2**(n/12)});
    tip(p,"§e已盖上「"+seals[n]+"」§r  ·  "+count(p)+" / 9");
    after(p,album);
}
function album(p){
    const n=here(p), rows=[], total=count(p);
    const status=total===9?(prop(p,"badge",false)?"纪念星已领取。":"九枚印章都齐了！"):
        "到馆后点一下盖章，集齐九枚可领圣诞纪念星。";
    if(n<9&&!(marks(p)&(1<<n)))rows.push(["盖章 · "+seals[n]+"\n"+HALLS[n][0],HALLS[n][3],p=>stamp(p,n)]);
    if(total===9&&!prop(p,"badge",false))rows.push(["领取圣诞纪念星","nether_star",badge]);
    const book=seals.map((seal,i)=>(marks(p)&(1<<i)?"§a已盖":"§7待访")+"  "+HALLS[i][0]+"  ·  "+seal).join("\n");
    return choose(p,"圣诞集章册 · "+total+" / 9",status+"\n\n"+book,[...rows,["九馆地图","map_filled",mapMenu],home]);
}

function guide(p){
    return choose(p,"星灯雪镇","指南针直接打开地图，点地名传送。点方块底面可用文字导览。选「九馆索引」找店铺，或放大后点地图编号。在「导览设备」切换电脑和手机布局。\n\n空手轻点雪人、姜饼人或圣诞袜。想玩回声琴，搜索「回声琴」就能找到它。\n\n用指南针点展品可查看并领取材料。潜行用指南针点方块，可前往筑梦庭院或从两块建造地返回原处。东岭雪原可在地图右侧选择。吃完的展馆餐点约 45 秒后补齐。\n\n在「材料与互动用品」领取立体墙、连纹石材和双层台阶。书架、染色玻璃等材料会自动转成水野款。在「参观设置」关闭后，背包里的普通材料会转回原版，已建好的方块保持原样。\n\n可选玩法 · 每到一馆就打开集章册，盖下当地的印章。雪村和水晶球在彩陶花窗馆西边，西北钟楼随游戏时间走。\n\n在「参观设置」里点「下雪」或「晴天」立即生效，全镇的天气会一起改变。水晶球和舞台的飘雪特效可以单独开关，只影响自己。翻到设置第二页可开关方块转换和展馆保护。听不到配乐时，请检查游戏的主音量和音乐音量。",[
        ["搜索展品","spyglass",search],["九馆地图","map_filled",mapMenu],
        ["音乐音量","record_cat",music],["参观设置","clock_item",settings],home
    ]);
}
