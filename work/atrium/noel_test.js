// Disposable GameTest copy only. In menu.js replace the action form's f.show(p) with
// globalThis.noelChoose(p,title,rows). Keep native form construction, click
// dispatch, the callbacks and their asynchronous travel logic intact.
import {spawnSimulatedPlayer} from "@minecraft/server-gametest";
import {BlockPermutation,Direction,GameMode,ItemStack,system,world} from "@minecraft/server";
import {CATALOG,EXTRA,HALLS,PANELS,SOURCES,TRACKS} from "./data.js";
import {catalogId,findRows,main} from "./menu.js";
import {COMPASS,count,here,marks,memory,prop,protectedCell,recent,listen,exitCoda,LISTEN,testSong,volume} from "./visit.js";

import {phase,perform,playedFrames,testTrack,theatreGain} from "./show.js";
import {SCORE} from "./scoreboard.js";
import {LOCALS,DANCERS,BALLROOM,danceMode} from "./streets.js";

const wait=n=>new Promise(done=>system.runTimeout(done,n));
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const log=s=>console.log("SEASONS "+s);
const near=(p,[x,y,z])=>Math.hypot(p.location.x-x,p.location.y-y,p.location.z-z)<.2;
const deviceTitle="星灯雪镇 · 选择导览设备",mapTitles={pc:"星灯雪镇 · 电脑地图",phone:"星灯雪镇 · 手机地图"};
const detailTitles={pc:"星灯雪镇 · 电脑详图",phone:"星灯雪镇 · 手机详图"};
const detailPages=[];
const pins=[...HALLS.slice(0,9).map(h=>h[0]),"圣诞水晶球","南门车站","雪幕剧场","东岭雪原","筑梦庭院"];
const plain=s=>s.replace(/§./g,"");
let steps=[],failure="",buttons=0,turns=0,pickerShown=false;
globalThis.noelChoose=(p,title,rows)=>{
    if(plain(title)===deviceTitle)pickerShown=true;
    // Close any unrequested follow-up, such as the freshly stamped album.
    if(!steps.length)return {canceled:true};
    const step=steps[0],[expected,label]=Array.isArray(step)?step:[null,step];
    if(expected&&plain(title)!==expected&&!plain(title).startsWith(expected+" · ")){
        failure="expected "+expected+" but got "+title;
        return {canceled:true};
    }
    const names=rows.map(([text])=>plain(text).replace(/^已盖章 /,""));
    if(Object.values(detailTitles).includes(expected))detailPages.push(JSON.stringify(names));
    const overview=Object.values(mapTitles).includes(plain(title));
    const sidebar=names[6]==="返回总图"&&!title.startsWith("文字导览");
    const landmarks=overview?pins:sidebar?pins.slice(0,12):[];
    const offset=sidebar?8:0;
    for(const [index,pin] of landmarks.entries())if(!names[offset+index]?.startsWith(pin)){
        failure=title+" expected pin "+pin+" at "+(offset+index);
        return {canceled:true};
    }
    if(label===null){steps.shift();return {canceled:true};}
    // The nine-hall directory and the map can both say “银湾渔港”.
    // Follow the sidebar's action, even if its row is on a later page.
    const actions=sidebar?names.slice(0,8):names;
    let selection=actions.findIndex(text=>text.startsWith(label));
    if(selection<0&&sidebar&&actions[7]?.startsWith("翻到下页")&&turns<7){
        turns++;
        selection=7;
    }else{
        steps.shift();
        turns=0;
    }
    if(selection<0){
        failure=title+" missing button "+label;
        return {canceled:true};
    }
    buttons++;
    return {canceled:false,selection};
};

