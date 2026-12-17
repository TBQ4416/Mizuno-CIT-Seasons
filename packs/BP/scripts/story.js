import {system,world} from "@minecraft/server";
import {feedback} from "./feedback.js";

// Each book is a three-page tree. The two decisions index LL, LR, RL, RR.
// Keep every choice on one action-bar line so turning pages never needs a menu.
const books={
    book_3:{
        title:"猫邮局",sound:"mob.cat.meow",
        pages:[
            ["橘猫送来空信封","闻闻","回信"],
            ["一股海风，里面有沙","撒进水","铺窗台"],
            ["写给谁？","明天的我","橘猫"]
        ],
        endings:[
            "浴缸退潮了，露出一座螃蟹经营的邮局。",
            "窗台长出一片沙滩，橘猫晒了一整天太阳。",
            "回信昨天就到了，提醒你今天记得给橘猫开门。",
            "橘猫咬来一枚爪印章。明天起换你送信。"
        ]
    },
    book_3a:{
        title:"第十三站",sound:"note.iron_xylophone",
        pages:[
            ["终点后又停了一站","下车","留下"],
            ["站台的雨往天上落","撑伞","踩水"],
            ["售票员递来两张票","单程","往返"]
        ],
        endings:[
            "伞把你带到云顶，那儿停着一列开往春天的车。",
            "一脚踏进倒影，小时候的你正来车站接你。",
            "车票背面写着你的名字。恭喜上任，列车长。",
            "回到出发前一分钟，这次你赶上了和朋友的约定。"
        ]
    },
    book_4:{
        title:"借雨铺",sound:"bubble.pop",
        pages:[
            ["铺里只剩一瓶雨","借走","帮工"],
            ["瓶塞松了！","浇花","倒进茶壶"],
            ["拿什么做新雨？","露珠","眼泪"]
        ],
        endings:[
            "干花开了，花盆底下还长出一条彩虹。",
            "茶壶响起雷声。今晚的茶要等暴雨过去再喝。",
            "这场雨太轻了，只有蜘蛛网上挂满了小珍珠。",
            "老店主尝了一口，把雨送去给海补盐。"
        ]
    },
    book_4a:{
        title:"钟楼谜案",sound:"block.bell.hit",
        pages:[
            ["午夜少响一声","查齿轮","问守夜人"],
            ["齿缝里卡着一秒钟","放走","收进口袋"],
            ["他指向睡着的村庄","轻敲钟","举灯"]
        ],
        endings:[
            "晚了一秒的流星追上了同伴，钟楼又准了。",
            "每回拥抱快结束，你都能多要一秒。",
            "整村的猫一齐应声。原来第十二声一直是它们喊的。",
            "灯下的影子捂住双耳。你给钟楼缝了一副夜帽。"
        ]
    },
    book_5:{
        title:"深夜面馆",sound:"mob.villager.yes",
        pages:[
            ["末位客人是只影子","请坐","寻主人"],
            ["影子点了碗月光面","加蛋","加辣"],
            ["墙上还剩两道影子","追高的","追矮的"]
        ],
        endings:[
            "蛋黄升到天边，影子客人付了一枚日出。",
            "影子辣得直冒烟。隔壁烧烤摊连夜来拜师。",
            "高影子来自一棵树，它用一整秋的柿子付了账。",
            "矮影子停在你脚边。原来是你忙到忘了吃晚饭。"
        ]
    },
    book_5a:{
        title:"空白地图",sound:"note.flute",
        pages:[
            ["你画什么就有什么","画桥","画山"],
            ["桥的另一端没画完","画灯塔","擦掉桥"],
            ["山挡住了太阳","画隧道","画翅膀"]
        ],
        endings:[
            "第一盏灯亮起，搁浅在纸边的船纷纷靠岸。",
            "桥上的人跳进河里。你赶忙补画了一条鲸鱼。",
            "隧道通到纸背，那儿有人正从另一面画你。",
            "整座山飞向北方，留下一个山形的湖。"
        ]
    },
    book_6:{
        title:"云鲸",sound:"mob.dolphin.play",
        pages:[
            ["一头鲸搁浅在屋顶","推下水","唱歌"],
            ["水只够装一杯","喂它喝","泼向天"],
            ["云鲸跟着你哼起来","唱高音","唱低音"]
        ],
        endings:[
            "它缩成一尾蓝色的小鱼，住进了你的杯子。",
            "水珠连成一片天海，鲸尾一甩便游进了晚霞。",
            "最高的音符戳破雨云，雨水托起你们一起远航。",
            "云鲸打起呼噜。往后每夜，全镇都在海浪声里入睡。"
        ]
    },
    book_6a:{
        title:"雪山回声",sound:"dig.snow",
        pages:[
            ["山谷先喊了你的名字","答应","静听"],
            ["它说自己迷路了","指向山顶","指向木屋"],
            ["雪下传来敲击声","挖开","敲回去"]
        ],
        endings:[
            "回声登顶后再也下不来。如今它替山顶报天气。",
            "壁炉里传出一句欢迎回家。木屋找回了自己的声音。",
            "春天被冻在冰里，你把它揣进怀里慢慢捂开。",
            "雪地下面有支乐队，你成了它们的新鼓手。"
        ]
    }
};
const readers=new Map();
const address=b=>[b.dimension.id,b.x,b.y,b.z,b.typeId].join("/");
const empty=p=>!p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);

