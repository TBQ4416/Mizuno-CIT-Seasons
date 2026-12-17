import {forms,masks} from "./leaf_data.js";

export {forms};
export const leaves=new Set("oak spruce birch jungle acacia dark_oak mangrove cherry azalea flowering_azalea pale_oak".split(" ").map(n=>"minecraft:"+n+"_leaves"));
leaves.add("minecraft:azalea_leaves_flowered");
const sides=["west","east","below","above","north","south"];
// Upright empty wraps keep their native model against a plain wall. Only a
// touching wrap or real leaves require cutting away individual decorations.
export function joined(b){
    for(const side of sides){
        let id;
        try{id=b[side]()?.typeId;}catch{continue;}
        if(leaves.has(id)||forms.includes(id))return true;
    }
    return false;
}
// The stable Script API does not provide a general full-face test. Only
// recognise known full blocks here; flowers, panes, stairs and rails leave
// the ornament visible.
const full=/(?:^|_)(?:stone|cobblestone|deepslate|dirt|sand|gravel|grass_block|podzol|mycelium|log|wood|(?:crimson|warped)_stem|hyphae|planks|bricks|sandstone|terracotta|concrete|concrete_powder|wool|ore|quartz_block|obsidian|bedrock|andesite|granite|diorite|calcite|tuff|basalt|blackstone|netherrack|mud|clay|snow_block|bookshelf|crafting_table|barrel|hay_block|packed_ice|blue_ice|glowstone|sea_lantern|(?:iron|gold|diamond|netherite|emerald|coal|lapis|redstone|copper|amethyst|moss)_block)$/;
function covers(id){
    if(leaves.has(id)||forms.includes(id))return true;
    return id.startsWith("minecraft:")&&full.test(id.slice(10));
}
export function conceal(b,e,form,yaw,roll,force=false){
    const row=masks[form][roll*16+yaw];
    const old=e.getProperty("mzc:hidden");
    let mask=0;
    for(let i=0;i<6;i++){
        if(!row[i])continue;
        let neighbour;
        try{neighbour=b[sides[i]]();}catch{}
        // At chunk boundaries keep the last result until the neighbour loads.
        if(!neighbour)mask|=old&row[i];
        else if(covers(neighbour.typeId))mask|=row[i];
    }
    if(force||old!==mask)e.setProperty("mzc:hidden",mask);
}