async function test(weatherOnly=false){
    const d=world.getDimension("overworld"),start=HALLS[0][4][1];
    if(weatherOnly){
        // Force the two-layer case instead of relying on random snowfall.
        const pad=d.getBlock({x:0,y:64,z:20});
        check(pad.isAir,"blocked spawn before weather selection");
        pad.setPermutation(BlockPermutation.resolve("minecraft:snow_layer",{height:1}));
    }
    const p=spawnSimulatedPlayer({x:.5,y:64,z:20.5,dimension:d},"NoelGuest",GameMode.Creative);
    const bag=()=>p.getComponent("minecraft:inventory").container;
    async function until(condition,label){
        for(let n=0;n<100;n++){
            check(!failure,failure);
            if(condition())return;
            await wait(2);
        }
        throw Error(label+" at "+JSON.stringify(p.location)+" pending "+steps);
    }
    async function use(slot,location,face=Direction.Up,sneak=false){
        p.selectedSlotIndex=slot;
        p.isSneaking=sneak;
        await wait(2);
        p.useItemInSlotOnBlock(slot,location,face);
        await wait(2);
        p.stopUsingItem();
        p.isSneaking=false;
    }
    async function choose(path,compass=false,focus=0){
        steps=path.slice();
        turns=0;
        if(!Array.isArray(steps[0]))steps[0]=[mapTitles[prop(p,"atlasDevice","")],steps[0]];
        if(compass==="under")await use(0,{x:0,y:67,z:20},Direction.Down);
        else if(compass)await use(0,{x:0,y:63,z:19});
        else await main(p,focus);
        await until(()=>!steps.length,"menu "+path);
        await wait(7);
    }
    async function atlas(device,name){
        check(prop(p,"atlasDevice","")===device,"saved atlas device "+device);
        await choose([[mapTitles[device],name]]);
    }
    async function zoom(device){
        const overview=mapTitles[device],detail=detailTitles[device];
        const open=[[overview,"放大"]];
        detailPages.length=0;
        await choose([...open,[detail,"下一页"],[detail,"上一页"],[detail,"缩小"],[overview,null]]);
        const [first,next,back]=detailPages;
        check(first!==next&&first===back,device+" detail page round trip");
        await reach(start,0);
        await choose([...open,[detail,"冬日书信"]]);
        await reach(HALLS[0][5].find(t=>t[0]==="冬日书信")[1],0);
        await atlas(device,HALLS[0][0]);
        await reach(start,0);
        log(device+" zoom, paging, winter letters and plaza return OK");
    }
    async function reach(dest,zone){
        const [x,y,z]=dest;
        const tile=()=>d.getBlock({x:Math.floor(x),y:Math.floor(y),z:Math.floor(z)});
        const layers=b=>b.typeId==="minecraft:snow_layer"?b.permutation.getState("height")+1:0;
        const arrived=()=>here(p)===zone&&Math.hypot(p.location.x-x,p.location.z-z)<.2
            &&near(p,[x,Math.max(y,Math.floor(y)+layers(tile())/8),z]);
        await until(arrived,"destination "+zone+" "+dest);
        await wait(5);
        const song=zone===10?"coda":TRACKS[zone][0];
        check(testSong(p)===song+":"+volume(p),"music "+zone+" "+song);
        const b=tile(),depth=layers(b);
        check(arrived()&&(b.isAir||depth)&&b.above().isAir&&(depth<2||b.above(2).isAir)
              &&!b.below().isAir&&!b.below().isLiquid,"unsafe landing "+dest);
    }
    try{
        await until(()=>prop(p,"checkedIn",false),"welcome");
        await reach(start,0);
        check(p.hasTag("mzc_gallery_user")&&bag().getItem(0)?.typeId===COMPASS,"starter compass");
        check(count(p)===0&&TRACKS.length>=10&&HALLS.length===10,"initial handbook");
        check(!p.hasTag("mzc_keep_vanilla"),"default automatic conversion");
        const materials=CATALOG.filter(([k])=>/^ctm_|^je_.*_wall$/.test(k));
        const natural=CATALOG.filter(([k])=>k.startsWith("minecraft:"));
        check(CATALOG.length===1065&&materials.length===20&&natural.length===21,"Life catalogue coverage");
        for(const row of [...materials,...natural]){
            const id=CATALOG.indexOf(row)+1, type=catalogId(row);
            check(findRows("#"+id)[0]===id&&findRows(type).includes(id),"search "+type);
            check(new ItemStack(catalogId(CATALOG[row[4]-1])).typeId===type,"take "+type);
            if(type.startsWith("minecraft:"))
                check(EXTRA[row.slice(7,10).join("/")+"/"+type]===id,"display "+id);
            else check(SOURCES[row[0]]&&findRows(SOURCES[row[0]]).includes(id),"source "+type);
        }
        check(CATALOG[findRows("mzc:je_bookshelf_2")[0]-1][4]===findRows("mzc:je_bookshelf")[0],"primary bookshelf");
        log("Life search, display keys and item types OK");
        const biome=d.getBiome(p.location).id;
        check(biome==="minecraft:ice_plains","spawn biome "+biome);
        check(!world.gameRules.doWeatherCycle,"weather cycle");
        // Cancel the actual first-spawn prompt, then retry with a compass.
        await until(()=>pickerShown,"first-spawn device picker");
        check(!prop(p,"atlasDevice",""),"canceled picker saved a device");
        p.lookAtLocation({x:.5,y:64,z:19.5});
        await wait(3);
        await choose([[deviceTitle,"电脑"],[mapTitles.pc,null]],true);
        await choose(["导览设备",[deviceTitle,null]]);
        check(prop(p,"atlasDevice","")==="pc","canceled switch changed device");
        // The text fall-back must work without the map's title prefix.
        const ceiling=d.getBlock({x:0,y:67,z:20});
        const was=ceiling.permutation;
        ceiling.setType("minecraft:stone");
        p.lookAtLocation(ceiling.center());
        await wait(6);
        await choose([["文字导览 · 电脑地图","参观设置"],["文字导览 · 电脑侧栏","翻到下页"],
                      ["文字导览 · 电脑侧栏","返回总图"],["文字导览 · 电脑地图",null]],"under");
        ceiling.setPermutation(was);
        p.lookAtLocation({x:.5,y:64,z:19.5});
        await wait(5);
        await choose([[mapTitles.pc,null]],true);
        log("text reader pagination and compass reset OK");
        await zoom("pc");
        await choose(["导览设备",[deviceTitle,"手机"],[mapTitles.phone,null]]);
        check(prop(p,"atlasDevice","")==="phone","phone preference");
        await zoom("phone");
        log("first-use picker, device switch, cancel and both 14-pin forms OK");

        await choose(["参观设置","翻到下页","翻到上页","返回总图",[mapTitles.phone,null]]);
        const townVolume=volume(p);
        await choose(["音乐","降低音量"]);
        check(volume(p)===townVolume-5,"lower volume from sidebar");
        await choose(["音乐","提高音量"]);
        check(volume(p)===townVolume,"restore volume from sidebar");
        await reach(start,0);
        const options=(...actions)=>choose(["参观设置",...actions,null]);
        await options();
        const cycle=world.gameRules.doDayLightCycle;
        await options("展馆保护","装饰提示");
        check(!prop(p,"guard",true)&&!prop(p,"hints",true),"toggle personal settings");
        await options("展馆保护","装饰提示");
        check(prop(p,"guard",false)&&prop(p,"hints",false),"restore personal settings");
        check(world.gameRules.doDayLightCycle===cycle,"personal settings changed shared clock");
        log("map sidebar volume, exhibit guard and hint settings OK");
        await wait(10);
        log("WEATHER INITIAL");
        await wait(15);
        await options("下雪","飘雪特效");
        check(prop(p,"snow",true)===false,"independent globe and theatre effects");
        await options("飘雪特效");
        check(prop(p,"snow",false)===true,"restore personal effects");
        // Bedrock ramps rainLevel over time. Query the settled state, not
        // the previous weather on the first tick of the transition.
        await wait(110);
        log("WEATHER RAIN");
        await wait(35);
        await options("晴天");
        await wait(110);
        log("WEATHER CLEAR");
        await wait(35);
        if(weatherOnly){
            const pad=d.getBlock({x:0,y:64,z:20});
            check(pad.typeId==="minecraft:snow_layer"&&pad.permutation.getState("height")===1,
                  "weather modified the hand-placed snow");
        }
        for(const kind of ["guide","music","studio","search"]){
            const panel=PANELS.find(([x,y,z,id])=>Math.abs(x)<12&&z===17&&id===kind);
            check(panel&&d.getBlock({x:panel[0],y:panel[1],z:panel[2]}).typeId.endsWith("_sign"),kind+" panel");
        }
        check(protectedCell({x:0,y:63,z:20})&&!protectedCell({x:384,y:64,z:61}),"guard");
        log("welcome, signboards and compass OK");
        const east=HALLS[9][5].find(t=>t[0]==="东岭雪原")[1];
        for(const [x,kind,dest] of [[-2,"studio",HALLS[9][4][1]],[2,"snowfield",east]]){
            const sign={x,y:65,z:17};
            check(PANELS.some(([u,y,z,k])=>u===x&&y===65&&z===17&&k===kind),kind+" action");
            check(d.getBlock(sign).typeId.endsWith("_sign")&&protectedCell(sign),kind+" spawn sign");
            p.lookAtLocation({x:x+.5,y:65.5,z:17.9});
            await wait(3);
            await use(0,sign,Direction.South);
            await reach(dest,9);
            check(d.getBiome(p.location).id===biome,"wrong biome at "+kind);
            if(kind==="studio"){
                // Try the actual placement handler on a disposable copy of the lawn.
                const glass="minecraft:cyan_stained_glass", saved=bag().getItem(7);
                bag().setItem(7,new ItemStack(glass,4));
                async function placeGlass(x,expected){
                    const base=d.getBlock({x,y:63,z:63}),tile=base.above();
                    check(base.typeId==="minecraft:grass_block","original lawn "+base.typeId);
                    check(tile.isAir,"blocked lawn "+x);
                    p.teleport({x:x+.5,y:64,z:65.5},{facingLocation:tile.center()});
                    await until(()=>bag().getItem(7)?.typeId===expected,"inventory "+expected);
                    await wait(4);
                    await use(7,base.location);
                    await wait(10);
                    check(tile.typeId===expected&&bag().getItem(7)?.amount===4,"studio glass "+x+" "+tile.typeId);
                    return tile;
                }
                const first=await placeGlass(383,"mzc:glass_cyan");
                await options("材料转换");
                await options();
                check(p.hasTag("mzc_keep_vanilla"),"cancel changed placement preference");
                const kept=await placeGlass(384,glass);
                await options("材料转换");
                check(!p.hasTag("mzc_keep_vanilla"),"restore placement preference");
                const last=await placeGlass(385,"mzc:glass_cyan");
                check(first.typeId==="mzc:glass_cyan"&&kept.typeId===glass,"retroactive conversion");
                for(const tile of [first,kept,last])tile.setType("minecraft:air");
                bag().setItem(7,saved);
                log("studio conversion, opt-out, cancel and re-enable OK");
                for(const label of ["立体墙","连纹石材与土径","连纹双层台阶"])
                    await choose(["材料与互动用品",label]);
                const stock=()=>{
                    const counts=new Map();
                    for(let i=0;i<bag().size;i++){
                        const stack=bag().getItem(i);
                        if(stack)counts.set(stack.typeId,(counts.get(stack.typeId)??0)+stack.amount);
                    }
                    return counts;
                };
                const stocked=vanilla=>{
                    const items=stock();
                    return materials.every(r=>items.get(vanilla?SOURCES[r[0]]:catalogId(r))===16);
                };
                await until(()=>stocked(false),"three Life supply kits");
                await options("材料转换");
                await until(()=>stocked(true),"restore 20 vanilla materials");
                await options("材料转换");
                await until(()=>stocked(false),"restore 20 Life materials");
                log("20 wall and CTM samples, quantities and bidirectional inventory OK");
            }
            await use(0,{x:384,y:63,z:x<0?66:-110},Direction.Up,true);
            await reach(start,0);
            log(kind+" spawn sign and return OK");
        }
        const wall=CATALOG[1064];
        await choose(["查看 · "+wall[1],"前往展品"],false,1065);
        await reach([wall[10],64,wall[11]],wall[5]);
        check(d.getBlock({x:wall[7],y:wall[8],z:wall[9]}).typeId===catalogId(wall),"wall 1065");
        await choose(["九馆地图",HALLS[0][0],"到达展区入口"]);
        await reach(start,0);
        await atlas("phone","南门车站");
        await reach(HALLS[6][5].find(t=>t[0]==="南门钟楼")[1],6);
        await choose(["导览设备",[deviceTitle,"电脑"]]);
        await atlas("pc",HALLS[0][0]);
        await reach(start,0);
        log("phone station and desktop plaza travel OK");
        if(weatherOnly)return {weather:true,biome,materials:materials.length,exhibits:CATALOG.length};

        // Release sneak, let the last sign's interaction cooldown expire and
        // aim at the paving before opening the regular compass menu.
        p.isSneaking=false;
        p.lookAtLocation({x:.5,y:64,z:19.5});
        await wait(12);
        check(!p.isSneaking&&bag().getItem(0)?.typeId===COMPASS,"ready to tour");
        const variant=m=>m.getComponent("minecraft:variant")?.value;
        const mark=m=>m.getComponent("minecraft:mark_variant")?.value;
        const residents=()=>d.getEntities({type:"seasons:resident"});
        const dancers=()=>residents().filter(m=>variant(m)>=18&&variant(m)<22);
        const pets=new Set();
        let stepsTaken=0;
        for(let i=0;i<9;i++){
            if(i){
                if(i===5)await choose(["导览设备",[deviceTitle,"手机"]]);
                await atlas(i<5?"pc":"phone",HALLS[i][0]);
                await reach(HALLS[i][4][1],i);
            }
            await wait(18);
            const crowd=residents();
            const skins=crowd.map(variant);
            check(new Set(skins).size===skins.length,"duplicate resident "+skins);
            for(const k of [i*2,i*2+1,22+4*i,23+4*i,24+4*i,25+4*i])
                check(skins.includes(k),"missing resident "+k+" in "+i+" skins "+skins);
            for(const a of d.getEntities({families:["seasons_local"]})){
                if(a.typeId==="seasons:resident")continue;
                const n=LOCALS.findIndex(([kind,skin,x,y,z])=>a.typeId==="seasons:"+kind&&variant(a)===skin&&near(a,[x,y,z]));
                check(n>=18,"unknown pet "+a.typeId+" "+variant(a));
                pets.add(n);
            }
            const walker=crowd.find(m=>variant(m)>=22&&mark(m)===1);
            if(walker){
                const at=walker.location;
                await wait(10);
                if(walker.isValid&&Math.hypot(walker.location.x-at.x,walker.location.z-at.z)>.25)stepsTaken++;
            }
            check(marks(p)===(1<<i)-1,"automatic stamp "+i);
            await choose(["圣诞集章册","盖章 · "],i===0);
            check(marks(p)===(1<<(i+1))-1&&count(p)===i+1,"manual stamp "+i);
        }
        log("54 distinct residents, "+pets.size+" pets, moving in "+stepsTaken+" districts");
        check(pets.size===LOCALS.length-18&&stepsTaken>=7,"street activity");
        await choose(["圣诞集章册","领取圣诞纪念星"]);
        const stars=()=>Array.from({length:bag().size},(_,i)=>bag().getItem(i))
            .filter(s=>s?.typeId==="minecraft:nether_star");
        check(prop(p,"badge",false)&&stars().length===1&&stars()[0].nameTag.includes("圣诞纪念星"),"stamp reward");
        log("all 9 manual stamps and souvenir OK");

        for(const name of ["水晶球观景台","圣诞水晶球","雪村礼拜堂","雪村邮局","姜饼小屋"]){
            const site=HALLS[8][5].find(t=>t[0]===name);
            check(site,"missing "+name);
            if(name==="圣诞水晶球")await atlas("phone",name);
            else await choose(["水晶球导览",name]);
            await reach(site[1],8);
            log(name+" OK");
        }
        check(new Set(TRACKS.map(t=>t[0])).size===10,"duplicate district music");
        await listen(p);
        await reach(LISTEN[1],10);
        for(let x=164;x<170;x++)
            check(d.getBlock({x,y:65,z:-169}).typeId==="seasons:keyboard","keyboard "+x);
        await exitCoda(p);
        await reach(HALLS[8][5].find(t=>t[0]==="姜饼小屋")[1],8);
        log("hidden recital, keyboard and return OK");
        const id=findRows("mzc:book_and_quill_3")[0],r=CATALOG[id-1];
        check(r?.[0]==="book_and_quill_3"&&findRows("#"+id)[0]===id,"typewriter search");
        await choose(["人气互动",r[1],"前往展品"]);
        const origin=[r[10],64,r[11]];
        await reach(origin,r[5]);
        const b=d.getBlock({x:r[7],y:r[8],z:r[9]});
        check(b?.typeId==="mzc:"+r[0]&&recent(p)[0]===id,"exhibit "+id);
        p.lookAtLocation({x:r[12],y:r[13],z:r[14]});
        await wait(6);
        const hit=p.getBlockFromViewDirection({maxDistance:6,includePassableBlocks:true});
        check(hit?.block.typeId===b.typeId,"typewriter ray "+hit?.block.typeId);
        bag().setItem(7,new ItemStack("minecraft:stick"));
        await use(7,b.location,hit.face);
        await wait(3);
        check(b.permutation.getState("mzc:motion")>0,"idle typewriter");
        await wait(24);
        check(b.permutation.getState("mzc:motion")===0,"typewriter did not settle");
        log("exhibit "+id+" travel, aim, interaction and reset OK");

        await atlas("phone","筑梦庭院");
        await reach(HALLS[9][4][1],9);
        check(memory(p)&&prop(p,"built",false),"return point");
        const plot={x:384,y:63,z:61};
        p.teleport({x:384.5,y:64,z:63.5});
        await wait(5);
        bag().setItem(7,new ItemStack("minecraft:oak_planks"));
        await use(7,plot);
        await wait(6);
        check(d.getBlock(plot).above().typeId==="minecraft:oak_planks","studio placement");
        await use(0,{x:384,y:63,z:62},Direction.Up,true);
        await reach(origin,r[5]);
        check(count(p)===9&&stars().length===1,"progress after return");

        await atlas("phone","东岭雪原");
        await reach(east,9);
        const snowy={x:384,y:63,z:-114};
        check(d.getBlock(snowy)?.typeId==="minecraft:snow"&&!protectedCell(snowy),"east field");
        p.teleport({x:384.5,y:64,z:-111.5});
        await wait(5);
        bag().setItem(8,new ItemStack("mzc:book_and_quill_3"));
        await use(8,snowy);
        await wait(7);
        check(d.getBlock(snowy).above().typeId==="mzc:book_and_quill_3","east decoration");
        await choose(["筑梦庭院"]);
        await reach(HALLS[9][4][1],9);
        await choose(["东岭雪原"]);
        await reach(east,9);
        check(d.getBlock(snowy).above().typeId==="mzc:book_and_quill_3","east revisit");
        await use(0,{x:384,y:63,z:-110},Direction.Up,true);
        await reach(origin,r[5]);
        log("east construction, switching plots, original return point OK");
        // Revisit a stamped district before attending the play, so the UI
        // decoration and the full exit path are both exercised.
        await choose(["九馆地图","银湾渔港","到达展区入口"]);
        await reach(HALLS[2][4][1],2);
        await atlas("phone","雪幕剧场");
        const chair=HALLS[2][5].find(t=>t[0]==="雪幕剧场")[1];
        await until(()=>near(p,chair)&&testSong(p)==="theatre","quiet theatre");
        await wait(18);
        const couples=()=>residents().filter(m=>variant(m)>=58&&variant(m)<70);
        const quiet=()=>phase()===-1&&!dancers().length&&!couples().length;
        check(quiet()&&!testTrack(p),"automatic playback");
        function liveTrack(){
            const sound=testTrack(p);
            check(sound?.soundEventId==="seasons:ballroom"&&sound.recipient?.id===p.id,"ballroom sound recipient");
            check(sound.durationInfo?.duration===SCORE.durations[1]/20&&sound.durationInfo.isActive,"live ballroom sound");
            return sound;
        }
        const sign={x:3,y:71,z:-158};
        const checkSet=(state,name)=>{
            for(let n=0;n<state.length;n++){
                const [x,y,z]=SCORE.cells[n], expected=SCORE.blocks[state[n]];
                const b=d.getBlock({x,y,z});
                check(b?.typeId===expected,name+" "+[x,y,z]+" "+b?.typeId+" != "+expected);
            }
            log(name+" OK");
        };
        const state=SCORE.base.slice();
        checkSet(state,"resting stage");
        p.lookAtLocation({x:3.5,y:71.6,z:-157.1});
        await wait(3);
        await use(0,sign,Direction.South);
        check(phase()===1&&couples().length===12&&dancers().length===4,"play sign and opening cast");
        const opening=liveTrack();
        const initial=couples().map(a=>[a,a.location,a.getRotation().y]);
        await wait(53);
        const moved=initial.filter(([a,at,angle])=>a.isValid&&
            Math.hypot(a.location.x-at.x,a.location.z-at.z)>.15&&
            Math.abs((a.getRotation().y-angle+540)%360-180)>5);
        check(moved.length>=8,"moving and turning partners "+moved.length);
        const beforeMute=opening.durationInfo.getPlaybackPosition(), level=volume(p);
        check(beforeMute>1,"opening track did not advance");
        p.setDynamicProperty("seasons:volume",0);
        theatreGain(p);
        check(!testTrack(p)&&!opening.durationInfo.isActive,"mute did not stop the original sound");
        await wait(5);
        p.setDynamicProperty("seasons:volume",level);
        theatreGain(p);
        const resumed=liveTrack();
        check(resumed.id!==opening.id&&resumed.durationInfo.getPlaybackPosition()>=beforeMute,"resume missed the beat");
        perform(p,true);
        check(!testTrack(p)&&!resumed.durationInfo.isActive,"cancel did not stop sound");
        log("sign, live stream, mute, synced resume and cancel OK");
        await until(quiet,"cancel and clear both casts");
        checkSet(state,"interrupted curtain reset");
        await choose(["播放音乐"]);
        await until(()=>phase()===1,"ballroom restart");
        const encore=liveTrack();
        check(encore.id!==resumed.id&&encore.durationInfo.getPlaybackPosition()<1,"menu playback restart");
        const musicStart=system.currentTick, wallStart=Date.now();
        const elapsed=()=>Math.max(system.currentTick-musicStart,Math.floor((Date.now()-wallStart)/50));
        async function waitForMusic(seconds){
            while(elapsed()<seconds*20)await wait(Math.max(1,Math.min(30,seconds*20-elapsed())));
        }
        // Start by the two play signs and actually walk through the centre
        // between the two trios. Do not teleport across the dance floor.
        p.teleport({x:.5,y:71,z:-159.5},{facingLocation:{x:.5,y:72,z:-169}});
        await wait(4);
        p.moveToLocation({x:.5,y:71,z:-168.5});
        await until(()=>p.location.z< -167,"walk through the centre aisle");
        p.stopMoving();
        check(Math.abs(p.location.x-.5)<.6&&Math.abs(p.location.y-71)<.1,"level dance floor");
        log("walkable ballroom, 12 turning partners, manual cancel and restart OK");
        const merge=edits=>{for(let k=0;k<edits.length;k+=2)state[edits[k]]=edits[k+1];};
        let frame=0;
        for(const seconds of [16,45,82,125,141]){
            await waitForMusic(seconds);
            check(phase()===1,"song at "+seconds);
            const audio=liveTrack();
            const position=audio.durationInfo.getPlaybackPosition();
            check(audio.id===encore.id&&Math.abs(position-seconds)<2,"sound progress "+position+" at "+seconds);
            log("sound instance "+audio.id+" at "+position.toFixed(2)+"s");
            while(frame<playedFrames())merge(SCORE.runs[1][frame++][1]);
            checkSet(state,"stage and lamps at "+seconds+"s");
            const group=dancers(), dance= danceMode(seconds*20), mode=dance===3?0:dance===4?1:dance;
            check(group.length===4,"dancer count "+group.length);
            DANCERS.forEach((pos,i)=>{
                const a=group.find(m=>variant(m)===i+18);
                check(a&&near(a,pos)&&mark(a)===mode,"dance "+i+" at "+seconds+" mode "+(a&&mark(a)));
            });
            const people=couples();
            check(people.length===12&&BALLROOM.length===12,"ballroom count "+people.length);
            BALLROOM.forEach((_,i)=>{
                const a=people.find(m=>variant(m)===58+i);
                check(a&&mark(a)===dance,"partner "+i+" at "+seconds+" mode "+(a&&mark(a)));
                const {x,y,z}=a.location;
                check(y===71&&Math.abs(x-.5)>1.5&&Math.abs(x-.5)<11.5&&z>=-170&&z< -159,"outside floor "+i);
                if(dance===2)check(Math.abs(a.getRotation().y)<1,"bow "+i);
            });
        }
        await waitForMusic(SCORE.durations[1]/20);
        await until(quiet,"final curtain and both casts dismissed");
        checkSet(SCORE.base,"final reset");
        check(!testTrack(p)&&!encore.durationInfo.isActive,"music after curtain call");
        check(!world.getDynamicProperty("seasons:curtain_pending"),"unclean exit");
        await choose(["九馆地图","银湾渔港","到达展区入口"]);
        await reach(HALLS[2][4][1],2);
        return {halls:9,stamps:count(p),globe:5,tracks:12,exhibit:id,studio:true,east:true,theatre:true,partners:12,buttons};
    }finally{if(p.isValid)p.disconnect();}
}
system.afterEvents.scriptEventReceive.subscribe(e=>{
    if(e.id==="seasons:noel"&&["test","weather"].includes(e.message))
        test(e.message==="weather").then(r=>log("SUCCESS "+JSON.stringify(r))).catch(err=>log("FAIL "+err+" "+err.stack));
});