// Midpoints of the upright books in sixteenths. Rotate the *book* centre
// before measuring which side of it the reader sees. The narrow standing
// books are nearly a third of a block away from the block centre.
const centres={book_3:[0,3],book_4:[0,2.75],book_5:[-.05,-.27],book_6:[-.25,-5.01]};
function side(b,p,hit){
    const state=b.permutation;
    const facing=["north","east","south","west"].indexOf(state.getState("minecraft:cardinal_direction"));
    const yaw=(4*facing+[0,1,2,-1][state.getState("mzc:turn")])*Math.PI/8;
    const x=Math.cos(yaw),z=Math.sin(yaw);
    const [u,v]=centres[b.typeId.slice(4).replace(/a$/,"")];
    const eye=p.getHeadLocation(),ox=eye.x-b.x,oz=eye.z-b.z;
    const dx=ox-.5-(u*x-v*z)/16,dz=oz-.5-(u*z+v*x)/16;
    const ray=hit&&p.inputInfo?.lastInputModeUsed==="Touch"
        ? {x:hit.x-ox,z:hit.z-oz}:p.getViewDirection();
    // Sign of the horizontal cross product, independent of distance to
    // the selection box. A vertical camera still has a well-defined yaw.
    if(dx*dx+dz*dz<.0001&&hit){
        const a=p.getRotation().y*Math.PI/180;
        return Number((ox-hit.x)*Math.cos(a)+(oz-hit.z)*Math.sin(a)>0);
    }
    return Number(ray.x*dz-ray.z*dx>0);
}
function read(b,p,book,choice,reset){
    const property="mzc:story_"+b.typeId.slice(4);
    // Only the saved branch and four discovered ending bits survive logout.
    // Mirrors of the same book share this player's bookmark, never another's.
    const saved=p.getDynamicProperty(property)??0;
    let page=reset?0:saved&3,seen=saved>>2;
    if(page>2)page=0;
    const next=choice===undefined||reset?page:2*page+1+choice;
    const ending=next>=3;
    let text;
    if(ending){
        const i=next-3,stamp=1<<i;
        const fresh=!(seen&stamp);
        seen|=stamp;
        const total=[1,2,4,8].filter(bit=>seen&bit).length;
        text=(fresh?"§6新":"§7")+"结局 "+"ABCD"[i]+" · "+total+"/4  §f"+book.endings[i];
    }else{
        const [line,left,right]=book.pages[next];
        const intro=reset?"重读":choice===undefined&&page?"续读":"";
        text="§6"+intro+(next?"":"《"+book.title+"》")+"§f"+line+"  §a点左 "+left+" §b右 "+right;
    }
    const updated=(seen<<2)|(ending?0:next);
    if(updated!==saved)p.setDynamicProperty(property,updated);
    feedback(p,text);
    b.dimension.playSound(ending?book.sound:"item.book.page_turn",b.center(),
        {pitch:ending ? .92+.09*(next-3) : 1,volume:ending ? .34 : .28});
    return !ending;
}
function interact(e){
    const {block:b,player:p}=e,id=b.typeId;
    if(!p||e.cancel||e.itemStack||!id.startsWith("mzc:")||!Object.hasOwn(books,id.slice(4)))return;
    e.cancel=true;
    const now=system.currentTick,previous=readers.get(p.id),key=address(b);
    if(e.isFirstEvent===false||previous?.key===key&&now-previous.tick<3)return;
    // A click after a pause or at another copy only shows the saved prompt.
    const choosing=previous?.key===key&&previous.open&&now-previous.tick<120;
    const reset=p.isSneaking,loc=b.location,d=b.dimension;
    const choice=choosing&&!reset?side(b,p,e.faceLocation):undefined;
    const current={key,tick:now,open:false};
    readers.set(p.id,current);
    system.run(()=>{
        if(readers.get(p.id)!==current||!p.isValid||!empty(p)||!d.isChunkLoaded(loc))return;
        if(p.dimension.id!==d.id||!["survival","creative"].includes(String(p.getGameMode()).toLowerCase()))return;
        const a=d.getBlock(loc);
        if(a?.typeId!==id||(p.location.x-a.x-.5)**2+(p.location.y-a.y-.5)**2+(p.location.z-a.z-.5)**2>64)return;
        current.open=read(a,p,books[id.slice(4)],choice,reset);
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
world.afterEvents.playerLeave.subscribe(({playerId})=>readers.delete(playerId));
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:story",{
        onPlayerInteract({block,player,faceLocation}){
            if(player&&empty(player))interact({block,player,faceLocation});
        }
    });
});
