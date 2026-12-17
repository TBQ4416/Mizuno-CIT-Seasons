import {system,world} from "@minecraft/server";

// Postcards, destinations and cancellations belong to the visitor. All correspondence
// is fictional and local. No chat input, other players' inventories or spawned items.
const stamps="mzc:post_stamps", dest="mzc:post_to", inbox="mzc:post_waiting", album="mzc:post_read";
const letters=[
    ["林间面包房","你画的麦穗收到了。我在今天的第一炉面包上，也划了一道小小的麦穗。"],
    ["岬角灯塔","雾散了。刚才有只海鸥来敲玻璃，它的脚印也一并寄给你。"],
    ["山顶观星台","昨夜有颗流星落在你的信纸上。把信举到灯下，那一点金色就是它。"],
    ["雪松小站","末班车带来了你的信。候车室的炉火还旺着，窗边给你留了个位子。"]
];
const PAGE="mzc:page", active=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const count=mask=>letters.reduce((n,_,i)=>n+((mask>>i)&1),0);
const stay= (p,d,l)=>p.isValid&&p.dimension.id===d.id&&
    (p.location.x-l.x-.5)**2+(p.location.y-l.y-.5)**2+(p.location.z-l.z-.5)**2<64;
const say=(p,line)=>p.onScreenDisplay.setActionBar(line);
function play(b,id,pitch=1,volume=.46){
    b.dimension.playSound(id,b.center(),{volume,pitch});
}

export function stamp(p,kind){
    const bit=kind==="flower"?1:2;
    if(!p.isValid)return;
    const have=p.getDynamicProperty(stamps)??0;
    if(have&bit)return;
    p.setDynamicProperty(stamps,have|bit);
    const tip=have?"§6双戳集齐！§f 空手展开双轴卷轴。":
        (bit===1?"再用平放的钓鱼竿钓一条鱼。":"再点浇水壶，接着点一盆花。");
    p.sendMessage("§6花溪邮局 §f· 收到"+(bit===1?"§a花蝶":"§b溪鱼")+"邮戳 §f"+tip);
}

function pose(b,n){
    const v=b.permutation;
    if(v.getState(PAGE)!==n)b.setPermutation(v.withState(PAGE,n));
}
function framePoint(b,x,y,z){
    const v=b.permutation;
    const heading=["north","east","south","west"].indexOf(v.getState("minecraft:cardinal_direction"));
    const a=(4*heading+[0,1,2,-1][v.getState("mzc:turn")])*Math.PI/8;
    const c=Math.cos(a),s=Math.sin(a);
    return {x:b.x+.5+x*c-z*s,y:b.y+y,z:b.z+.5+x*s+z*c};
}
// Reuse the original wax-sealed letter, including its uneven paper edges.
function paper(b,n=1){
    for(let i=0;i<n;i++)
        b.dimension.spawnParticle("mzc:post_letter",framePoint(b,(i-(n-1)/2)*.18,.28,0));
}
function star(b,x,y,z){
    b.dimension.spawnParticle("mzc:post_spark",framePoint(b,x,y,z));
}
function concert(b,i){
    // Two short phrases, an answering flute and a final held chord.
    const melody=[0,4,7,9,7,4,2,0,2,4,7,12,9,7,4,0];
    play(b,i<8?"note.harp":"note.flute",.8*2**(melody[i]/12),.52);
    if(i%4===0||i===15)play(b,"note.guitar",.6*2**([0,7,5,7,0][i===15?4:i>>2]/12),.4);
    if(i%4===0)paper(b);
    // Draw a petal on each side, in the same local plane as the unfolded scroll.
    for(let j=0;j<3;j++){
        const t=(i*3+j)*Math.PI/24, r=.48*Math.sin(2*t);
        star(b,r*Math.cos(t),.95+r*Math.sin(t),.02);
    }
}
const unfold=[[1,3],[2,3],[3,16],[2,3],[1,3]];
const writing=[[1,4],[2,3],[3,3],[4,3],[3,3],[2,3],[3,3],[4,4],[1,4]];
const recital=[[1,3],[2,3],...Array.from({length:16},()=>[3,5]),[2,3],[1,3]];

