import {world,system,ItemStack,BlockPermutation,BlockTypes,ItemTypes} from "@minecraft/server";
import {prepareWall,wallPose} from "./wall.js";

// The real stack lives in one non-siphonable slot. The hand is render-only:
// no item name, lore, book content or player input ever goes into a command.
const holder="mzc:frame_holder",trim="mzc:frame_trim",wall="minecraft:cardinal_direction",stage="mzc:turn";
const displays=new Set(["mzc:item_frame_0","mzc:item_frame_1","mzc:item_frame_1a"]);
const surrounds=new Set(["mzc:oak_sign_0","mzc:oak_sign_1"]);
const directions=["north","east","south","west"],faces=[3,4,2,5];
const anchor="mzc:display_anchor",bound=new Map(),cooldowns=new Set();
const key=(dim,p)=>[dim.id,p.x,p.y,p.z].join("/");
const inventory=e=>e.getComponent("minecraft:inventory")?.container;
const distance=(a,b)=>(a.x-b.x)**2+(a.y-b.y)**2+(a.z-b.z)**2;
const itemName=id=>id?.startsWith("minecraft:")&&id.endsWith("_sign")&&!id.endsWith("_hanging_sign");
const signName=id=>id==="minecraft:oak_sign"?"minecraft:wall_sign":id.replace("dark_oak","darkoak").replace(/_sign$/,"_wall_sign");
const native=id=>id==="minecraft:wall_sign"||id.endsWith("_wall_sign");
function tell(p,msg){try{p.onScreenDisplay.setActionBar(msg);}catch{}}
function sound(b,pitch=1){try{b.dimension.playSound("random.click",b.center(),{pitch,volume:.45});}catch{}}
function pose(b){
    const p=b.permutation,n=directions.indexOf(p.getState(wall)),step=p.getState(stage)||0;
    const {turn,roll}=step===4?wallPose(b):{turn:step,roll:0};
    return {yaw:n*90+(turn===3?-1:turn)*22.5,roll};
}
function mountPoint(b,depth,yaw){
    const p=b.center(),a=yaw*Math.PI/180;
    p.x+=Math.sin(a)*depth;p.z-=Math.cos(a)*depth;return p;
}
function orient(e,b,data){
    const plaque=e.typeId===trim;
    if(!plaque)migrateView(e,data);
    const {yaw:angle,roll}=plaque?{yaw:180+90*data.face,roll:0}:pose(b);
    // The frame rotates around the item centre. Keep the item's own 45° steps.
    if(!plaque&&e.getProperty("mzc:wall_roll")!==roll)e.setProperty("mzc:wall_roll",roll);
    const p=plaque?{x:data.x+.5,y:data.y,z:data.z+.5}:mountPoint(b,data.depth,angle);
    if(distance(e.location,p)>.00001)e.teleport(p);
    if(Math.abs(((e.getRotation().y-angle+720+180)%360)-180)>.05)e.setRotation({x:0,y:angle});
}
function bind(e,data){
    const k=key(e.dimension,data);
    bound.set(k,{e,data,since:system.currentTick});
}
function register(e,data){
    e.setDynamicProperty(anchor,JSON.stringify(data));bind(e,data);
}
function find(b){
    const k=key(b.dimension,b.location);
    const rec=bound.get(k);
    if(rec?.e.isValid)return rec;
    bound.delete(k);
    // On world load the entity may already exist before its load callback runs.
    for(const e of b.dimension.getEntities({families:["mzc_display"],location:b.center(),maxDistance:.85})){
        const state=e.getDynamicProperty(anchor);
        if(!state)continue;
        const data=JSON.parse(state);
        if(key(e.dimension,data)===k){bind(e,data);return bound.get(k);}
    }
}
world.afterEvents.entityLoad.subscribe(({entity:e})=>{
    if(e.typeId!==trim&&e.typeId!==holder)return;
    try{
        const value=e.getDynamicProperty(anchor);
        if(value)bind(e,JSON.parse(value));
    }catch{}
});
function unbind(e,data){
    bound.delete(key(e.dimension,data));
    e.setDynamicProperty(anchor,undefined);
    if(e.isValid)e.remove();
}
function returnStack(item,p,dim,at){
    if(!item)return;
    const bag=p?.isValid&&inventory(p);
    if(bag){
        let remaining;
        try{remaining=bag.addItem(item);}catch{remaining=item;}
        if(!remaining)return;
        item=remaining;
    }
    dim.spawnItem(item,at);
}
// Restore the exact stored object, including durability, custom data and lore.
// The render hand has no loot and is never a source for withdrawal.
function release(rec,p,drop=true){
    const {e,data}=rec;if(!e?.isValid)return;
    const dim=e.dimension;
    const at={x:data.x+.5,y:data.y+.5,z:data.z+.5};
    const vault=e.typeId===holder?inventory(e):undefined;
    if(e.typeId===holder&&!vault)return;
    const item=vault?vault.getItem(0):new ItemStack(data.base);
    if(vault)vault.setItem(0);
    try{
        if(drop&&item)returnStack(item,p,dim,at);
    }catch(error){
        if(vault&&item)vault.setItem(0,item);
        throw error;
    }
    unbind(e,data);
}
function consume(p,source,creative,slot=p.selectedSlotIndex){
    if(creative)return;
    const bag=inventory(p),current=bag?.getItem(slot);
    if(!current||current.typeId!==source.typeId||current.amount!==source.amount)throw Error("stale slot");
    if(current.amount>1){current.amount--;bag.setItem(slot,current);}else bag.setItem(slot);
}
// Frame art is independent of a player's third-person grip. Index 0 keeps
// the hand renderer for complex block models and items from other add-ons.
// Names are resolved to resource paths by the client, including any active
// resource packs. These indices are strictly cosmetic. They never store stacks.
const art = {"acacia_boat":27,"acacia_chest_boat":28,"acacia_door":29,"acacia_hanging_sign":1,"acacia_sapling":30,"acacia_sign":2,"activator_rail":31,"allay_spawn_egg":32,"allium":33,"amethyst_cluster":34,"amethyst_shard":35,"angler_pottery_sherd":36,"apple":37,"archer_pottery_sherd":38,"armadillo_scute":39,"armadillo_spawn_egg":40,"armor_stand":41,"arms_up_pottery_sherd":42,"arrow":43,"axolotl_bucket":44,"axolotl_spawn_egg":45,"azure_bluet":46,"baked_potato":47,"bamboo":48,"bamboo_chest_raft":49,"bamboo_door":50,"bamboo_hanging_sign":3,"bamboo_raft":51,"bamboo_sign":4,"barrier":52,"bat_spawn_egg":53,"bed":54,"bee_spawn_egg":55,"beef":56,"beetroot":57,"beetroot_seeds":58,"beetroot_soup":59,"bell":60,"birch_boat":61,"birch_chest_boat":62,"birch_door":63,"birch_hanging_sign":5,"birch_sapling":64,"birch_sign":6,"black_bundle":65,"black_candle":66,"black_cushion":67,"black_dye":68,"black_harness":69,"blade_pottery_sherd":70,"blaze_powder":71,"blaze_rod":72,"blaze_spawn_egg":73,"blue_bundle":74,"blue_candle":75,"blue_cushion":76,"blue_dye":77,"blue_egg":78,"blue_harness":79,"blue_orchid":80,"bogged_spawn_egg":81,"bolt_armor_trim_smithing_template":82,"bone":83,"bone_meal":84,"book":85,"bordure_indented_banner_pattern":86,"bow":87,"bowl":88,"brain_coral":89,"brain_coral_fan":90,"bread":91,"breeze_rod":92,"breeze_spawn_egg":93,"brewer_pottery_sherd":94,"brewing_stand":95,"brick":96,"brown_bundle":97,"brown_candle":98,"brown_cushion":99,"brown_dye":100,"brown_egg":101,"brown_harness":102,"brown_mushroom":103,"brush":104,"bubble_coral":105,"bubble_coral_fan":106,"bucket":107,"bundle":108,"burn_pottery_sherd":109,"bush":110,"cactus_flower":111,"cake":112,"camel_husk_spawn_egg":113,"camel_spawn_egg":114,"campfire":115,"candle":116,"carrot":117,"carrot_on_a_stick":118,"cat_spawn_egg":119,"cauldron":120,"cave_spider_spawn_egg":121,"chainmail_boots":122,"chainmail_chestplate":123,"chainmail_helmet":124,"chainmail_leggings":125,"charcoal":126,"cherry_boat":127,"cherry_chest_boat":128,"cherry_door":129,"cherry_hanging_sign":7,"cherry_sapling":130,"cherry_sign":8,"chest_minecart":131,"chicken":132,"chicken_spawn_egg":133,"chorus_fruit":134,"clay_ball":135,"clock":136,"closed_eyeblossom":137,"coal":138,"coast_armor_trim_smithing_template":139,"cocoa_beans":140,"cod":141,"cod_bucket":142,"cod_spawn_egg":143,"command_block_minecart":144,"comparator":145,"compass":146,"cooked_beef":147,"cooked_chicken":148,"cooked_cod":149,"cooked_mutton":150,"cooked_porkchop":151,"cooked_rabbit":152,"cooked_salmon":153,"cookie":154,"copper_axe":155,"copper_boots":156,"copper_chain":157,"copper_chestplate":158,"copper_door":159,"copper_golem_spawn_egg":160,"copper_helmet":161,"copper_hoe":162,"copper_horse_armor":163,"copper_ingot":164,"copper_lantern":165,"copper_leggings":166,"copper_nautilus_armor":167,"copper_nugget":168,"copper_pickaxe":169,"copper_shovel":170,"copper_spear":171,"copper_sword":172,"copper_torch":173,"cornflower":174,"cow_spawn_egg":175,"creaking_spawn_egg":176,"creeper_banner_pattern":177,"creeper_spawn_egg":178,"crimson_door":179,"crimson_hanging_sign":9,"crimson_roots":180,"crimson_sign":10,"crossbow":181,"cyan_bundle":182,"cyan_candle":183,"cyan_cushion":184,"cyan_dye":185,"cyan_harness":186,"dandelion":187,"danger_pottery_sherd":188,"dark_oak_boat":189,"dark_oak_chest_boat":190,"dark_oak_door":191,"dark_oak_hanging_sign":11,"dark_oak_sapling":192,"dark_oak_sign":12,"dead_brain_coral":193,"dead_brain_coral_fan":194,"dead_bubble_coral":195,"dead_bubble_coral_fan":196,"dead_fire_coral":197,"dead_fire_coral_fan":198,"dead_horn_coral":199,"dead_horn_coral_fan":200,"dead_tube_coral":201,"dead_tube_coral_fan":202,"deadbush":203,"detector_rail":204,"diamond":205,"diamond_axe":206,"diamond_boots":207,"diamond_chestplate":208,"diamond_helmet":209,"diamond_hoe":210,"diamond_horse_armor":211,"diamond_leggings":212,"diamond_nautilus_armor":213,"diamond_pickaxe":214,"diamond_shovel":215,"diamond_spear":216,"diamond_sword":217,"disc_fragment_5":218,"dolphin_spawn_egg":219,"donkey_spawn_egg":220,"dragon_breath":221,"dried_kelp":222,"drowned_spawn_egg":223,"dune_armor_trim_smithing_template":224,"echo_shard":225,"egg":226,"elder_guardian_spawn_egg":227,"elytra":228,"emerald":229,"empty_map":230,"enchanted_book":231,"enchanted_golden_apple":232,"end_crystal":233,"ender_dragon_spawn_egg":234,"ender_eye":235,"ender_pearl":236,"enderman_spawn_egg":237,"endermite_spawn_egg":238,"evoker_spawn_egg":239,"experience_bottle":240,"explorer_pottery_sherd":241,"exposed_copper_chain":242,"exposed_copper_door":243,"exposed_copper_lantern":244,"eye_armor_trim_smithing_template":245,"feather":246,"fermented_spider_eye":247,"fern":248,"field_masoned_banner_pattern":249,"filled_map":250,"fire_charge":251,"fire_coral":252,"fire_coral_fan":253,"firefly_bush":254,"firework_rocket":255,"firework_star":256,"fishing_rod":257,"flint":258,"flint_and_steel":259,"flow_armor_trim_smithing_template":260,"flow_banner_pattern":261,"flow_pottery_sherd":262,"flower_banner_pattern":263,"flower_pot":264,"fox_spawn_egg":265,"frame":266,"friend_pottery_sherd":267,"frog_spawn":268,"frog_spawn_egg":269,"frostbite_spawn_egg":270,"ghast_spawn_egg":271,"ghast_tear":272,"glass_bottle":273,"glistering_melon_slice":274,"globe_banner_pattern":275,"glow_berries":276,"glow_frame":277,"glow_ink_sac":278,"glow_lichen":279,"glow_squid_spawn_egg":280,"glowstone_dust":281,"goat_horn":282,"goat_spawn_egg":283,"gold_ingot":284,"gold_nugget":285,"golden_apple":232,"golden_axe":286,"golden_boots":287,"golden_carrot":288,"golden_chestplate":289,"golden_dandelion":290,"golden_helmet":291,"golden_hoe":292,"golden_horse_armor":293,"golden_leggings":294,"golden_nautilus_armor":295,"golden_pickaxe":296,"golden_rail":297,"golden_shovel":298,"golden_spear":299,"golden_sword":300,"gray_bundle":301,"gray_candle":302,"gray_cushion":303,"gray_dye":304,"gray_harness":305,"green_bundle":306,"green_candle":307,"green_cushion":308,"green_dye":309,"green_harness":310,"guardian_spawn_egg":311,"gunpowder":312,"guster_banner_pattern":313,"guster_pottery_sherd":314,"hanging_roots":315,"happy_ghast_spawn_egg":316,"heart_of_the_sea":317,"heart_pottery_sherd":318,"heartbreak_pottery_sherd":319,"hoglin_spawn_egg":320,"honey_bottle":321,"honeycomb":322,"hopper":323,"hopper_minecart":324,"horn_coral":325,"horn_coral_fan":326,"horse_spawn_egg":327,"host_armor_trim_smithing_template":328,"howl_pottery_sherd":329,"husk_spawn_egg":330,"ice_ball":331,"ice_crystal":332,"icicle":333,"ink_sac":334,"iron_axe":335,"iron_boots":336,"iron_chain":337,"iron_chestplate":338,"iron_door":339,"iron_golem_spawn_egg":340,"iron_helmet":341,"iron_hoe":342,"iron_horse_armor":343,"iron_ingot":344,"iron_leggings":345,"iron_nautilus_armor":346,"iron_nugget":347,"iron_pickaxe":348,"iron_shovel":349,"iron_spear":350,"iron_sword":351,"jungle_boat":352,"jungle_chest_boat":353,"jungle_door":354,"jungle_hanging_sign":13,"jungle_sapling":355,"jungle_sign":14,"kelp":356,"ladder":357,"lantern":358,"lapis_lazuli":359,"large_amethyst_bud":360,"large_fern":361,"lava_bucket":362,"lead":363,"leaf_litter":364,"leather":365,"leather_boots":366,"leather_chestplate":367,"leather_helmet":368,"leather_horse_armor":369,"leather_leggings":370,"lever":371,"light_block_0":372,"light_block_1":373,"light_block_10":374,"light_block_11":375,"light_block_12":376,"light_block_13":377,"light_block_14":378,"light_block_15":379,"light_block_2":380,"light_block_3":381,"light_block_4":382,"light_block_5":383,"light_block_6":384,"light_block_7":385,"light_block_8":386,"light_block_9":387,"light_blue_bundle":388,"light_blue_candle":389,"light_blue_cushion":390,"light_blue_dye":391,"light_blue_harness":392,"light_gray_bundle":393,"light_gray_candle":394,"light_gray_cushion":395,"light_gray_dye":396,"light_gray_harness":397,"lilac":398,"lily_of_the_valley":399,"lime_bundle":400,"lime_candle":401,"lime_cushion":402,"lime_dye":403,"lime_harness":404,"lingering_potion":405,"llama_spawn_egg":406,"lodestone_compass":407,"mace":408,"magenta_bundle":409,"magenta_candle":410,"magenta_cushion":411,"magenta_dye":412,"magenta_harness":413,"magma_cream":414,"magma_cube_spawn_egg":415,"mangrove_boat":416,"mangrove_chest_boat":417,"mangrove_door":418,"mangrove_hanging_sign":15,"mangrove_propagule":419,"mangrove_sign":16,"medium_amethyst_bud":420,"melon_seeds":421,"melon_slice":422,"milk_bucket":423,"minecart":424,"miner_pottery_sherd":425,"mojang_banner_pattern":426,"mooshroom_spawn_egg":427,"mourner_pottery_sherd":428,"mule_spawn_egg":429,"mushroom_stew":430,"music_disc_11":431,"music_disc_13":432,"music_disc_5":433,"music_disc_blocks":434,"music_disc_bounce":435,"music_disc_cat":436,"music_disc_chirp":437,"music_disc_creator":438,"music_disc_creator_music_box":439,"music_disc_far":440,"music_disc_flurry":441,"music_disc_lava_chicken":442,"music_disc_mall":443,"music_disc_mellohi":444,"music_disc_otherside":445,"music_disc_pigstep":446,"music_disc_precipice":447,"music_disc_relic":448,"music_disc_stal":449,"music_disc_strad":450,"music_disc_tears":451,"music_disc_wait":452,"music_disc_ward":453,"mutton":454,"name_tag":455,"nautilus_shell":456,"nautilus_spawn_egg":457,"nether_sprouts":458,"nether_star":459,"nether_wart":460,"netherbrick":461,"netherite_axe":462,"netherite_boots":463,"netherite_chestplate":464,"netherite_helmet":465,"netherite_hoe":466,"netherite_horse_armor":467,"netherite_ingot":468,"netherite_leggings":469,"netherite_nautilus_armor":470,"netherite_pickaxe":471,"netherite_scrap":472,"netherite_shovel":473,"netherite_spear":474,"netherite_sword":475,"netherite_upgrade_smithing_template":476,"oak_boat":477,"oak_chest_boat":478,"oak_hanging_sign":17,"oak_sapling":479,"oak_sign":18,"ocelot_spawn_egg":480,"ominous_bottle":481,"ominous_trial_key":482,"open_eyeblossom":483,"orange_bundle":484,"orange_candle":485,"orange_cushion":486,"orange_dye":487,"orange_harness":488,"orange_tulip":489,"oxeye_daisy":490,"oxidized_copper_chain":491,"oxidized_copper_door":492,"oxidized_copper_lantern":493,"painting":494,"pale_hanging_moss":495,"pale_oak_boat":496,"pale_oak_chest_boat":497,"pale_oak_door":498,"pale_oak_hanging_sign":19,"pale_oak_sapling":499,"pale_oak_sign":20,"panda_spawn_egg":500,"paper":501,"parched_spawn_egg":502,"parrot_spawn_egg":503,"peony":504,"phantom_membrane":505,"phantom_spawn_egg":506,"pig_spawn_egg":507,"piglin_banner_pattern":508,"piglin_brute_spawn_egg":509,"piglin_spawn_egg":510,"pillager_spawn_egg":511,"pink_bundle":512,"pink_candle":513,"pink_cushion":514,"pink_dye":515,"pink_harness":516,"pink_petals":517,"pink_tulip":518,"pitcher_plant":519,"pitcher_pod":520,"plenty_pottery_sherd":521,"poisonous_potato":522,"polar_bear_spawn_egg":523,"poplar_boat":524,"poplar_chest_boat":525,"poplar_door":526,"poplar_hanging_sign":21,"poplar_sapling":527,"poplar_sign":22,"popped_chorus_fruit":528,"poppy":529,"porkchop":530,"potato":531,"potion":532,"powder_snow_bucket":533,"prismarine_crystals":534,"prismarine_shard":535,"prize_pottery_sherd":536,"pufferfish":537,"pufferfish_bucket":538,"pufferfish_spawn_egg":539,"pumpkin_pie":540,"pumpkin_seeds":541,"purple_bundle":542,"purple_candle":543,"purple_cushion":544,"purple_dye":545,"purple_harness":546,"quartz":547,"rabbit":548,"rabbit_foot":549,"rabbit_hide":550,"rabbit_spawn_egg":551,"rabbit_stew":552,"rail":553,"raiser_armor_trim_smithing_template":554,"ravager_spawn_egg":555,"raw_copper":556,"raw_gold":557,"raw_iron":558,"recovery_compass":559,"red_bundle":560,"red_candle":561,"red_cushion":562,"red_dye":563,"red_harness":564,"red_mushroom":565,"red_shrub":566,"red_tulip":567,"redstone":568,"redstone_torch":569,"repeater":570,"resin_brick":571,"resin_clump":572,"rib_armor_trim_smithing_template":573,"rose_bush":574,"rotten_flesh":575,"saddle":576,"salmon":577,"salmon_bucket":578,"salmon_spawn_egg":579,"scrape_pottery_sherd":580,"sea_pickle":581,"seagrass":582,"sentry_armor_trim_smithing_template":583,"shaper_armor_trim_smithing_template":584,"sheaf_pottery_sherd":585,"shears":586,"sheep_spawn_egg":587,"shelter_pottery_sherd":588,"short_dry_grass":589,"short_grass":590,"shulker_shell":591,"shulker_spawn_egg":592,"silence_armor_trim_smithing_template":593,"silverfish_spawn_egg":594,"skeleton_horse_spawn_egg":595,"skeleton_spawn_egg":596,"skull_banner_pattern":597,"skull_pottery_sherd":598,"slime_ball":599,"slime_spawn_egg":600,"small_amethyst_bud":601,"sniffer_egg":602,"sniffer_spawn_egg":603,"snort_pottery_sherd":604,"snout_armor_trim_smithing_template":605,"snow_golem_spawn_egg":606,"snowball":607,"soul_campfire":608,"soul_lantern":609,"soul_torch":610,"spider_eye":611,"spider_spawn_egg":612,"spire_armor_trim_smithing_template":613,"splash_potion":614,"spore_blossom":615,"spruce_boat":616,"spruce_chest_boat":617,"spruce_door":618,"spruce_hanging_sign":23,"spruce_sapling":619,"spruce_sign":24,"spyglass":620,"squid_spawn_egg":621,"stick":622,"stone_axe":623,"stone_hoe":624,"stone_pickaxe":625,"stone_shovel":626,"stone_spear":627,"stone_sword":628,"straw_bed":629,"stray_spawn_egg":630,"strider_spawn_egg":631,"string":632,"sugar":633,"sugar_cane":634,"sulfur_cube_bucket":635,"sulfur_cube_spawn_egg":636,"sunflower":637,"suspicious_stew":638,"sweet_berries":639,"tadpole_bucket":640,"tadpole_spawn_egg":641,"tall_dry_grass":642,"tall_grass":643,"tide_armor_trim_smithing_template":644,"tnt_minecart":645,"torch":646,"torchflower":647,"torchflower_seeds":648,"totem_of_undying":649,"trader_llama_spawn_egg":650,"trial_key":651,"trident":652,"tropical_fish":653,"tropical_fish_bucket":654,"tropical_fish_spawn_egg":655,"tube_coral":656,"tube_coral_fan":657,"turtle_egg":658,"turtle_helmet":659,"turtle_scute":660,"turtle_spawn_egg":661,"vex_armor_trim_smithing_template":662,"vex_spawn_egg":663,"villager_spawn_egg":664,"vindicator_spawn_egg":665,"vine":666,"wandering_trader_spawn_egg":667,"ward_armor_trim_smithing_template":668,"warden_spawn_egg":669,"warped_door":670,"warped_fungus_on_a_stick":671,"warped_hanging_sign":25,"warped_roots":672,"warped_sign":26,"water_bucket":673,"waterlily":674,"waxed_copper_chain":157,"waxed_copper_door":159,"waxed_copper_lantern":165,"waxed_exposed_copper_chain":242,"waxed_exposed_copper_door":243,"waxed_exposed_copper_lantern":244,"waxed_oxidized_copper_chain":491,"waxed_oxidized_copper_door":492,"waxed_oxidized_copper_lantern":493,"waxed_weathered_copper_chain":675,"waxed_weathered_copper_door":676,"waxed_weathered_copper_lantern":677,"wayfinder_armor_trim_smithing_template":678,"weathered_copper_chain":675,"weathered_copper_door":676,"weathered_copper_lantern":677,"web":679,"wheat":680,"wheat_seeds":681,"white_bundle":682,"white_candle":683,"white_cushion":684,"white_dye":685,"white_harness":686,"white_tulip":687,"wild_armor_trim_smithing_template":688,"wildflowers":689,"wind_charge":690,"witch_spawn_egg":691,"wither_rose":692,"wither_skeleton_spawn_egg":693,"wither_spawn_egg":694,"wolf_armor":695,"wolf_spawn_egg":696,"wooden_axe":697,"wooden_door":698,"wooden_hoe":699,"wooden_pickaxe":700,"wooden_shovel":701,"wooden_spear":702,"wooden_sword":703,"writable_book":704,"yellow_bundle":705,"yellow_candle":706,"yellow_cushion":707,"yellow_dye":708,"yellow_harness":709,"zoglin_spawn_egg":710,"zombie_horse_spawn_egg":711,"zombie_nautilus_spawn_egg":712,"zombie_pigman_spawn_egg":713,"zombie_spawn_egg":714,"zombie_villager_spawn_egg":715,"written_book":716,"@arrow.nightVision":717,"@potion.nightVision":718,"@splash_potion.nightVision":719,"@lingering_potion.nightVision":720,"@arrow.invisibility":721,"@potion.invisibility":722,"@splash_potion.invisibility":723,"@lingering_potion.invisibility":724,"@arrow.jump":725,"@potion.jump":726,"@splash_potion.jump":727,"@lingering_potion.jump":728,"@arrow.fireResistance":729,"@potion.fireResistance":730,"@splash_potion.fireResistance":731,"@lingering_potion.fireResistance":732,"@arrow.moveSpeed":733,"@potion.moveSpeed":734,"@splash_potion.moveSpeed":735,"@lingering_potion.moveSpeed":736,"@arrow.moveSlowdown":737,"@potion.moveSlowdown":738,"@splash_potion.moveSlowdown":739,"@lingering_potion.moveSlowdown":740,"@arrow.waterBreathing":741,"@potion.waterBreathing":742,"@splash_potion.waterBreathing":743,"@lingering_potion.waterBreathing":744,"@arrow.heal":745,"@potion.heal":746,"@splash_potion.heal":747,"@lingering_potion.heal":748,"@arrow.harm":749,"@potion.harm":750,"@splash_potion.harm":751,"@lingering_potion.harm":752,"@arrow.poison":753,"@potion.poison":754,"@splash_potion.poison":755,"@lingering_potion.poison":756,"@arrow.regeneration":757,"@potion.regeneration":758,"@splash_potion.regeneration":759,"@lingering_potion.regeneration":760,"@arrow.damageBoost":761,"@potion.damageBoost":762,"@splash_potion.damageBoost":763,"@lingering_potion.damageBoost":764,"@arrow.weakness":765,"@potion.weakness":766,"@splash_potion.weakness":767,"@lingering_potion.weakness":768,"@arrow.wither":769,"@potion.wither":770,"@splash_potion.wither":771,"@lingering_potion.wither":772,"@arrow.turtleMaster":773,"@potion.turtleMaster":774,"@splash_potion.turtleMaster":775,"@lingering_potion.turtleMaster":776,"@arrow.slowFalling":777,"@potion.slowFalling":778,"@splash_potion.slowFalling":779,"@lingering_potion.slowFalling":780,"@arrow.windCharged":781,"@potion.windCharged":782,"@splash_potion.windCharged":783,"@lingering_potion.windCharged":784,"@arrow.weaving":785,"@potion.weaving":786,"@splash_potion.weaving":787,"@lingering_potion.weaving":788,"@arrow.oozing":789,"@potion.oozing":790,"@splash_potion.oozing":791,"@lingering_potion.oozing":792,"@arrow.infested":793,"@potion.infested":794,"@splash_potion.infested":795,"@lingering_potion.infested":796,"@arrow.freezing":797,"@potion.freezing":798,"@splash_potion.freezing":799,"@lingering_potion.freezing":800,"@bed.white":801,"@bed.orange":802,"@bed.magenta":803,"@bed.lightBlue":804,"@bed.yellow":805,"@bed.lime":806,"@bed.pink":807,"@bed.gray":808,"@bed.silver":809,"@bed.cyan":810,"@bed.purple":811,"@bed.blue":812,"@bed.brown":813,"@bed.green":814,"@bed.red":54,"@bed.black":815,"@elytra.broken":816,"mzc:rotator":817};
const solids = {"acacia_planks":818,"amethyst_block":819,"andesite":820,"bamboo_mosaic":821,"bamboo_planks":822,"bedrock":823,"birch_planks":824,"black_concrete":825,"black_concrete_powder":826,"black_terracotta":827,"black_wool":828,"blackstone":829,"blue_concrete":830,"blue_concrete_powder":831,"blue_ice":832,"blue_terracotta":833,"blue_wool":834,"brain_coral_block":835,"brittle_ice":836,"brown_concrete":837,"brown_concrete_powder":838,"brown_terracotta":839,"brown_wool":840,"bubble_coral_block":841,"calcite":842,"cherry_planks":843,"chiseled_nether_bricks":844,"chiseled_resin_bricks":845,"chiseled_stone_bricks":846,"chiseled_tuff_bricks":847,"cinnabar":848,"cinnabar_bricks":849,"clay":850,"coal_block":851,"coal_ore":852,"coarse_dirt":853,"cobbled_deepslate":854,"cobblestone":855,"copper_block":856,"copper_ore":857,"cracked_deepslate_bricks":858,"cracked_deepslate_tiles":859,"cracked_nether_bricks":860,"cracked_polished_blackstone_bricks":861,"cracked_stone_bricks":862,"crimson_planks":863,"crying_obsidian":864,"cut_copper":865,"cyan_concrete":866,"cyan_concrete_powder":867,"cyan_terracotta":868,"cyan_wool":869,"dark_oak_planks":870,"dark_prismarine":871,"dead_brain_coral_block":872,"dead_bubble_coral_block":873,"dead_fire_coral_block":874,"dead_horn_coral_block":875,"dead_tube_coral_block":876,"deepslate_bricks":877,"deepslate_coal_ore":878,"deepslate_copper_ore":879,"deepslate_diamond_ore":880,"deepslate_emerald_ore":881,"deepslate_gold_ore":882,"deepslate_iron_ore":883,"deepslate_lapis_ore":884,"deepslate_redstone_ore":885,"deepslate_tiles":886,"diamond_block":887,"diamond_ore":888,"diorite":889,"dirt":890,"emerald_block":891,"emerald_ore":892,"end_bricks":893,"end_stone":894,"fire_coral_block":895,"glowstone":896,"gold_block":897,"gold_ore":898,"granite":899,"gravel":900,"gray_concrete":901,"gray_concrete_powder":902,"gray_terracotta":903,"gray_wool":904,"green_concrete":905,"green_concrete_powder":906,"green_terracotta":907,"green_wool":908,"hardened_clay":909,"honeycomb_block":910,"horn_coral_block":911,"infested_chiseled_stone_bricks":846,"infested_cracked_stone_bricks":862,"infested_mossy_stone_bricks":912,"infested_stone_bricks":913,"iron_block":914,"iron_ore":915,"jungle_planks":916,"lapis_block":917,"lapis_ore":918,"light_blue_concrete":919,"light_blue_concrete_powder":920,"light_blue_terracotta":921,"light_blue_wool":922,"light_gray_concrete":923,"light_gray_concrete_powder":924,"light_gray_terracotta":925,"light_gray_wool":926,"lime_concrete":927,"lime_concrete_powder":928,"lime_terracotta":929,"lime_wool":930,"magenta_concrete":931,"magenta_concrete_powder":932,"magenta_terracotta":933,"magenta_wool":934,"mangrove_planks":935,"moss_block":936,"mossy_stone_bricks":912,"mud":937,"mud_bricks":938,"nether_gold_ore":939,"nether_wart_block":940,"netherite_block":941,"netherrack":942,"oak_planks":943,"obsidian":944,"orange_concrete":945,"orange_concrete_powder":946,"orange_terracotta":947,"orange_wool":948,"packed_ice_bricks":949,"packed_mud":950,"pale_moss_block":951,"pale_oak_planks":952,"pink_concrete":953,"pink_concrete_powder":954,"pink_terracotta":955,"pink_wool":956,"polished_andesite":957,"polished_blackstone":958,"polished_blackstone_bricks":959,"polished_calcite":960,"polished_calcite_bricks":961,"polished_cinnabar":962,"polished_deepslate":963,"polished_diorite":964,"polished_granite":965,"polished_sulfur":966,"polished_tuff":967,"poplar_planks":968,"prismarine_bricks":969,"purple_concrete":970,"purple_concrete_powder":971,"purple_terracotta":972,"purple_wool":973,"quartz_bricks":974,"quartz_ore":975,"raw_copper_block":976,"raw_gold_block":977,"raw_iron_block":978,"red_concrete":979,"red_concrete_powder":980,"red_sand":981,"red_terracotta":982,"red_wool":983,"redstone_block":984,"redstone_ore":985,"resin_block":986,"resin_bricks":987,"sand":988,"shroomlight":989,"smooth_basalt":990,"smooth_quartz":991,"snow":992,"snow_bricks":993,"soul_soil":994,"sponge":995,"spruce_planks":996,"stone":997,"stone_bricks":913,"sulfur":998,"sulfur_bricks":999,"tube_coral_block":1000,"tuff":1001,"tuff_bricks":1002,"warped_planks":1003,"warped_wart_block":1004,"waxed_cut_copper":865,"wet_sponge":1005,"white_concrete":1006,"white_concrete_powder":1007,"white_terracotta":1008,"white_wool":1009,"yellow_concrete":1010,"yellow_concrete_powder":1011,"yellow_terracotta":1012,"yellow_wool":1013};
const viewVersion = 122;
function pictureFor(s){
    if(s.typeId==="mzc:rotator")return art["mzc:rotator"];
    if(!s.typeId.startsWith("minecraft:"))return 0;
    const id=s.typeId.slice(10);
    let extra;
    if(id==="bed")extra=s.localizationKey.split(".")[2];
    else if(id.endsWith("potion"))extra=s.localizationKey.split(".")[1];
    else if(id==="arrow"&&s.localizationKey.startsWith("tipped_arrow."))extra=s.localizationKey.split(".")[2];
    else if(id==="elytra"){
        const d=s.getComponent("minecraft:durability");
        if(d&&d.damage>=d.maxDurability-1)extra="broken";
    }
    return (extra&&art["@"+id+"."+extra])||art[id]||0;
}
function frameView(s){
    const id=s.typeId;
    let icon=pictureFor(s),form=1;
    if(!icon&&id.startsWith("minecraft:")){
        icon=solids[id.slice(10)]||0;
        if(icon)form=2;
    }
    if(!icon)form=BlockTypes.get(id)||id==="minecraft:polished_blackstone_stair"?3:4;
    let glint=id==="minecraft:enchanted_book"||id==="minecraft:enchanted_golden_apple"||id==="minecraft:nether_star";
    try{glint=glint||!!s.getComponent("minecraft:enchantable")?.getEnchantments()?.length;}catch{}
    return {icon,form,glint,depth:form===1 ? .423 : (form===2 ? .213 : .225)};
}
function applyView(e,s,v,previous){
    // Older helpers equipped a generic copy. Clear that copy on migration,
    // never the stack in the separate inventory. New icons have no equipment.
    if(!v.icon||previous){
        const id=v.icon?"minecraft:air":s.typeId;
        if(!/^[a-z0-9_.-]+:[a-z0-9_./-]+$/.test(id)||!ItemTypes.get(id)&&id!=="minecraft:air")throw Error("unregistered item");
        if(!e.runCommand("replaceitem entity @s slot.weapon.mainhand 0 "+id+" 1").successCount)throw Error("unsupported model");
    }
    e.setProperty("mzc:art",v.icon);
    e.setProperty("mzc:form",v.form);
    e.setProperty("mzc:glint",v.glint);
    e.setProperty("mzc:pose",0);
}
function migrateView(e,data){
    if(data.view===viewVersion)return;
    const s=inventory(e)?.getItem(0);
    if(!s)return;
    const v=frameView(s);
    applyView(e,s,v,true);
    const next={...data,view:viewVersion,depth:v.depth,form:v.form};
    e.setDynamicProperty(anchor,JSON.stringify(next));
    Object.assign(data,next);
}
function attach(b,p,source,creative,slot){
    const id=source.typeId;
    if(!/^[a-z0-9_.-]+:[a-z0-9_./-]+$/.test(id)||!ItemTypes.get(id))return false;
    const stack=source.clone();stack.amount=1;
    const v=frameView(stack);
    const data={...b.location,base:b.typeId,creative,depth:v.depth,form:v.form,view:viewVersion};
    let e;
    try{
        const {yaw,roll}=pose(b);
        e=b.dimension.spawnEntity(holder,mountPoint(b,data.depth,yaw),{initialRotation:yaw});
        e.setProperty("mzc:wall_roll",roll);
        const vault=inventory(e);
        if(!vault||vault.getItem(0))throw Error("no free slot");
        applyView(e,stack,v,false);
        register(e,data);
        vault.setItem(0,stack);
        consume(p,source,creative,slot);
    }catch{
        if(e?.isValid){inventory(e)?.setItem(0);unbind(e,data);}
        return false;
    }
    sound(b,1.2);
    return true;
}
function insertSign(b,p,source,creative){
    const id=source.typeId;
    if(!itemName(id))return false;
    const before=b.permutation,face=directions.indexOf(before.getState(wall));
    const mounted=wallPose(b);
    if(mounted.roll!==0){
        tell(p,"§e请先用壁挂旋转杖将招牌框转回 0°，再装入告示牌。");return false;
    }
    if(mounted.turn!==0){
        tell(p,"§e原版墙牌需要四正方向，请先将外框转正。");return false;
    }
    const backing=b[directions[face]]();
    if(!backing||backing.isAir||backing.isLiquid||backing.typeId.endsWith("_sign")){
        tell(p,"§e招牌后方需要墙面支撑。");return false;
    }
    const data={...b.location,base:b.typeId,face,sign:signName(id),item:id};
    let e;let changed=false;
    try{
        const next=BlockPermutation.resolve(data.sign,{facing_direction:faces[face]});
        e=b.dimension.spawnEntity(trim,{x:data.x+.5,y:data.y,z:data.z+.5},{initialRotation:180+face*90});
        e.setProperty("mzc:carved",data.base==="mzc:oak_sign_1");
        register(e,data);
        b.setPermutation(next);changed=true;
        if(b.typeId!==data.sign||!b.getComponent("minecraft:sign"))throw Error("unsupported sign");
        consume(p,source,creative);
    }catch{
        if(changed&&b.typeId===data.sign)b.setPermutation(before);
        if(e?.isValid)unbind(e,data);
        tell(p,"§e未装入告示牌。请确认墙面和手中的物品。");return false;
    }
    tell(p,"§f空手再点一次即可写字。潜行空手点击可取下告示牌。");
    sound(b);return true;
}
function detachSign(b,p,rec,creative){
    const {e,data}=rec;
    if(!e.isValid||e.typeId!==trim||data.sign!==b.typeId||!surrounds.has(data.base))return false;
    const next=BlockPermutation.resolve(data.base,{[wall]:directions[data.face],[stage]:0});
    const item=new ItemStack(data.item);
    b.setPermutation(next);
    prepareWall(b);
    unbind(e,data);
    if(!creative)returnStack(item,p,b.dimension,b.center());
    sound(b,.82);
    return true;
}
function act(b,p,stack,creative,sneak){
    const rec=find(b);
    if(surrounds.has(b.typeId)){
        if(!rec&&itemName(stack?.typeId))insertSign(b,p,stack,creative);
        else tell(p,"§f手持普通告示牌点击外框即可安装。");
        return;
    }
    if(native(b.typeId)){
        if(rec&&sneak&&!stack)detachSign(b,p,rec,creative);
        return;
    }
    if(!displays.has(b.typeId))return;
    if(!rec){
        // The next hotbar slot is also usable for tools that consume right click.
        const slot=sneak&&!stack?(p.selectedSlotIndex+1)%9:p.selectedSlotIndex;
        if(!stack&&sneak)stack=inventory(p)?.getItem(slot);
        if(!stack){tell(p,"§f手持物品点击展示框，或潜行空手展示右一格物品。");return;}
        if(attach(b,p,stack,creative,slot))tell(p,"§f空手旋转 · 持物调整展示 · 潜行空手取回");
        else tell(p,"§e这件物品暂时无法展示，物品仍在手中。");
        return;
    }
    if(rec.e.typeId!==holder||rec.data.base!==b.typeId)return;
    if(sneak&&!stack){
        release(rec,p,!creative||!rec.data.creative);
        sound(b,.8);return;
    }
    migrateView(rec.e,rec.data);
    const prop=stack?"mzc:pose":"mzc:roll", count=stack?6:8;
    const value=(rec.e.getProperty(prop)+1)%count;
    rec.e.setProperty(prop,value);
    tell(p,stack?"§f"+(rec.data.form<=2?"展示尺寸 ":"展示姿态 ")+(value+1)+" / 6   §7· 潜行空手取回":"§f展品转角 "+value*45+"°   §7· 潜行空手取回");
    sound(b);
}
world.beforeEvents.playerInteractWithBlock.subscribe(e=>{
    const b=e.block,id=b.typeId;
    if(e.cancel||(!displays.has(id)&&!surrounds.has(id)&&!native(id)))return;
    const p=e.player,held=e.itemStack?.typeId,sneak=p.isSneaking;
    if(held==="mzc:wall_rotator"){
        if(native(id)&&find(b)?.e.typeId===trim){
            e.cancel=true;
            if(e.isFirstEvent!==false)system.run(()=>tell(p,"§e请先潜行空手取下告示牌，再旋转招牌框。"));
        }
        return;
    }
    if(held==="mzc:rotator"||(p.hasTag("mzc_gallery_user")&&["minecraft:compass","minecraft:paper","minecraft:feather"].includes(held)))return;
    if(sneak&&held)return;
    if(native(id)){
        // Installed signs keep the native text editor, dye and glowing ink.
        if(!sneak||held||!find(b))return;
    }
    const pos=b.location,dim=b.dimension,slot=p.selectedSlotIndex;
    e.cancel=true;
    if(e.isFirstEvent===false||cooldowns.has(p.id))return;
    const who=p.id;
    cooldowns.add(who);system.runTimeout(()=>cooldowns.delete(who),3);
    system.run(()=>{
        try{
            if(!p.isValid||p.dimension.id!==dim.id||p.selectedSlotIndex!==slot||distance(p.location,pos)>64)return;
            const mode=String(p.getGameMode()).toLowerCase();
            if(mode!=="survival"&&mode!=="creative")return;
            const target=dim.getBlock(pos),stack=inventory(p)?.getItem(slot);
            if(target?.typeId!==id||stack?.typeId!==held)return;
            act(target,p,stack,mode==="creative",sneak);
        }catch{tell(p,"§e暂时无法调整展品，请稍后重试。");}
    });
});
system.beforeEvents.startup.subscribe(({blockComponentRegistry:r})=>{
    r.registerCustomComponent("mzc:exhibit",{
        onBreak({block:b,brokenBlockPermutation:old}){
            if(b.typeId===old.type.id)return;
            const rec=find(b);
            if(rec?.e.typeId===holder&&rec.data.base===old.type.id)release(rec,undefined,!rec.data.creative);
        }
    });
});
world.afterEvents.playerBreakBlock.subscribe(({player:p,block:b,brokenBlockPermutation:old})=>{
    if(!native(old.type.id))return;
    const rec=find(b);
    if(rec?.e.typeId===trim&&rec.data.sign===old.type.id)release(rec,undefined,String(p.getGameMode()).toLowerCase()!=="creative");
});
// Reconcile only known, loaded helpers. A sleeping chunk never loses its item.
// Across dimensions the only index is the entity's persisted anchor.
let cursor;
system.runInterval(()=>{
    if(!bound.size){cursor=undefined;return;}
    if(!cursor)cursor=bound.entries();
    for(let j=0;j<48;j++){
        const entry=cursor.next();if(entry.done){cursor=undefined;break;}
        const [k,{e,data,since}]=entry.value;
        try{
            if(!e?.isValid){bound.delete(k);continue;}
            if(system.currentTick-since<4||!e.dimension.isChunkLoaded(data))continue;
            const b=e.dimension.getBlock(data);
            if(!b)continue;
            if(b.typeId!==(data.sign||data.base))release({e,data},undefined,!data.creative);
            else orient(e,b,data);
        }catch{}
    }
},5);
