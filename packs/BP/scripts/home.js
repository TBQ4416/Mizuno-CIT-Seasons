import {world,system} from "@minecraft/server";
import {ActionFormData,ModalFormData} from "@minecraft/server-ui";
import {toggleAwning} from "./wall.js";
import {feedback} from "./feedback.js";

const note="mzc:painting_decor_10", property="mzc:errands", busy=new Set();
const clean=value=>Array.from(String(value??"").replace(/§.?|[\x00-\x1f\x7f]/gu,"").trim()).slice(0,24).join("");
function read(p){
    const raw=p.getDynamicProperty(property);
    return raw?JSON.parse(raw):[];
}
function save(p,rows){
    p.setDynamicProperty(property,rows.length?JSON.stringify(rows):undefined);
    const done=rows.filter(row=>row.done).length;
    feedback(p,rows.length?"§6我的便笺 §f· 已完成 "+done+" / "+rows.length:"§f便笺已清空");
}
async function checklist(p,edit){
    const rows=read(p);
    if(!edit&&rows.length){
        const list=new ActionFormData().title("我的便笺").body("轻点一行，勾选或取消。");
        for(const row of rows)list.button((row.done?"§2[✓]  ":"[  ]  ")+row.text);
        list.button("编辑便笺");
        const r=await list.show(p);
        if(!p.isValid||r.canceled||r.selection===undefined)return;
        if(r.selection<rows.length){
            const row=rows[r.selection];
            row.done=!row.done;
            save(p,rows);
            return;
        }
    }
    const form=new ModalFormData().title("我的便笺");
    for(let i=0;i<3;i++)form.textField("第 "+(i+1)+" 行 · 最多 24 字","留空删除",{defaultValue:rows[i]?.text??""});
    form.submitButton("写好啦");
    const r=await form.show(p);
    if(!p.isValid||r.canceled||!r.formValues)return;
    const updated=r.formValues.map((value,i)=>{
        const text=clean(value);
        return {text,done:rows[i]?.text===text&&rows[i].done};
    }).filter(row=>row.text);
    save(p,updated);
}

function interact(e){
    const {block:b,player:p}=e;
    if(!p||e.cancel||e.itemStack)return;
    const type=b.typeId;
    if(type!==note&&!/^mzc:[a-z_]+_carpet_0a?$/.test(type))return;
    if("cancel" in e)e.cancel=true;
    const id=p.id;
    if(e.isFirstEvent===false||busy.has(id))return;
    busy.add(id);
    const pos=b.location,d=b.dimension,edit=p.isSneaking;
    system.run(async()=>{
        try{
            if(!p.isValid||p.dimension.id!==d.id||!d.isChunkLoaded(pos))return;
            const block=d.getBlock(pos);
            if(block?.typeId!==type)return;
            if(type===note){
                p.playSound("item.book.page_turn",{volume:.45});
                await checklist(p,edit);
            }else{
                const closed=toggleAwning(block);
                if(closed===undefined)return;
                d.playSound("random.click",block.center(),{volume:.38,pitch:closed?1.15:.85});
                feedback(p,closed?"§f已收起遮阳篷":"§f已展开遮阳篷");
            }
        }catch(err){if(p.isValid)console.warn("[Mizuno] Street: "+err);}
        finally{system.runTimeout(()=>busy.delete(id),4);}
    });
}
world.beforeEvents.playerInteractWithBlock.subscribe(interact);
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:home",{
        onPlayerInteract({block,player}){
            if(player&&!player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex))
                interact({block,player});
        }
    });
});