function act(b,p){
    const key=address(b);
    if(active.has(key))return;
    const target=p.getDynamicProperty(dest)??0, waiting=p.getDynamicProperty(inbox);
    const collected=p.getDynamicProperty(album)??0;
    const have=p.getDynamicProperty(stamps)??0;
    let frames,beat;
    if(b.typeId==="mzc:book_1"){
        const next=(target+(p.isSneaking?3:1))%4;
        p.setDynamicProperty(dest,next);
        say(p,"§6寄往 "+letters[next][0]+" §7· §f"+(waiting===undefined?"点纸张与羽毛笔寄信":"先去拆信，再寄下一封"));
        frames=[[1,3],[2,3],[3,3]];
        beat=(v,i)=>{if(!i)play(v,"item.book.page_turn",1.12);};
    }else if(b.typeId==="mzc:book_and_quill_1"){
        if(waiting!==undefined){
            say(p,"§e"+letters[waiting][0]+"的回信到了 §f· 点信件与羽毛笔拆信");
            return;
        }
        say(p,"§6写给"+letters[target][0]+"…");
        frames=writing;
        beat=(v,i)=>{
            if(i===0||i===3||i===5)play(v,"brush.generic",1.25+i*.04,.36);
            if(i===7&&stay(p,v.dimension,v.location)&&p.getDynamicProperty(inbox)===undefined){
                p.setDynamicProperty(inbox,target);
                say(p,"§a信已寄出 §f· 点信件与羽毛笔收取回信");
                play(v,"block.cartography_table.use",1.28);
                paper(v);
            }
        };
    }else if(b.typeId==="mzc:book_and_quill_2"){
        frames=unfold;
        beat=(v,i)=>{
            if(i===0)play(v,"item.book.page_turn",.9);
            if(i!==2||!stay(p,v.dimension,v.location))return;
            if(waiting===undefined||p.getDynamicProperty(inbox)!==waiting){
                say(p,"§7信封里还没有回信 §f· 翻书选地点，点纸张与羽毛笔寄信");
                return;
            }
            const next=(p.getDynamicProperty(album)??0)|(1<<waiting);
            p.setDynamicProperty(album,next);
            p.setDynamicProperty(inbox,undefined);
            const [name,body]=letters[waiting];
            p.sendMessage("§6来自"+name+"的回信 §7· "+count(next)+"/4\n§f"+body);
            say(p,"§6"+name+" §f· 已收集 "+count(next)+"/4 §7· 潜行翻开卷轴重读");
            play(v,"note.chime",.8+waiting*.19);
            if(next===15&&collected!==15)paper(v,5);
        };
    }else if(b.typeId==="mzc:paper_2"){
        frames=[[1,3],[2,3],[3,3],[2,2],[1,3],[0,3],[1,2],[2,2],[1,2]];
        beat=(v,i)=>{
            if([0,2,6,8].includes(i))play(v,"note.banjo",.7+i*.095);
            if(i===2||i===7)paper(v,i===2?2:1);
        };
    }else if(b.typeId==="mzc:book_10"){
        const review=p.isSneaking;
        frames=have===3&&!review?recital:unfold;
        if(review){
            const saved=letters.map(([name,msg],i)=>collected&(1<<i)?"§6"+name+" §f"+msg:"").filter(Boolean);
            p.sendMessage(saved.join("\n")||"§7还没有收藏的回信。用羽毛笔寄出第一封吧。");
        }else if(have===3){
            say(p,"§6花蝶与溪鱼 §f· 双戳小夜曲 ♪");
        }else{
            say(p,"§6邮戳 "+(have===0?0:1)+"/2 §f· "+(have&1?"听铃钓鱼":have&2?"浇花引蝶":"浇花引蝶，听铃钓鱼")+" §7· 回信 "+count(collected)+"/4");
        }
        beat=(v,i)=>{
            if(!i)play(v,"item.book.page_turn",.8);
            if(frames===recital&&i>=2&&i<18)concert(v,i-2);
        };
    }else return;

    const d=b.dimension,l=b.location,id=b.typeId,token={};
    active.set(key,token);
    function tick(i){
        if(active.get(key)!==token)return;
        try{
            const v=d.getBlock(l);
            if(v?.typeId!==id||(i&&v.permutation.getState(PAGE)!==frames[i-1][0])){
                active.delete(key);
                return;
            }
            if(i===frames.length){
                active.delete(key);
                pose(v,0);
                return;
            }
            const [n,time]=frames[i];
            pose(v,n);
            beat(v,i);
            system.runTimeout(()=>tick(i+1),time);
        }catch{active.delete(key);}
    }
    tick(0);
}
function interact(e){
    if(e.cancel||e.itemStack||!e.player||!e.block.typeId.startsWith("mzc:")||e.block.permutation.getState(PAGE)===undefined)return;
    e.cancel=true;
    if(e.isFirstEvent===false)return;
    const p=e.player,d=e.block.dimension,l=e.block.location,id=e.block.typeId;
    system.run(()=>{
        if(!stay(p,d,l)||!d.isChunkLoaded(l)||!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const b=d.getBlock(l);
        if(b?.typeId===id)act(b,p);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    const stop=({block})=>active.delete(address(block));
    r.registerCustomComponent("mzc:post",{
        onPlace:stop,onBreak:stop,
        onPlayerInteract({block,player}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({player,block});
        }
    });
    r.registerCustomComponent("mzc:post_reset",{
        onTick({block}){if(!active.has(address(block)))pose(block,0);}
    });
});
