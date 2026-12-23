import {world,system,ItemStack} from "@minecraft/server";
import {ActionFormData,ModalFormData} from "@minecraft/server-ui";
import {CAT,G,TAKE,HINTS,WALL,VASES,VERSION} from "./catalog.js";

const ID="mzc:", PAGE=15, ROWS=[-11,-18,-25], COLS=[-8,-4,0,4,8];
// Centre each row independently: five tabletop pieces, four tubs, three tall vases.
const VASE_CELLS=[0,1,2,3,4,5,6,8,9,11,12,13];
const STREET=[
  "painting_2c","painting_3c","painting_3b","painting_5c","painting_8",
  "painting_decor_51a","painting_decor_10","painting_decor_51","painting_decor_51e","painting_decor_91",
  "oak_sign_bakery","green_carpet_0a","egg_3","spruce_sign_coffee","oak_sign_2"
];
// A searchable loop, independent of the normal feather tour and saved category IDs.
const PAINTINGS=[
  "1b","4g","3a","2d","3", "2a","2b","2e","1d","5", "4h","4j","6e","6f","4k",
  "1a","2f","7","1c","4f", "6","6a","6b","6c","6d", "5a","5b","4i","4e","4d",
  "1","2","7a","4","4a", "4b","4c","3b","2c","5c", "3c","8"
].map(k=>"painting_"+k);
const CANVAS={title:"会动的画 · "+PAINTINGS.length+" 幅",keys:PAINTINGS,shelf:"canvas"};
const POCKET=[
  "bone_1","barrel_0d","barrel_0","barrel_1b","bone_1a",
  "glass_bottle_0","glass_bottle_4","glass_bottle_5","glass_bottle_8","glass_bottle_10",
  "chest_1","chest_2","chest_2a","chest_3","chest_4",
  "barrel_0a","barrel_0b","bone_0","barrel_0c","barrel_1d",
  "barrel_1","barrel_1a","glass_bottle_1","barrel_1c","glass_bottle_1a",
  "glass_bottle_2","glass_bottle_2a","glass_bottle_3","glass_bottle_6","glass_bottle_7",
  "glass_bottle_9","glass_bottle_11","glass_bottle_12"
];
const STUDIO=[
  "painting_0d","painting_0a","painting_0","painting_0c","painting_0b",
  "oak_sapling_4","oak_sapling_5","oak_sapling_6","oak_sapling_7","oak_sapling_8",
  "sugar_1a","sugar_3","book_3","book_3a","book_4"
];
const STUDIO_ALL=[...STUDIO,
  "sugar_1","sugar_1b","sugar_5","sugar_5a","bucket_0",
  "milk_bucket_2","book_4a","book_5","book_5a","book_6","book_6a"
];
const studioSave="§e换展会清空台上的盆景、画板和棋局。§f画作、书签、已存的录音按人和款式保留。潜行点未打开的同款画框恢复上次画作。";
const FAIR=[
  "spruce_sapling_0","snow_block_1","spruce_sapling_1","snow_block_1a","bamboo_0",
  "water_bottle_7","sugar_6","water_bottle_2","water_bottle_7a","water_bottle_6",
  "glowstone_dust_0","redstone_0","gunpowder_0","blaze_powder_0","nether_wart_1"
];
// Keep the opening tour short. A search can loop through the entire market.
const FAIR_EXTRAS=[
  "spruce_leaves_3","spruce_leaves_2a","spruce_leaves_2","spruce_leaves_2b","spruce_leaves_3a",
  "candy_cane","cookie_2","painting_decor_90","cookie_3","candy_cane_0",
  "water_bottle_0","milk_bucket_1","snowball_0","sugar_7","water_bottle_7b",
  "painting_decor_20","pumpkin_0","totem_of_undying_0","pumpkin_1","painting_decor_20a",
  "nether_wart_0","cauldron_0","water_bottle_1","water_bottle_1a","water_bottle_1b",
  "water_bottle_3","water_bottle_3a","water_bottle_4","water_bottle_5"
];
const FAIR_ALL=[...FAIR,...FAIR_EXTRAS];
const TRAVEL=[
  "crafting_table_0","crafting_table_1a","crafting_table_5","crafting_table_7","crafting_table_6a",
  "cartography_table_0","cartography_table_0a","leather_1","painting_decor_16","shield_0",
  "book_1a","paper_4","chest_10","book_11","enchanted_book_2"
];
const KITCHEN=[
  "raw_beef_1","sugar_2","cauldron_3","cauldron_2","barrel_2",
  "apple_1","golden_apple_1","sweet_berries_1","glow_berries_1","egg_0",
  "honey_bottle_1","milk_bucket_7","heavy_weighted_pressure_plate_0","bowl_5c","milk_bucket_4"
];
const CREEK=[
  "blue_orchid_1","sunflower_0","water_bucket_3","pink_tulip_0a","dandelion_1",
  "bucket_of_tropical_fish_0","bucket_of_cod_0","fishing_rod_1","bucket_of_salmon_0","bucket_of_pufferfish_0",
  "paper_2","book_1","book_and_quill_1","book_and_quill_2","book_10"
];
const MOMENTS=[
  "cauldron_1","cauldron_4","milk_bucket_3","milk_bucket_5","cauldron_4b",
  "potion_0","splash_potion_0","cauldron_0a","lingering_potion_0","enchanted_book_1",
  "gold_block_0","light_weighted_pressure_plate_0","book_and_quill_4","chest_0","gold_block_1"
];
// The opening exhibits share a menu order, a viewing angle and a free hand.
// "kitchen" is already the full cookware category in saved galleries.
const SHOWCASES=[
  {id:"home_demo",keys:STREET,title:"画里的小街",subtitle:"会动的画、双层抽屉、便笺与店铺",icon:"painting",hints:[
    "§6画里的小街 §f· 空手点正中的风车，潜行点画可停下。指南针选「会动的画」看全部 "+PAINTINGS.length+" 幅。",
    "§b第二排 §f· 试着把花存入抽屉上层或下层，空手点同一层取回。便笺只给你看，右边还有一窝小蝙蝠。",
    "§a第三排 §f· 翻招牌、收起遮阳篷，点风向标看天色。§e换页前请取空展台抽屉。"
  ]},
  {id:"pocket_demo",keys:POCKET,title:"口袋游园会",subtitle:"捉迷藏、小狗、泡泡和建筑小工具",icon:"bone",hints:[
    "§6口袋游园会 §f· 空手点正中果桶开局。看花栗鼠从哪边探头，就点它下方的桶。每局五回合，潜行点退出。",
    "§b第一排 §f· 鱼桶里有小海獭，半桶是快手模式。点两侧狗碗叫小狗，再点看表演，潜行点送它回家。",
    "§a第二排 §f· 点瓶子吹泡泡，闪金时再点。§6第三排 §f· 木箱量地、画圆、查背包、计数和选配色。",
    "§e共 "+POCKET.length+" 件 · 羽毛翻下页，纸翻上页。指南针搜索「游园」可在三页内循环。"
  ]},
  {id:"studio_demo",keys:STUDIO,title:"小小创作室",subtitle:"画画、修盆景、录节奏与选剧情",icon:"painting",hints:[
    "§6小小创作室 §f· 空手点正中黑板，再点格子上色，重复点换色。潜行点格子擦除，潜行点边框收起。",
    "§b第一排 §f· 左起为左右镜像画、井字棋、6×6 画板、熄灯谜题、四向对称画。第二排点盆景左、中、右枝开花，潜行修剪。",
    "§a第三排 §f· 在同一件罐子上敲左、中、右，潜行点保存或回放。点书的两侧选剧情。搜索「创作」可翻看全部 "+STUDIO_ALL.length+" 件。",
    studioSave
  ]},
  {id:"fair_demo",keys:FAIR,title:"雪夜集市",subtitle:"打雪仗、接冰块与放烟花",icon:"snowball",hints:[
    "§b雪夜集市 §f· 空手点正中的白树看雪景水晶球，点两旁的雪人打雪仗。沿左右通道去后排。",
    "§6第二排 §f· 点咖啡豆罐看拉花。点正中的冰桶开局，冰块滑进金框时再点。潜行点冰桶退出。",
    "§e第三排 §f· 空手点中间纸上的火药放烟花，连点三次看压轴烟花。用指南针搜索「雪夜」，翻看全部 "+FAIR_ALL.length+" 件。"
  ]},
  {id:"travel_demo",keys:TRAVEL,title:"旅人工坊",subtitle:"画小鱼、记路标与猜宝石",icon:"diamond",hints:[
    "§6旅人工坊 §f· 空手点正中的工具箱估算铺地用料。右边的红蓝油漆罐画小鱼，粉色罐画樱花。",
    "§a第二排 §f· 点皮质背包记下路标，再点测距，潜行点背包清除。左右通道都能走到后排。",
    "§b第三排 §f· 点冒险宝箱记住蓝宝石，等金壳换位两次后，点箱子的左、中或右。潜行点箱退出。"
  ]},
  {id:"kitchen_demo",keys:KITCHEN,title:"炉边小厨",subtitle:"果篮、汤锅与接煎蛋",icon:"egg",hints:[
    "§6炉边小厨 §f· 空手点正前方的汤锅掀盖。沿两侧通道往里走，第二排有会画爱心的甜浆果篮。",
    "§e接煎蛋 §f· 点第一排右数第二个单柄锅，看到绿色「§a接！§f」再点。连续接住三次过关，潜行点锅退出。",
    "§6第三排 §f· 点厨房秤计时，点餐具的左、中、右听不同的音，点白瓷杯看游戏时间。"
  ]},
  {id:"creek",keys:CREEK,title:"花溪邮局",subtitle:"引蝶、跃鱼与书信",icon:"paper",hints:[
    "§a花溪邮局 §f· 空手点任意一件就能玩。点花招蝶，点鱼桶看小鱼跃出水面。",
    "§6第三排 §f· 翻书读诗、拆信读短笺，或点最右边的卷轴听《花溪小夜曲》。"
  ]},
  {id:"moments",keys:MOMENTS,title:"茶香与星光",subtitle:"茶会、炼金与回声琴",icon:"book_enchanted",hints:[
    "§6茶香与星光 §f· 空手点茶具或滴滤壶，看看杯口的爱心。点坩埚能轮流欣赏七种星光。",
    "§e第三排 §f· 点电脑开始回声琴，按亮灯顺序点左、中、右，潜行退出。"
  ]}
];
const showcase=id=>SHOWCASES.find(g=>g.id===id);
const SAMPLE_FLOWERS=["minecraft:poppy","minecraft:red_tulip","minecraft:cornflower"];
const LIFE=["item_frame_0","oak_sign_1","clock_0b","spruce_leaves_1","oak_leaves_2","rabbit_stew_0","cake_1","honey_bottle_2","milk_bucket_6","book_and_quill_3","skeleton_skull_0","oak_log_2","white_banner_1","cartography_table_1","milk_bucket_4a"];
const CONNECT=["glass_blue","je_oak_fence","glass_cyan","je_oak_fence_gate","glass_yellow","glass_brown","glass_gray","glass_light_blue","glass_light_gray","glass_lime","glass_magenta","glass_orange","glass_pink","glass_purple","glass_red"];
const BEDS=["bed_0","torch_0","bed_2","clock_1a","bed_1","bed_3","clock_1","bed_4","torch_1","bed_5","oak_log_2","rabbit_hide_1","white_banner_1","white_wool_0","torch_0a"];
const TOYS=["rabbit_hide_1","creeper_head_0","snow_block_0","white_wool_0","white_wool_0a","raw_porkchop_4","egg_1","pink_wool_0","creeper_head_1","rabbit_hide_1c","rabbit_hide_1e","rabbit_hide_1b","creeper_head_2","rabbit_hide_1a","egg_2","rabbit_hide_1d","orange_wool_0","magenta_wool_0","light_blue_wool_0","yellow_wool_0","lime_wool_0","gray_wool_0","light_gray_wool_0","cyan_wool_0","purple_wool_0","blue_wool_0","brown_wool_0","green_wool_0","red_wool_0","black_wool_0"];
const ALL=Object.keys(CAT);
const TOOLS_TOY=["noteblock","carrot","wheat","wheat_seeds","snowball","gunpowder"].map(s=>"minecraft:"+s);
function pageSize(id){return id==="toys"?TOYS.length:PAGE;}
function toyCell(i){
  // Five in the back, three in front (one centered in the last group).
  const [x,z]=[[0,ROWS[0]],[-8,ROWS[1]],[8,ROWS[1]],[0,ROWS[2]]][Math.floor(i/8)];
  const u=i%8;
  return [x+(u<5?u-2:i>=24?0:u-6),1,z+(u<5?2:3)];
}
const DEPTH=["milk_bucket_5","honey_bottle_1","honey_bottle_2","honey_bottle_0","sugar_6","cookie_0","glass_bottle_8","water_bottle_1","water_bottle_1a","water_bottle_1b","water_bottle_3","water_bottle_5","bowl_3","milk_bucket_1","sugar_5","sugar_5a","sugar_7","glass_bottle_0","glass_bottle_1","glass_bottle_1a","glass_bottle_2","glass_bottle_2a","glass_bottle_3","glass_bottle_4","water_bottle_0","water_bottle_6","water_bottle_7","water_bottle_7a","water_bottle_7b","potion_0","splash_potion_0","lingering_potion_0"];
const SHUTTERS=["birch_trapdoor_1","oak_trapdoor_1","spruce_trapdoor_1"];
// Shared with the offline catalog. Keep this array in JSON syntax, one row per shelf.
const FRONTS=["painting_7a","painting_7","painting_1","painting_1a","painting_1b","painting_1c","painting_1d","lantern_0","lantern_0_top"];
const RENDER=[
  "white_banner_1","bucket_of_cod_0","water_bottle_2","white_banner_2","white_banner_3",
  "white_banner_4","bucket_of_pufferfish_0","bucket_of_salmon_0","bucket_of_tropical_fish_0","bucket_of_tropical_fish_1",
  "dark_oak_fence_1","iron_bars_1","water_bucket_0","water_bucket_4","white_banner_0"
];
const REVIEW=["torch_3_wall","flower_pot_0","honey_bottle_1","bed_5","oak_sign_bakery","painting_decor_50","torch_8_wall","water_bottle_7","painting_decor_41","bread_5","dark_oak_fence_0","book_9","black_carpet_0","cauldron_4","painting_decor_20","acacia_fence_0","acacia_fence_1","apple_1_top","bamboo_0","bed_0","bed_1","bed_2","bed_4","beetroot_1_top","beetroot_soup_0","birch_fence_0","birch_fence_1","blaze_powder_0","book_10","book_7","book_8","bowl_0","bowl_1","bread_2","bucket_0","carrot_1","carrot_1_top","cauldron_4a","cauldron_4b","cauldron_4c","cauldron_4d","cauldron_6","crafting_table_6","crafting_table_6a","crafting_table_7","crafting_table_7a","dark_oak_fence_1","enchanted_book_0","flower_pot_0a","flower_pot_0b","glass_bottle_4","glowstone_dust_0","golden_apple_1_top","gunpowder_0","honey_bottle_2","jungle_sapling_4","lava_bucket_0","melon_seeds_0","milk_bucket_0","milk_bucket_5","mushroom_stew_0","nether_wart_0","oak_sapling_1_top","oak_sign_2","painting_8","painting_decor_12","painting_decor_13","painting_decor_20a","painting_decor_50a","painting_decor_50b","painting_decor_50c","painting_decor_50d","painting_decor_50e","rabbit_stew_0","raw_rabbit_0","redstone_0","torch_3","torch_3a","torch_3a_wall","torch_3b","torch_3b_wall","torch_4","torch_4_wall","torch_4a","torch_4a_wall","torch_4b","torch_4b_wall","torch_6","torch_7","torch_7_wall","torch_8","water_bottle_7a","water_bottle_7b","water_bucket_0","water_bucket_4","white_banner_1","white_banner_2","white_banner_3","black_carpet_0a","blue_carpet_0","blue_carpet_0a","brown_carpet_0","brown_carpet_0a","cyan_carpet_0","cyan_carpet_0a","gray_carpet_0","gray_carpet_0a","green_carpet_0","green_carpet_0a","light_blue_carpet_0","light_blue_carpet_0a","light_gray_carpet_0","light_gray_carpet_0a","lime_carpet_0","lime_carpet_0a","magenta_carpet_0","magenta_carpet_0a","orange_carpet_0","orange_carpet_0a","pink_carpet_0","pink_carpet_0a","purple_carpet_0","purple_carpet_0a","red_carpet_0","red_carpet_0a","white_carpet_0","yellow_carpet_0","yellow_carpet_0a","acacia_sign_armorer","acacia_sign_bakery","acacia_sign_bar","acacia_sign_blacksmith","acacia_sign_butcher","acacia_sign_cleric","acacia_sign_coffee","acacia_sign_enchant","acacia_sign_farmer","acacia_sign_fisherman","acacia_sign_fletcher","acacia_sign_inn","acacia_sign_library","acacia_sign_map","acacia_sign_open","acacia_sign_potion","acacia_sign_shepherd","acacia_sign_shop","acacia_sign_stonemason","acacia_sign_tannery","acacia_sign_tavern","acacia_sign_toolsmith","acacia_sign_weaponsmith","acacia_sign_welcome","acacia_sign_xp_farm","birch_sign_armorer","birch_sign_bakery","birch_sign_bar","birch_sign_blacksmith","birch_sign_butcher","birch_sign_cleric","birch_sign_coffee","birch_sign_enchant","birch_sign_farmer","birch_sign_fisherman","birch_sign_fletcher","birch_sign_inn","birch_sign_library","birch_sign_map","birch_sign_open","birch_sign_potion","birch_sign_shepherd","birch_sign_shop","birch_sign_stonemason","birch_sign_tannery","birch_sign_tavern","birch_sign_toolsmith","birch_sign_weaponsmith","birch_sign_welcome","birch_sign_xp_farm","dark_oak_sign_armorer","dark_oak_sign_bakery","dark_oak_sign_bar","dark_oak_sign_blacksmith","dark_oak_sign_butcher","dark_oak_sign_cleric","dark_oak_sign_coffee","dark_oak_sign_enchant","dark_oak_sign_farmer","dark_oak_sign_fisherman","dark_oak_sign_fletcher","dark_oak_sign_inn","dark_oak_sign_library","dark_oak_sign_map","dark_oak_sign_open","dark_oak_sign_potion","dark_oak_sign_shepherd","dark_oak_sign_shop","dark_oak_sign_stonemason","dark_oak_sign_tannery","dark_oak_sign_tavern","dark_oak_sign_toolsmith","dark_oak_sign_weaponsmith","dark_oak_sign_welcome","dark_oak_sign_xp_farm","jungle_sign_armorer","jungle_sign_bakery","jungle_sign_bar","jungle_sign_blacksmith","jungle_sign_butcher","jungle_sign_cleric","jungle_sign_coffee","jungle_sign_enchant","jungle_sign_farmer","jungle_sign_fisherman","jungle_sign_fletcher","jungle_sign_inn","jungle_sign_library","jungle_sign_map","jungle_sign_open","jungle_sign_potion","jungle_sign_shepherd","jungle_sign_shop","jungle_sign_stonemason","jungle_sign_tannery","jungle_sign_tavern","jungle_sign_toolsmith","jungle_sign_weaponsmith","jungle_sign_welcome","jungle_sign_xp_farm","oak_sign_armorer","oak_sign_bar","oak_sign_blacksmith","oak_sign_butcher","oak_sign_cleric","oak_sign_coffee","oak_sign_enchant","oak_sign_farmer","oak_sign_fisherman","oak_sign_fletcher","oak_sign_inn","oak_sign_library","oak_sign_map","oak_sign_open","oak_sign_potion","oak_sign_shepherd","oak_sign_shop","oak_sign_stonemason","oak_sign_tannery","oak_sign_tavern","oak_sign_toolsmith","oak_sign_weaponsmith","oak_sign_welcome","oak_sign_xp_farm","spruce_sign_armorer","spruce_sign_bakery","spruce_sign_bar","spruce_sign_blacksmith","spruce_sign_butcher","spruce_sign_cleric","spruce_sign_coffee","spruce_sign_enchant","spruce_sign_farmer","spruce_sign_fisherman","spruce_sign_fletcher","spruce_sign_inn","spruce_sign_library","spruce_sign_map","spruce_sign_open","spruce_sign_potion","spruce_sign_shepherd","spruce_sign_shop","spruce_sign_stonemason","spruce_sign_tannery","spruce_sign_tavern","spruce_sign_toolsmith","spruce_sign_weaponsmith","spruce_sign_welcome","spruce_sign_xp_farm"];
const tools=[
  ["minecraft:compass","§r§6陈列目录 §7· 对方块使用"],
  ["minecraft:feather","§r§e下一页 §7· 对方块使用"],
  ["minecraft:paper","§r§f上一页 §7· 对方块使用"]
];
const stateKey="mzc:showroom2";
let location, page, busy=false, failures=0;
function dim(){return world.getDimension("overworld");}
function point(x,y,z){return {x:location.x+x,y:location.y+y,z:location.z+z};}
function pos(x,y,z){
  const p=point(x,y,z);
  return [p.x,p.y,p.z].join(" ");
}
function issue(msg){
  failures++;
  if(failures<=8)console.warn("MZ_GALLERY "+String(msg));
}
function cmd(str,optional=false){
  try{return dim().runCommand(str).successCount>0;}
  catch(e){if(!optional)issue(str+" "+String(e));return false;}
}
function fill(x0,y0,z0,x1,y1,z1,name){
  const id="minecraft:"+name;
  const x=pos(x0,y0,z0),y=pos(x1,y1,z1);
  if(x===y){cmd("setblock "+x+" "+id,true);return;}
  cmd("fill "+x+" "+y+" "+id,true);
}
function one(x,y,z,name){fill(x,y,z,x,y,z,name);}
function display(key,x,y,z){
  const meta=CAT[key];
  if(!meta){issue("Unknown model "+key);return;}
  if(meta.shutters){
    // A real opening through the middle of the 3-block display. Store only holes cut by the gallery.
    const behind=dim().getBlock(point(x,y,z-1));
    if(behind?.typeId==="minecraft:smooth_sandstone"){
      one(x,y,z-1,"air");
      const holes=JSON.parse(world.getDynamicProperty("mzc:openings")||"[]");
      holes.push([x,y,z-1]);world.setDynamicProperty("mzc:openings",JSON.stringify(holes));
    }
    for (const leaf of [1,2]){
      const at=pos(x+(leaf===1?-1:1),y,z);
      if(!cmd("setblock "+at+" "+ID+key+' ["minecraft:cardinal_direction"="north","mzc:panel"='+leaf+']'))issue("Shutter "+key+" "+leaf);
    }
    return;
  }
  const state=meta.facing?' ["minecraft:cardinal_direction"="'+meta.face+'"]':"";
  const ok=cmd("setblock "+pos(x,y,z)+" "+ID+key+state);
  if(!ok && dim().getBlock(point(x,y,z))?.typeId!==ID+key)issue("Missing "+key);
}
function room(){
  // The café and the display aisles share a glazed oak roof.
  fill(-13,-2,-26,13,-2,9,"stone_bricks");
  fill(-13,-1,-26,13,-1,9,"oak_planks");
  for(const x of [-13,13]){
    fill(x,0,-26,x,5,9,"glass");
    fill(x,0,-26,x,0,9,"spruce_planks");
    for(const z of [-26,-20,-14,-8,-2,4,9])fill(x,0,z,x,5,z,"stripped_spruce_log");
  }
  for(const z of [-26,9]){
    fill(-12,0,z,12,5,z,"glass");
    fill(-12,0,z,12,0,z,"spruce_planks");
    for(const x of [-9,-5,0,5,9])fill(x,0,z,x,5,z,"stripped_spruce_log");
  }
  fill(-13,6,-26,13,6,9,"glass");
  for(const x of [-13,-10,-5,0,5,10,13])fill(x,6,-26,x,6,9,"dark_oak_planks");
  for(const z of [-26,-20,-13,-6,-3,2,8,9]){
    fill(-13,5,z,13,5,z,"spruce_planks");
    for(const x of [-11,-6,-2,2,6,11])one(x,5,z,"ochre_froglight");
  }
  // Recessed windows and a green runner.
  fill(-9,0,-4,9,4,-4,"smooth_sandstone");
  for(const x of [-9,-6,-2,2,6,9]){
    fill(x,0,-4,x,4,-4,"stripped_spruce_log");
    one(x,4,-4,"ochre_froglight");
  }
  for(const x of [-4,4]){
    fill(x-1,1,-4,x+1,3,-4,"glass");
    fill(x,1,-4,x,3,-4,"spruce_planks");
    fill(x-1,0,-3,x+1,0,-3,"stripped_oak_log");
  }
  for(const x of [-8,8]){
    fill(x,0,-4,x,3,-4,"bookshelf");
    fill(x<0?x+1:x-1,0,-4,x<0?x+1:x-1,3,-4,"bookshelf");
  }
  fill(-9,4,-3,9,4,-3,"spruce_planks");
  fill(-5,-1,0,5,-1,6,"dark_oak_planks");
  fill(-4,-1,1,4,-1,5,"green_wool");
  fill(-3,-1,2,3,-1,4,"lime_terracotta");
  for(const x of [-4,4])for(const z of [1,5])one(x,-1,z,"yellow_terracotta");
  // Oak countertop and window seating.
  fill(-1,0,-3,1,0,-3,"spruce_planks");
  fill(-8,0,2,-7,0,2,"spruce_planks");
  fill(7,0,2,8,0,2,"spruce_planks");
  for(const z of ROWS){
    fill(-10,0,z,10,4,z,"smooth_sandstone");
    fill(-10,0,z+1,10,0,z+2,"stripped_oak_log");
    fill(-10,4,z+1,10,4,z+2,"spruce_planks");
    for(const x of [-10,-6,-2,2,6,10]){
      fill(x,0,z+1,x,4,z+1,"stripped_spruce_log");
      one(x,4,z+2,"ochre_froglight");
    }
    for(const x of COLS){
      fill(x-1,0,z+2,x+1,0,z+2,"spruce_planks");
      fill(x-1,-1,z+3,x+1,-1,z+3,"stripped_birch_log");
    }
  }
  for(const x of [-11,11])fill(x,-1,-25,x,-1,8,"green_terracotta");
  // This supply chest is outside the resettable cells. Stock it only on world creation.
  const chest=pos(8,0,-6);
  cmd("setblock "+chest+' minecraft:chest ["minecraft:cardinal_direction"="west"]');
  for(let color=0;color<16;color++){
    cmd("replaceitem block "+chest+" slot.container "+color+" minecraft:bed 1 "+color);
  }
  cmd("replaceitem block "+chest+" slot.container 16 minecraft:straw_bed 1");
  cmd("replaceitem block "+chest+" slot.container 17 minecraft:shears 1");
  cmd("replaceitem block "+chest+" slot.container 24 mzc:rotator 1");
  cmd("replaceitem block "+chest+" slot.container 25 mzc:wall_rotator 1");
  cmd("replaceitem block "+chest+" slot.container 26 minecraft:stick 1");
  TOOLS_TOY.forEach((id,i)=>cmd("replaceitem block "+chest+" slot.container "+(18+i)+" "+id+" 1"));
}
function cafe(){
  // Back wall, window box, shelf and hanging arrangements.
  display("clock_0b",0,3,-3);
  display("painting_decor_34a",-1,2,-3);
  display("painting_decor_30a",1,2,-3);
  display("painting_decor_32a",0,2,-3);
  display("milk_bucket_5",-1,1,-3);
  display("bread_6",0,1,-3);
  display("cookie_0",1,1,-3);
  display("oak_sapling_1_top",-5,3,-3);
  display("orange_tulip_0",-4,1,-3);
  display("clock_1b",-3,1,-3);
  display("bread_4",3,1,-3);
  display("red_tulip_0",4,1,-3);
  display("oak_sapling_2_top",5,3,-3);
  display("torch_3a_wall",-2,2,-3);
  display("torch_3a_wall",2,2,-3);
  display("barrel_0",-3,0,-2);
  display("barrel_0b",-4,0,-2);
  display("wheat_1",-5,0,-2);
  display("birch_sapling_7",3,0,-2);
  display("birch_sapling_1",5,0,-2);
  // Afternoon tea.
  fill(-2,0,1,2,0,1,"spruce_planks");
  display("cornflower_0",-2,1,1);
  display("bread_2",-1,1,1);
  display("cake_2",0,1,1);
  display("milk_bucket_3",1,1,1);
  display("torch_5a",2,1,1);
  display("oak_log_2",-2,0,3);
  display("oak_log_2",2,0,3);
  display("birch_sapling_0",-5,0,2);
  display("birch_sapling_3",5,0,2);
  display("rabbit_hide_1",-7,1,2);
  display("white_wool_0",-8,1,2);
  display("skeleton_skull_0",7,1,2);
  display("glass_bottle_2",8,1,2);
  display("bed_2",-7,0,0);
  display("bed_1",7,0,0);
}
function cell(meta,i){
  const z=ROWS[Math.floor(i/5)], x=COLS[i%5];
  if(meta.shutters)return [x,2,z+1];
  if(meta.count>1 && meta.direction==="north")return [x,1,z+3];
  if(meta.mount==="ceiling")return [x-(meta.direction==="east"?1:0),3,z+2];
  if(meta.mount==="wall"){
    const y=meta.direction==="down"&&meta.count>1 ? 3 : meta.count>1&&meta.direction==="up" ? 1 : 2;
    return [x-(meta.direction==="east"?1:0),y,z+(meta.depth?2:1)];
  }
  return [x,1,z+2];
}
// Entities must go first. Otherwise breaking the host sign, leaves or item
// frame can generate a detached item, or leave a skin on the new exhibit.
function exhibitCell(v){
  const x=Math.floor(v.x)-location.x,y=Math.floor(v.y+.005)-location.y,z=Math.floor(v.z)-location.z;
  return y>=1&&y<=3&&COLS.some(c=>Math.abs(c-x)<=1)&&ROWS.some(r=>z>r&&z<=r+3);
}
function overlays(){
  const collection=[];
  for(const type of ["mzc:frame_holder","mzc:frame_trim","mzc:leaf_trim","mzc:glass_shell","mzc:wood_seat","mzc:bed_trim","mzc:wall_art","mzc:full_model","mzc:vase_flower","mzc:chalk","mzc:topiary","mzc:pup","mzc:peek","mzc:canvas","mzc:drawer_slide"]){
    for(const e of dim().getEntities({type,location:point(0,2,-16),maxDistance:18})){
      if(e.isValid&&exhibitCell(e.location))collection.push(e);
    }
  }
  return collection;
}
function clearShelves(){
  // The two outside players of each ensemble use the lip in front of a post.
  for(const spot of JSON.parse(world.getDynamicProperty("mzc:toy_lip")||"[]")){
    const b=dim().getBlock(point(...spot));
    if(b?.typeId.startsWith(ID)&&TOYS.includes(b.typeId.slice(ID.length)))b.setType("minecraft:air");
  }
  world.setDynamicProperty("mzc:toy_lip",undefined);
  for(const e of overlays()){
    const p=e.location,sign=e.typeId==="mzc:frame_trim";
    if(e.typeId==="mzc:wood_seat")e.getComponent("minecraft:rideable")?.ejectRiders();
    e.remove();
    if(sign){
      const b=dim().getBlock({x:Math.floor(p.x),y:Math.round(p.y),z:Math.floor(p.z)});
      if(b?.typeId==="minecraft:wall_sign"||b?.typeId.endsWith("_wall_sign"))b.setType("minecraft:air");
    }
  }
  for(const [x,y,z] of JSON.parse(world.getDynamicProperty("mzc:openings")||"[]")){
    if(dim().getBlock(point(x,y,z))?.isAir)one(x,y,z,"smooth_sandstone");
  }
  world.setDynamicProperty("mzc:openings","[]");
  for(const z of ROWS)for(const x of COLS){
    fill(x-1,1,z+1,x+1,3,z+3,"air");
    fill(x-1,0,z+3,x+1,0,z+3,"air");
  }
}
// Use actual neighbours so the same components handle the exhibit and normal building.
function neighbours(k,x,y,z){
  const extras=[];
  if(CAT[k].group==="glass"||CAT[k].group==="clay"){
    const w=k==="glass_cyan"||CAT[k].group==="clay"?1:0;
    for(let dx=-w;dx<=w;dx++)for(let dy=0;dy<=2;dy++){
      if(dx||dy)extras.push([k,x+dx,y+dy,z]);
    }
  }else if(CAT[k].group==="rail"){
    for(const dx of [-1,1])extras.push([k.replace(/_gate$/,""),x+dx,y,z]);
  }
  return extras;
}
function writeShelves(keys,id){
  clearShelves();
  if(id==="toys"){
    const lip=[];
    for(const [i,k] of keys.entries()){
      const [x,y,z]=toyCell(i);
      if(i%8>=5)one(x,0,z,"spruce_planks");
      if(i%8===0||i%8===4){
        if(!dim().getBlock(point(x,y,z))?.isAir)continue;
        lip.push([x,y,z]);
      }
      display(k,x,y,z);
    }
    world.setDynamicProperty("mzc:toy_lip",JSON.stringify(lip));
    return;
  }
  for(let i=0;i<keys.length;i++){
    const m=CAT[keys[i]];
    const a=cell(m,id==="vases"?VASE_CELLS[i]:i);
    if(m.direction==="north"&&m.count>1)one(a[0],0,a[2],"spruce_planks");
    display(keys[i],...a);
    if(id==="links"||id==="life"||id==="clay")for(const b of neighbours(keys[i],...a))display(...b);
  }
}
function featured(){
  return {title:"馆藏精选",keys:["bed_1","birch_sapling_2","chest_10","oak_sapling_0_top","lantern_0","milk_bucket_3","cookie_0","painting_decor_30a","torch_3a","bread_6","spruce_sign_bakery","snow_block_1","barrel_0","rabbit_hide_1","water_bottle_2"]};
}
function queryPage(text){
  const query=String(text??"").trim().slice(0,80);
  return {id:"query",query:/^(动画|会动的画|canvas)$/i.test(query)?"动画":query,index:0};
}
function listFor(ref){
  const demo=showcase(ref.id);
  if(demo)return demo;
  if(ref.id==="vases")return {title:"插花",keys:VASES};
  if(ref.id==="wall")return {title:"壁挂试转",keys:WALL};
  if(ref.id==="toys")return {title:"玩偶合奏",keys:TOYS};
  if(ref.id==="life")return {title:"互动体验",keys:LIFE};
  if(ref.id==="beds")return {title:"床架体验",keys:BEDS};
  if(ref.id==="links")return {title:"花窗与栅栏",keys:CONNECT};
  if(ref.id==="depth")return {title:"玻璃与内容物",keys:DEPTH};
  if(ref.id==="front")return {title:"横画与灯串",keys:FRONTS};
  if(ref.id==="render")return {title:"渲染与碰撞复查",keys:RENDER};
  if(ref.id==="shutters")return {title:"双扇百叶窗",keys:SHUTTERS};
  if(ref.id==="review")return {title:"防闪烁复查",keys:REVIEW};
  if(ref.id==="featured")return featured();
  if(ref.id==="query"){
    const q=(ref.query??"").toLowerCase().trim().replace(/^mzc:/,"");
    if(q==="动画")return CANVAS;
    if(q==="小街"||q==="画里的小街")return {title:"画里的小街",keys:STREET,shelf:"home_demo"};
    if(q==="游园"||q==="游园会"||q==="口袋游园会")return {title:"口袋游园会 · 全部 "+POCKET.length+" 件",keys:POCKET,shelf:"pocket_demo"};
    if(q==="创作"||q==="小小创作室")return {title:"小小创作室 · 全部 "+STUDIO_ALL.length+" 件",keys:STUDIO_ALL,shelf:"studio_demo"};
    if(q==="雪夜"||q==="雪夜集市")return {title:"雪夜集市 · 全部 "+FAIR_ALL.length+" 件",keys:FAIR_ALL,shelf:"fair_demo"};
    return {title:"搜索 · "+q,keys:ALL.filter(k=>(k+" "+CAT[k].zh+" "+CAT[k].en).toLowerCase().includes(q))};
  }
  return G.find(g=>g.id===ref.id)||featured();
}
function view(player,cafeView,shelf="",index=0){
  if(!player)return;
  const seat=player.getComponent("minecraft:riding")?.entityRidingOn;
  if(seat?.typeId==="mzc:wood_seat")seat.getComponent("minecraft:rideable")?.ejectRider(player);
  // Aim at the centre of the first counter.
  if(!cafeView&&(shelf==="vases"||showcase(shelf)||shelf==="canvas")){
    const painting=shelf==="canvas"||((shelf==="studio_demo"||shelf==="home_demo")&&index===0);
    const pitch=painting?-12.5:7.5;
    player.teleport(point(.5,0,-5.95),{dimension:dim(),rotation:{x:pitch,y:180}});
    return;
  }
  const here=cafeView?point(.5,0,6.4):point(.5,0,shelf==="wall"?-5.95:-5.05);
  const focus=cafeView?point(.5,1.55,-1.6):point(.5,shelf==="wall"?2:1.85,-9.5);
  player.teleport(here,{dimension:dim(),facingLocation:focus});
}
function selectFreeHand(player){
  const bag=player.getComponent("minecraft:inventory").container;
  if(!bag.getItem(8))player.selectedSlotIndex=8;
}
function showcaseHint(player,group){
  selectFreeHand(player);
  if(group.id==="pocket_demo"&&page?.index){
    pageHint(player,group,page.index,PAGE);
    player.sendMessage(page.index===1?"§b再试试骨头上的小狗、果桶和玻璃瓶。":"§b最后三只玻璃瓶 · 再翻一页进入小小创作室。");
    return;
  }
  for(const hint of group.hints)player.sendMessage(hint);
}
function pageHint(player,group,index,size){
  const count=Math.ceil(group.keys.length/size);
  const n=Math.min(size,group.keys.length-index*size);
  if(n<=0)return;
  const info="§6"+group.title+" §f· 第 "+(index+1)+" / "+count+" 页 §7· 本页 "+n+" 件，";
  if(group.shelf)selectFreeHand(player);
  if(group===CANVAS){
    player.sendMessage(info+"空手点画播放，潜行点画收起。羽毛下一页，纸上一页，三页循环。");
    return;
  }
  player.sendMessage(info+(group.shelf?"空手点展品，羽毛下一页，纸上一页。":"沿左右通道向里查看。"));
  if(group.shelf==="studio_demo")player.sendMessage(studioSave);
}
function vaseHint(player){
  player.sendMessage("§6插花 §f· 手持虞美人点正前方的陶罐，换一朵花再点可换花，空手点可取回。用装饰旋转杖调整朝向。");
  player.sendMessage("§6第一排 §f· 陶罐两边是棕、白双耳罐。最左边的小盆栽可以分别插两种花。第二排是木盆和水盆，第三排是陶瓶。");
}
function wallHint(player){
  player.sendMessage("§b壁挂旋转杖 §f每次顺时针转 22.5°，潜行反转。普通杖调水平朝向。");
  if(page?.id==="wall"&&page.index===0)
    player.sendMessage("§6壁挂试转 §f· 第一排画作左边是烛台和红饰松枝，右边是虞美人和红色郁金香。第三排左侧有三款调料架，可转动对照。重选「壁挂试转」可重置展台。");
}
function showPage(player,ref,move=true){
  if(!location||busy)return;
  const group=listFor(ref);
  const shelf=group.shelf??ref.id;
  if(player&&(player.dimension.id!=="minecraft:overworld"||Math.abs(player.location.x-location.x)>32||Math.abs(player.location.z-location.z)>32)){
    view(player,false,shelf);
    system.runTimeout(()=>showPage(player,ref,false),20);
    return;
  }
  if(!group.keys.length){player?.sendMessage("§e没有找到匹配的装饰。请尝试更短的关键词。");return;}
  // Drawer contents belong to players. Never clear the shelf underneath a live inventory.
  const drawers=dim().getEntities({type:"mzc:drawer_store",location:point(0,2,-16),maxDistance:18});
  const full=drawers.find(e=>e.isValid&&exhibitCell(e.location));
  if(full){
    const {x,y,z}=full.location;
    player?.sendMessage("§e展台抽屉还有物品，请先空手取回再换页。位置 "+[x,y,z].map(Math.floor).join(" "));
    return;
  }
  const size=pageSize(ref.id),count=Math.ceil(group.keys.length/size);
  const index=((ref.index||0)%count+count)%count;
  page={...ref,index};
  world.setDynamicProperty("mzc:catalog",JSON.stringify(page));
  const keys=group.keys.slice(index*size,index*size+size);
  const n=failures;
  writeShelves(keys,ref.id);
  if(move)view(player,false,shelf,index);
  if(player&&group.hints)showcaseHint(player,group);
  if(player&&ref.id==="vases"){
    loadTools(player);
    vaseHint(player);
  }
  if(player&&ref.id==="wall"&&index===0){
    loadTools(player);
    wallHint(player);
  }
  if(player&&ref.id==="toys"){
    giveToyTools(player);
    player.sendMessage("§6玩偶合奏 §f· 第一排中央有八只玩偶。手持音符盒点其中一只，它们会依次跳起奏乐。第二排两端和第三排中央还有三组。");
    player.sendMessage("§6轻拍与投喂 §f· 平时点击会弹跳发声，潜行空手点可安静轻拍。看准星提示，拿喜欢的物品点一下会连跳冒爱心，不消耗物品。");
  }
  if(player&&ref.id==="beds"){
    giveBeds(player);
    player.sendMessage("§6床架体验 §f· 前两排各有三款床架。拿床点床架，或拿床架点无人使用的床，即可安装。潜行持剪刀点可拆下床。");
    player.sendMessage("§6试睡 §f· 用指南针选「切换昼夜」，夜间空手点装好的床。换展会清空床铺，若要保留重生点请把床放在展台外。");
  }
  if(player&&ref.id==="life"){
    loadTools(player);
    player.sendMessage("§6第一排 §f· 从背包拿苹果和普通告示牌试装左边两个框。空手点钟暂停或继续，手持树叶点最右两件。装叶前后都可以用两把旋转杖，手持剪刀取叶。");
    player.sendMessage("§6第二排 §f· 品尝兔肉煲和蛋糕，观察蜂蜜罐，试试手摇磨豆机和打字机。");
    player.sendMessage("§6第三排 §f· 点骷髅头烛灯、坐下、拉窗帘、转地球仪、喝咖啡。§e展台会随换页清空，保留物品请先取回。");
  }
  if(player&&ref.id==="light"&&index===0)player.sendMessage("§6骷髅头烛灯 §f· 第一排中央，手持木棍点击可熄灭或点燃头顶的蜡烛。");
  if(player&&ref.id==="clay")player.sendMessage("§6连纹陶瓦 §f· 每款拼成九格。潜行用指南针取样，试试在展台外拼出拐角和内凹。");
  if(player&&ref.id==="links"){
    player.sendMessage("§6花窗与栅栏 §f· 第一排中央是九格青色花窗，右边是可开关的橡木栅栏门。其余花窗上下拼接。潜行用指南针取样后可在展台外试拼。");
  }
  if(player&&ref.id==="depth"&&index===0){
    player.teleport(point(-5.5,0,-5.4),{dimension:dim(),facingLocation:point(-5.5,1.48,-9)});
    player.sendMessage("§6玻璃与内容物 §f· 第一排左起为滴滤咖啡壶、蜂蜜罐、蜂蜜罐组、玻璃瓶蜂蜜、咖啡豆罐。可用旋转杖检查各个角度。");
  }
  if(player&&ref.id==="front"){
    player.teleport(point(-6.5,0,-5.6),{dimension:dim(),facingLocation:point(-7.5,2.4,-10)});
    player.sendMessage("§6横画与灯串 §f· 第一排左起是抽象组合、三幅花卉。横跨多格的展品按放置方向固定。潜行用指南针取样，正对墙点最左一格，向右留出空间。");
  }
  if(player&&ref.id==="render"){
    player.teleport(point(-3.5,0,-4.85),{dimension:dim(),facingLocation:point(-3.5,1.9,-9.5)});
    player.sendMessage("§6第一排左起 §f· 长窗帘、鳕鱼桶、冰桶饮品。左右移动看帘杆，俯视水面，再绕到侧面看瓶身。第三排左侧两款桌腿可对照选框位置。");
  }
  if(player&&ref.id==="shutters"){
    player.teleport(point(-3.5,0,-5.4),{dimension:dim(),facingLocation:point(-3.5,2.5,-10)});
    player.sendMessage("§6双扇百叶窗 §f· 第一排从左到右是白桦木、橡木、云杉木。空窗洞请点窗台上表面，装好玻璃后可点玻璃正面。双扇窗横跨多格，朝向在放置时确定。");
  }
  if(player&&ref.id==="review"&&index===0)player.sendMessage("§6复查提示 §f· 贴近后缓慢横移，再退远看文字、瓶身标签和灯底。双烛的烛火会按原贴图轮流明灭。");
  if(player&&!group.hints)pageHint(player,group,index,size);
  if(player&&failures!==n)player.sendMessage("§e部分展品未放置成功，请检查资源包和行为包。");
}
function turn(player,amount){
  const old=page||{id:"life",index:0};
  const from=listFor(old);
  const last=Math.ceil(from.keys.length/pageSize(old.id))-1;
  let ref={...old,index:old.index+amount};
  if(old.id==="featured"||((ref.index<0||ref.index>last)&&old.id!=="query")){
    const order=[...SHOWCASES,{id:"vases",keys:VASES},{id:"wall",keys:WALL},{id:"life",keys:LIFE},{id:"toys",keys:TOYS},{id:"beds",keys:BEDS},{id:"links",keys:CONNECT},...G];
    const i=order.findIndex(g=>g.id===old.id);
    const g=order[(i<0?(amount>0?0:order.length-1):i+amount+order.length)%order.length];
    ref={id:g.id,index:amount>0?0:Math.ceil(g.keys.length/pageSize(g.id))-1};
  }
  const p=player.location;
  const inAisles=player.dimension.id==="minecraft:overworld"&&p.z<location.z-4&&p.z>location.z-26&&Math.abs(p.x-location.x)<12;
  // Only change aim at the entrance. Keep visitors beside a shelf in place.
  const atEntrance=Math.abs(p.x-location.x-.5)<.08&&Math.abs(p.y-location.y)<.08&&Math.abs(p.z-location.z+5.95)<.08;
  const paintings=[old.id,ref.id,from.shelf].some(id=>id==="studio_demo"||id==="home_demo");
  showPage(player,ref,!inAisles||(atEntrance&&paintings));
}
const ICONS=["snow_block_0", "rabbit_hide_1", "creeper_head_0", "bone_2", "white_wool_0", "oak_sign_bakery"];
// Keep slot nine free for taking flowers out without rearranging visitors' items.
function supplySlots(c){
  const have=new Set(),empty=[];
  for(let i=0;i<c.size;i++){
    const it=c.getItem(i);
    if(it)have.add(it.typeId);else if(i!==8)empty.push(i);
  }
  return {have,empty};
}
function takeIcons(player) {
  const c=player.getComponent("minecraft:inventory")?.container;
  if(!c)return;
  const {have,empty}=supplySlots(c);
  let added=0,missing=0;
  for(const key of ICONS){
    const id=ID+key;
    if(have.has(id))continue;
    if(!empty.length){missing++;continue;}
    c.setItem(empty.shift(),new ItemStack(id));
    added++;
  }
  player.sendMessage("§6物品栏取样 §f· 已放入 "+added+" 件，已有样品不会重复领取。"+(missing?"请留出 "+missing+" 个空位后再取。":""));
}
function giveToyTools(player){
  const inv=player.getComponent("minecraft:inventory")?.container;
  if(!inv)return;
  const {have,empty}=supplySlots(inv);
  let added=0;
  for(const id of TOOLS_TOY){
    if(!empty.length)break;
    if(!have.has(id)){inv.setItem(empty.shift(),new ItemStack(id));added++;}
  }
  player.sendMessage("§6合奏用品 §f· "+(added?"已补入 "+added+" 件试用物品。":"")+"第一排右前方的箱子也有音符盒和玩偶喜欢的物品。");
}
function giveBeds(player){
  const p="mzc:gallery_bed_samples";
  let mask=Number(player.getDynamicProperty(p)||0);
  const inv=player.getComponent("minecraft:inventory")?.container;
  const chest=dim().getBlock(point(8,0,-6))?.getComponent("minecraft:inventory")?.container;
  let added=0;
  if(inv&&chest?.size>=16){
    const empty=[];
    for(let j=9;j<inv.size;j++)if(!inv.getItem(j))empty.push(j);
    for(let j=0;j<8;j++)if(!inv.getItem(j))empty.push(j);
    // Use known vanilla colour slots and preserve the last bare-hand slot.
    for(const [i,aux] of [14,11,0].entries()){
      if(mask&(1<<i))continue;
      if(!empty.length)break;
      const sample=chest.getItem(aux);
      if(sample?.typeId!=="minecraft:bed")continue;
      inv.setItem(empty.shift(),sample);
      mask|=1<<i;
      player.setDynamicProperty(p,mask);
      added++;
    }
  }
  player.sendMessage("§6试装用品 §f· "+(added?"已向背包放入 "+added+" 张床。":"")+"第一排右前方的箱子里备有 16 色床、一次性草床和拆床用的剪刀。");
}
function toggleLight(player){
  const t=world.getTimeOfDay(),night=t>=12542&&t<=23459;
  world.setTimeOfDay(night?5700:14500);
  player.sendMessage(night?"§6已切到白天。":"§6已切到夜晚。§f空手点击床铺即可试睡。");
}
async function directory(player){
  if(!location||busy)return;
  const current=page||{id:"life",index:0};
  const opts=new ActionFormData().title("暖木陈列馆 · "+ALL.length+" 件")
    .body("分类每页最多三排，每排五件。空手点展品体验互动，潜行用指南针取样。合并款会发放基础物品。换展会清空展台、插花、床铺和框中物品。请先取回物品，在展台外自由搭建。");
  const menu=[SHOWCASES[0],CANVAS,...SHOWCASES.slice(1)];
  for(const g of menu){
    if(g===CANVAS)opts.button(g.title,"textures/items/painting");
    else opts.button(g.title+"  ·  "+g.subtitle,"textures/items/"+g.icon);
  }
  opts.button("插花  ·  "+VASES.length+" 款陶罐、花盆与编篮","textures/items/flower_pot")
    .button("壁挂试转  ·  "+WALL.length+" 款","textures/items/mzc_wall_rotator")
    .button("玩偶合奏  ·  "+TOYS.length+" 款玩偶与音符盒")
    .button("互动体验  ·  彩球、树叶与茶点","textures/items/cake")
    .button("床架体验  ·  6 款床架与 16 色床")
    .button("切换昼夜  ·  试睡或赏灯")
    .button("花窗与栅栏  ·  连接示范")
    .button("按名称或 ID 搜索","textures/items/name_tag")
    .button("下一页","textures/items/feather")
    .button("上一页","textures/items/paper")
    .button("返回茶室","textures/items/cake")
    .button("馆藏精选")
    .button("防闪烁复查  ·  "+REVIEW.length+" 件")
    .button("双扇百叶窗  ·  3 款")
    .button("渲染与碰撞复查  ·  "+RENDER.length+" 件")
    .button("横画与灯串  ·  "+FRONTS.length+" 件")
    .button("物品栏取样  ·  领取 6 件")
    .button("玻璃与内容物  ·  32 件");
  for(const g of G)opts.button((current.id===g.id?"◆ ":"")+g.title+"  ·  "+g.keys.length);
  const a=await opts.show(player);
  if(a.canceled)return;
  const quick=[...menu.map(g=>g.id??g.shelf),"vases","wall","toys","life","beds","lightSwitch","links"];
  const target=quick[a.selection];
  if(target==="canvas"){showPage(player,queryPage(target));return;}
  if(target==="lightSwitch"){toggleLight(player);return;}
  if(target){showPage(player,{id:target,index:0});return;}
  const choice=a.selection-quick.length;
  if(choice===0){
    const search=await new ModalFormData().title("搜索展品").textField("中文、英文或方块 ID","如 动画、游园、创作、雪夜、bed_1").submitButton("查看展品").show(player);
    if(!search.canceled)showPage(player,queryPage(search.formValues?.[0]));
  }else if(choice===1||choice===2)turn(player,choice===1?1:-1);
  else if(choice===3)view(player,true);
  else if(choice===4)showPage(player,{id:"featured",index:0});
  else if(choice===5)showPage(player,{id:"review",index:0});
  else if(choice===6)showPage(player,{id:"shutters",index:0});
  else if(choice===7)showPage(player,{id:"render",index:0});
  else if(choice===8)showPage(player,{id:"front",index:0});
  else if(choice===9)takeIcons(player);
  else if(choice===10)showPage(player,{id:"depth",index:0});
  else showPage(player,{id:G[choice-11].id,index:0});
}
function loadTools(player){
  const c=player.getComponent("minecraft:inventory").container;
  const {have,empty}=supplySlots(c);
  for(const [id,label] of [...tools,
    ["mzc:rotator","§r§6装饰旋转杖 §7· 水平"],
    ["mzc:wall_rotator","§r§b壁挂旋转杖 §7· 22.5° · 潜行反转"],
    ...SAMPLE_FLOWERS.map(id=>[id]),
    ["minecraft:apple"],["minecraft:oak_sign"],["minecraft:oak_leaves"],["minecraft:clock"],["minecraft:shears"]]){
    if(have.has(id)||!empty.length)continue;
    const item=new ItemStack(id);
    if(label)item.nameTag=label;
    c.setItem(empty.shift(),item);
  }
}
function welcome(player){
  if(!player.hasTag("mzc_gallery_user"))player.addTag("mzc_gallery_user");
  loadTools(player);
  player.sendMessage("§6暖木陈列馆 · "+VERSION+" §f指南针打开目录或返回茶室，潜行用指南针取样。羽毛下一页，纸上一页。");
  const demo=showcase(page?.id);
  if(demo)showcaseHint(player,demo);
  else if(page?.id==="query")pageHint(player,listFor(page),page.index??0,PAGE);
  else if(page?.id==="vases")vaseHint(player);
  else wallHint(player);
  player.sendMessage("§e换页会清空展台、插花和框中物品。§f想保留作品，请在展台外搭建。");
}
function sampleID(id){
  if(!id.startsWith(ID))return id;
  const k=id.slice(ID.length);
  return ID+(TAKE[k]||k);
}
function horizontal(m){
  return m.shutters||(m.count>1&&m.direction!=="up"&&m.direction!=="down");
}
function init(player,attempt=0){
  try{
    const saved=world.getDynamicProperty(stateKey);
    if(saved){
      location=JSON.parse(saved);
      page=JSON.parse(world.getDynamicProperty("mzc:catalog")||'{"id":"life","index":0}');
      welcome(player);return;
    }
    if(world.seed!==undefined && String(world.seed)!=="23072016")return;
    if(!location)location={x:Math.floor(player.location.x),y:Math.max(-58,Math.floor(player.location.y)+2),z:Math.floor(player.location.z)};
    if(!dim().getBlock(point(-13,0,-26))||!dim().getBlock(point(13,0,9)))throw Error("正在载入区块");
    busy=true;
    cmd("time set noon",true);
    cmd("weather clear",true);
    cmd("gamerule doDaylightCycle true",true);
    for(const rule of ["doWeatherCycle","doMobSpawning","doFireTick"])cmd("gamerule "+rule+" false",true);
    cmd("gamerule spawnradius 0",true);
    room();
    if(dim().getBlock(point(0,-1,6))?.typeId!=="minecraft:dark_oak_planks")throw Error("无法搭建地板");
    cafe();
    page={id:SHOWCASES[0].id,index:0};
    writeShelves(SHOWCASES[0].keys.slice(0,PAGE),page.id);
    world.setDynamicProperty("mzc:catalog",JSON.stringify(page));
    cmd("setworldspawn "+pos(0,0,6),true);
    world.setDynamicProperty(stateKey,JSON.stringify(location));
    view(player,false,page.id);
    welcome(player);
    if(failures)player.sendMessage("§e部分展品未能载入，请检查陈列馆的行为包与资源包。");
  }catch(e){
    if(attempt<6)system.runTimeout(()=>init(player,attempt+1),20);
    else {issue(e);player.sendMessage("§c陈列馆初始化失败，请检查世界内容日志。");}
  }finally{busy=false;}
}
const feedbackTag="mzc_gallery_feedback";
world.afterEvents.playerSpawn.subscribe(({player,initialSpawn})=>{
  if(!initialSpawn)return;
  // A player may have left between sending a message and the next guide update.
  if(player.hasTag(feedbackTag))player.removeTag(feedbackTag);
  system.runTimeout(()=>init(player),24);
});
// A twelve-hour gallery day keeps the clocks moving and the skylight bright.
// A visitor can still deliberately use /time set night to inspect lamp effects.
function maintainLight(){
  if(!location||page?.id==="beds")return;
  const t=world.getTimeOfDay();
  if(t>=12000&&t<12040)world.setTimeOfDay(t-12000);
}
system.runInterval(maintainLight,20);
const recentInteractions=new Map();
function focusKey(b){
  if(b?.typeId.startsWith(ID))return [b.dimension.id,b.x,b.y,b.z,b.typeId].join("/");
}
world.afterEvents.playerLeave.subscribe(({playerId})=>recentInteractions.delete(playerId));
function pauseHints(event){
  const key=event.block.typeId.slice(ID.length);
  if(event.block.typeId.startsWith(ID)&&(event.itemStack?.typeId==="mzc:wall_rotator"||HINTS[key])){
    const duration=key==="book_10"||key==="book_and_quill_4"?115:
      key==="heavy_weighted_pressure_plate_0"?100:key==="cauldron_2"?85:
      key.startsWith("cauldron_4")||key==="water_bucket_3"||key.startsWith("book_and_quill_")?75:42;
    const state=recentInteractions.get(event.player.id)??{until:0};
    state.until=Math.max(state.until,system.currentTick+duration);
    state.clicked=focusKey(event.block);
    recentInteractions.set(event.player.id,state);
  }
}
// Block events reserve the bar during an animation. The actual message can
// arrive much later (or without a click), and renews protection for this viewer.
function showingFeedback(player,block){
  const state=recentInteractions.get(player.id);
  const signal=player.hasTag(feedbackTag);
  if(!state&&!signal)return false;
  const focus=focusKey(block);
  if(signal){
    player.removeTag(feedbackTag);
    const source=state?.clicked??focus;
    recentInteractions.set(player.id,{
      until:Math.max(state?.until??0,system.currentTick+80),
      hidden:source===focus?focus:undefined
    });
    return true;
  }
  // Once the text fades, leave the same piece quiet until the visitor looks away.
  if(state.hidden!==focus)state.hidden=undefined;
  if(state.hidden||system.currentTick<state.until)return true;
  recentInteractions.delete(player.id);
  return false;
}
// Native empty-hand component actions can arrive without a cancellable item use.
world.afterEvents.playerInteractWithBlock.subscribe(pauseHints);
world.beforeEvents.playerInteractWithBlock.subscribe(event=>{
  const tool=tools.findIndex(t=>t[0]===event.itemStack?.typeId);
  if(!location)return;
  if(tool<0){
    pauseHints(event);
    return;
  }
  event.cancel=true;
  if(event.isFirstEvent===false)return;
  const p=event.player;
  const block=sampleID(event.block.typeId);
  const take=p.isSneaking&&block.startsWith(ID)&&CAT[block.slice(ID.length)];
  system.run(()=>{
    if(tool===0&&take){
      try{
        const extra=p.getComponent("minecraft:inventory").container.addItem(new ItemStack(block));
        p.sendMessage(extra?"§e物品栏已满。":"§a已取得 §f"+(CAT[block.slice(ID.length)]?.zh||block));
      }catch(e){issue(e);}
    }else if(tool===0)directory(p).catch(e=>p.sendMessage("§e请关闭其他界面后重试。"));
    else turn(p,tool===1?1:-1);
  });
});
system.runInterval(()=>{
  if(!location||busy)return;
  for(const player of world.getPlayers()){
    try{
      const hit=player.getBlockFromViewDirection({maxDistance:8,includePassableBlocks:true});
      if(showingFeedback(player,hit?.block))continue;
      const held=player.getComponent("minecraft:inventory")?.container?.getItem(player.selectedSlotIndex)?.typeId;
      const wand=held==="mzc:rotator"||held==="mzc:wall_rotator";
      const id=hit?.block.typeId;
      if(id?.startsWith(ID)){
        const m=CAT[id.slice(ID.length)];
        if(wand){
          if(m&&horizontal(m))
            player.onScreenDisplay.setActionBar("§f"+m.zh+"   §e横向占多格，请按所需方向重新放置");
          continue;
        }
        const hint=HINTS[id.slice(ID.length)];
        if(m)player.onScreenDisplay.setActionBar("§f"+m.zh+"   §7"+id+(hint?"   §e"+hint:""));
      }
    }catch(_){}
  }
},6);
system.afterEvents.scriptEventReceive.subscribe(({id,message,sourceEntity})=>{
  if(id!=="mzc:gallery")return;

  if(!location||sourceEntity?.typeId!=="minecraft:player")return;
  if(message==="home"){view(sourceEntity,true);welcome(sourceEntity);}
  else if(message==="next"||message==="prev")turn(sourceEntity,message==="next"?1:-1);
  else if(message==="tools")loadTools(sourceEntity);
  else if(message==="street")showPage(sourceEntity,{id:"home_demo",index:0});
  else if(message==="shutters")showPage(sourceEntity,{id:"shutters",index:0});
  else if(message==="icons")takeIcons(sourceEntity);
  else if(showcase(message+"_demo"))showPage(sourceEntity,{id:message+"_demo",index:0});
  else if(showcase(message)||message==="vases"||message==="wall"||message==="life"||message==="links"||message==="beds"||message==="toys")showPage(sourceEntity,{id:message,index:0});
  else if(message==="light")toggleLight(sourceEntity);
  else if(message==="depth")showPage(sourceEntity,{id:"depth",index:0});
  else if(message==="front")showPage(sourceEntity,{id:"front",index:0});
  else if(message==="render")showPage(sourceEntity,{id:"render",index:0});
  else if(message==="review")showPage(sourceEntity,{id:"review",index:0});
  else if(message)showPage(sourceEntity,queryPage(message));
});
