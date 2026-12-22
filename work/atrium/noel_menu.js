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

async function theatreVolume(p){
    const form=new ModalFormData().title("雪幕剧场 · 音量")
        .slider("本人的音乐音量 · 0 为静音\n舞曲使用游戏的唱片音量",0,100,{defaultValue:volume(p),valueStep:5})
        .submitButton("保存");
    const r=await form.show(p);
    if(!p.isValid||r.canceled)return;
    const level=Number(r.formValues[0]);
    put(p,"volume",level);
    theatreGain(p);
    tell(p,level?"音乐音量 "+level+"% · 舞曲另受唱片音量控制。":"已静音，仍可参加舞会。");
}

import {atlasStops,atlasTitles,atlasPages,detailTitles} from "./atlas.js";

// This preference belongs to the visitor. Cancelling never changes it.
function device(p){
    const id=prop(p,"atlasDevice","");
    return id==="pc"||id==="phone"?id:"";
}
export function deviceMenu(p,focus=0){
    const select=id=>u=>{
        put(u,"atlasDevice",id);
        return main(u,focus);
    };
    return choose(p,"选择导览设备","按你的操作习惯选择。每人单独保存，随时可在「参观设置」里切换。",[
        ["电脑 · 横版图册\n地图与景点侧栏","map_filled",select("pc")],
        ["手机 · 触控大图\n放大地名与点按区域","book_normal",select("phone")]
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
    return choose(p,detailTitles[device(p)]+title,"点编号或地名传送",[
        ["缩小回全镇",null,townMap],["上一页",null,shift(-1)],["下一页",null,shift(1)],
        ...stops.map(stopButton)
    ]);
}

function townMap(p){
    const n=here(p), {x,z}=p.location;
    const where=n===9?(z< -96?"东岭雪原":"筑梦庭院"):
        inHall(p.location)?"雪幕剧场":n===8&&x< -130&&Math.abs(z)<38?"圣诞水晶球":
        n===6&&z>135&&Math.abs(x)<44?"南门车站":n===CODA?LISTEN[0]:HALLS[n][0];
    // The web atlas supplies both the image and the fixed collection indices.
    const rows=atlasStops.map(stopButton);
    const page=atlasPages.findIndex(([name])=>name===where);
    rows.push(["店铺与景点",null,mapMenu],["查找展品",null,search],["集章册",null,album],home,
              ["放大所在区域",null,u=>zoomMap(u,page<0?0:page)]);
    return choose(p,atlasTitles[device(p)],where,rows);
}

export async function main(p,focus=0){
    if(!device(p))return deviceMenu(p,focus);
    const n=here(p), building=n===9, listening=n===CODA, rows=[];
    const theatre=inHall(p.location);
    if(theatre)rows.push([phase()===-1?"播放音乐 · 圣诞舞会\nAll I Want for Christmas Is You":"雪幕剧场 · 演出中\n空手潜行点播放牌可停演","record_cat",p=>perform(p)]);
    if(listening)rows.push(
        ["音乐 · "+(volume(p)?volume(p)+"%":"已静音")+"\n音量与停播","record_cat",music],
        ["从头重播\n"+CODA_TRACK[1],"record_cat",reprise],
        ["返回羊毛合奏厅","door_spruce",exitCoda]
    );
    if(focus&&CATALOG[focus-1])rows.push(["查看 · "+CATALOG[focus-1][1]+"\n用法、位置与领取","item_frame",p=>details(p,focus)]);
    if(building)rows.push([memory(p)?"返回刚才的参观位置":"返回星灯广场","door_spruce",back]);
    rows.push(
        ["星灯大地图\n点地名直接传送","map_filled",townMap],
        ["九馆地图\n按列表找店铺与观景点","book_written",mapMenu],
        ["圣诞水晶球\n登观景台或走进雪村","snowball",globe],
        ["搜索展品 · "+CATALOG.length+" 个展位\n找实物、领材料","spyglass",search],
        ["人气互动与最近看过","book_written",favorites],
        ["圣诞集章册 · "+count(p)+" / 9","nether_star",album]
    );
    if(!building||p.location.z< -96)rows.push(["筑梦庭院 · 自由建造\n128 × 128 格草坪与试装木亭","brick",studio]);
    if(!building||p.location.z>=-96)rows.push(["东岭雪原 · 自由建造\n128 × 96 格雪地与木工小亭","snowball",snowfield]);
    rows.push(["材料与互动用品","bundle",kit]);
    if(!listening)rows.push(["音乐 · "+(volume(p)?volume(p)+"%":"已静音")+"\n"+(fixed(p)<0?"随展区切换":"单曲循环"),"record_cat",music]);
    rows.push(["参观设置\n天气、时间、提示与方块转换","clock_item",settings],["导览设备 · "+(device(p)==="pc"?"电脑":"手机"),"map_filled",u=>deviceMenu(u,focus)],["初次参观指南","paper",guide]);
    const body=theatre?"§6雪幕剧场§r · 圣诞舞会精华版 · 含合幕 2 分 28 秒。点「播放音乐」或入口播放牌，走进舞池和舞伴一起跳。\n§7听不到舞曲时，请检查下方音乐音量及游戏的唱片音量。":listening?"§b"+LISTEN[0]+"§r  ·  《"+CODA_TRACK[1]+"》\n空手点黑白键弹琴。离开后恢复原曲。":
        HALLS[n][1]+(building&&p.location.z< -96?"东岭雪原":HALLS[n][0])+"§r  ·  潜行用指南针点方块，"+(building?"返回原处。":"前往筑梦庭院。");
    return choose(p,"水野圣诞馆 · 星灯雪镇",body,rows);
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

export async function settings(p,show=panel=>panel.show(p)){
    const wasCycling=world.gameRules.doDayLightCycle;
    // Use the decoration pack's own per-player switch, including command changes.
    const keepVanilla="mzc_keep_vanilla", wasAuto=!p.hasTag(keepVanilla);
    const panel=new ModalFormData().title("参观设置")
        .dropdown("天气（全地图）",["保持当前天气","下雪","晴天"],{defaultValueIndex:0})
        .toggle("水晶球和舞台飘雪特效（仅自己）",{defaultValue:prop(p,"snow",true)})
        .toggle("显示准星所指装饰的用法",{defaultValue:prop(p,"hints",true)})
        .toggle("防止误拆展馆原有方块",{defaultValue:prop(p,"guard",true)})
        .dropdown("场景时间（全地图）",["保持当前时间","清晨","午后","夕阳","夜色"],{defaultValueIndex:0})
        .toggle("昼夜自然变化（全地图）",{defaultValue:wasCycling})
        .toggle("自动转换背包材料和新放的方块（仅自己）",{defaultValue:wasAuto})
        .dropdown("导览设备（仅自己）",["电脑 · 横版图册","手机 · 触控大图"],{defaultValueIndex:device(p)==="phone"?1:0})
        .submitButton("保存设置");
    const res=await show(panel);
    if(!p.isValid||res.canceled)return;
    const [weather,effects,hints,guard,v,cycle,auto=wasAuto,layout]=res.formValues;
    if(layout===0||layout===1)put(p,"atlasDevice",layout===0?"pc":"phone");
    put(p,"snow",effects);put(p,"hints",hints);put(p,"guard",guard);
    if(auto!==wasAuto){
        if(auto)p.removeTag(keepVanilla);
        else p.addTag(keepVanilla);
    }
    // Only write shared settings this visitor changed. Someone else may
    // have changed the weather or clock while this form was open.
    // The snowy plains biome renders ordinary precipitation as snow.
    if(weather>0)world.getDimension("overworld").setWeather(weather===1?WeatherType.Rain:WeatherType.Clear);
    if(v>0)world.setTimeOfDay([0,600,7600,11600,17400][v]);
    if(cycle!==wasCycling)world.gameRules.doDayLightCycle=cycle;
    const placement=auto===wasAuto?"":p.hasTag(keepVanilla)?" · 已切回原版材料":" · 已开启材料转换";
    tip(p,"§a已保存设置"+[""," · 全镇开始下雪"," · 全镇转晴"][weather]+placement);
    if(hints)p.addTag(feedbackTag);
}

function guide(p){
    return choose(p,"星灯雪镇","指南针打开「星灯大地图」，点地名直接前往。要找馆内小店，选「店铺与景点」。在「导览设备」切换电脑和手机布局。\n\n空手轻点雪人、姜饼人或圣诞袜。想玩回声琴，搜索「回声琴」就能找到它。\n\n用指南针点展品可查看并领取材料。潜行用指南针点方块，可前往筑梦庭院或从两块建造地返回原处。东岭雪原可在主菜单直接选择。吃完的展馆餐点约 45 秒后补齐。\n\n在「材料与互动用品」领取立体墙、连纹石材和双层台阶。书架、染色玻璃等材料会自动转成水野款。在「参观设置」关闭后，背包里的普通材料会转回原版，已建好的方块保持原样。\n\n可选玩法 · 每到一馆就打开集章册，盖下当地的印章。雪村和水晶球在彩陶花窗馆西边，西北钟楼随游戏时间走。\n\n在「参观设置」里选择「下雪」或「晴天」并保存，全镇的天气会一起改变。水晶球和舞台的飘雪特效可以单独开关，只影响自己。听不到配乐时，请检查游戏的主音量和音乐音量。",[
        ["搜索展品","spyglass",search],["九馆地图","map_filled",mapMenu],
        ["音乐音量","record_cat",music],["参观设置","clock_item",settings],home
    ]);
}
