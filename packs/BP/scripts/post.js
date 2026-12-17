import {system,world} from "@minecraft/server";

const verses=[
    "§a春 §f· 燕子衔泥过，桃花落满溪。",
    "§b夏 §f· 荷叶藏新雨，蜻蜓点水来。",
    "§6秋 §f· 暮色沉山径，枫红染客衣。",
    "§b冬 §f· 风停松雪落，灯暖故人归。"
];
const letters=[
    ["林间面包房","你画的麦穗收到了。我在今天的第一炉面包上，也划了一道小小的麦穗。"],
    ["岬角灯塔","雾散了。刚才有只海鸥来敲玻璃，它的脚印也一并寄给你。"],
    ["山顶观星台","昨夜有颗流星落在你的信纸上。把信举到灯下，那一点金色就是它。"],
    ["雪松小站","末班车带来了你的信。候车室的炉火还旺着，窗边给你留了个位子。"]
];
const PAGE="mzc:page", active=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z].join("/");
const stay= (p,d,l)=>p.isValid&&p.dimension.id===d.id&&
    (p.location.x-l.x-.5)**2+(p.location.y-l.y-.5)**2+(p.location.z-l.z-.5)**2<64;
const say=(p,line)=>p.onScreenDisplay.setActionBar(line);
function play(b,id,pitch=1,volume=.46){
    b.dimension.playSound(id,b.center(),{volume,pitch});
}

// Independent bookmarks, only for the current visit. Neither affects any other action.
const versePages=new Map(), letterPages=new Map();
function nextPage(p,pages,length){
    const i=pages.get(p.id)??0;
    pages.set(p.id,(i+1)%length);
    return i;
}
world.afterEvents.playerLeave.subscribe(({playerId})=>{
    versePages.delete(playerId);
    letterPages.delete(playerId);
});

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
    let frames,beat;
    if(b.typeId==="mzc:book_1"){
        frames=[[1,3],[2,3],[3,3]];
        beat=(v,i)=>{
            if(!i)play(v,"item.book.page_turn",1.12);
            star(v,.24*(1-i),i===1 ? .61 : .41,.05);
            if(i===2&&stay(p,v.dimension,v.location))say(p,verses[nextPage(p,versePages,verses.length)]);
        };
    }else if(b.typeId==="mzc:book_and_quill_1"){
        frames=writing;
        beat=(v,i)=>{
            if(i===0||i===3||i===5)play(v,"brush.generic",1.25+i*.04,.36);
            if(i===7){
                play(v,"block.cartography_table.use",1.28);
                paper(v);
                if(stay(p,v.dimension,v.location))say(p,"§6落笔 §f· 见字如晤，愿你平安。");
            }
        };
    }else if(b.typeId==="mzc:book_and_quill_2"){
        frames=unfold;
        beat=(v,i)=>{
            if(i===0)play(v,"item.book.page_turn",.9);
            if(i!==2||!stay(p,v.dimension,v.location))return;
            const n=nextPage(p,letterPages,letters.length);
            const [name,body]=letters[n];
            p.sendMessage("§6"+name+"来信\n§f"+body);
            play(v,"note.chime",.8+n*.19);
            paper(v);
        };
    }else if(b.typeId==="mzc:paper_2"){
        frames=[[1,3],[2,3],[3,3],[2,2],[1,3],[0,3],[1,2],[2,2],[1,2]];
        beat=(v,i)=>{
            if([0,2,6,8].includes(i))play(v,"note.banjo",.7+i*.095);
            if(i===2||i===7)paper(v,i===2?2:1);
        };
    }else if(b.typeId==="mzc:book_10"){
        frames=recital;
        say(p,"§6花溪小夜曲 ♪");
        beat=(v,i)=>{
            if(!i)play(v,"item.book.page_turn",.8);
            if(i>=2&&i<18)concert(v,i-2);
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
