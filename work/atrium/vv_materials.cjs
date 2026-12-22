// Compile numeric surface properties at the original texel resolution. The
// albedo bytes go straight from the input archive to the output archive.
"use strict";

const fs = require("node:fs");
const {PNG} = require("pngjs");

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const ramp = (v, lo, hi) => clamp((v-lo)/(hi-lo), 0, 1);

// Metal, perceptual roughness, subsurface scattering, relief strength.
// No universal PBR fallback: leave textures from other packs alone.
const surfaces = {
    rock:    [  0, 222,  0, .145],
    soil:    [  0, 236,  0, .110],
    timber:  [  0, 216,  0, .115],
    endWood: [  0, 225,  0, .100],
    cloth:   [  0, 242,  3, .065],
    clay:    [  0, 213,  0, .090],
    glaze:   [  0, 177,  0, .055],
    foliage: [  0, 229, 31, .062],
    snow:    [  0, 233, 18, .060],
    ice:     [  0, 155, 10, .042],
    glass:   [  0, 146,  0, .020],
    liquid:  [  0,  82,  0, .340],
    // Painted panes, jars and small water surfaces inside Life models.
    pane:    [  0, 168,  0, 0],
    still:   [  0, 150,  0, .080],
    unlit:   [  0, 218,  0, 0],
    metal:   [127, 167,  0, .078],
    patina:  [ 49, 197,  0, .107],
    copper:  [110, 177,  0, .093],
    gold:    [138, 161,  0, .071],
    crystal: [  8, 157,  4, .066],
    wax:     [  0, 198, 11, .052],
    ceramic: [  0, 193,  0, .067],
    flame:   [  0, 238,  0, 0],
    leather: [  0, 214,  0, .058],
    sprite:  [  0, 220,  0, .054],
    matte:   [  0, 231,  0, 0]
};

function surface(group, name, path) {
    if (group === "particle" || group === "particles" || group === "painting") return "matte";
    if (group === "entity") {
        if (/copper_golem|chest\/copper/.test(path)) return /weathered|oxidized/.test(name) ? "patina" : "copper";
        if (/iron_golem|minecart|anvil/.test(path)) return "metal";
        if (/\/chest\/|\/boat\//.test(path)) return "timber";
        if (/\/bed\/|\/wool|\/carpet/.test(path)) return "cloth";
        return "matte";
    }
    if (group === "trims") return "metal";
    if (group === "blocks" && /^(cauldron_)?water_(still|flow|placeholder)|^cauldron_water$/.test(name)) return "liquid";
    if (/^sea_lantern$|^beacon$|froglight|^end_rod$|^redstone_lamp/.test(name)) return "ceramic";
    if (/candle|honey_block|honeycomb/.test(name)) return "wax";
    if (/^fire_[01]|^(soul_)?campfire$|^lava_|^portal$|^end_portal$/.test(name)) return "flame";
    if (/glass|^bottle|^potion_bottle/.test(name)) return "glass";
    if (/^ice($|_)|_ice$/.test(name)) return "ice";
    if (/snow|powder_snow/.test(name)) return "snow";
    if (/leaves|sapling|roots|grass|moss|vines?|fern|lily|kelp|seagrass|flower|plant|bush|blossom|azalea|petal|crop|tulip|daisy|poppy|mushroom|sugarcane|reeds|wheat|cactus|lilac|orchid|fungus|nether_sprouts|propagule|dripleaf|dandelion|bamboo_(singleleaf|small|large|stalk)|torchflower/.test(name)) return "foliage";
    if (/wool|carpet|banner|bed_|cotton/.test(name)) return "cloth";
    if (/leather|saddle|bundle/.test(name)) return "leather";
    if (/_(ore|raw)$|ancient_debris|gilded_blackstone/.test(name)) return "rock";
    if (/copper|lightning_rod/.test(name) && !name.includes("torch")) {
        return /oxidized|weathered/.test(name) ? "patina" : "copper";
    }
    if (/^(gold|golden)(_|$)|^raw_gold/.test(name)) return "gold";
    if (/^(iron|netherite|chain|chainmail|anvil|heavy_core|hopper|lantern|soul_lantern|bucket|shears|cauldron|shield|bell|flint_and_steel|raw_iron)(_|$)|^rail_|^trapdoor_iron|^door_iron/.test(name)) return "metal";
    if (/amethyst|diamond|emerald|quartz_crystal|crystal/.test(name)) return "crystal";
    if (/glazed|polished|quartz_block|prismarine|obsidian/.test(name)) return "glaze";
    if (/clay|terracotta|pottery|flower_pot|brick|resin/.test(name)) return "clay";
    if (/sand($|_)|dirt|gravel|farmland|mud|podzol|soul_soil|netherrack/.test(name)) return "soil";
    if (/(log|stem|wood|bamboo).*(_top|_end)$/.test(name)) return "endWood";
    if (/wood|plank|log|stem|stripped|door|bookshelf|crafting|barrel|chest|jukebox|composter|ladder|scaffold|bamboo|fence|loom|cartography|fletcher|noteblock|trapdoor|sign|boat|stick|torch|lectern/.test(name)) return "timber";
    return group === "items" ? "sprite" : "rock";
}

// Life's atlas uses colour names for connected glass and numbered files
// for wall textures. Resolve their families before interpreting CIT names.
function lifeSurface(path, name) {
    const folder = path.split("/")[3];
    if (folder === "tiles") return "clay";
    if (folder === "glass") return "pane";
    if (folder === "ctm") {
        if (name.startsWith("path_")) return "soil";
        if (name.startsWith("quartz_")) return "glaze";
        if (name.startsWith("mzc_ctm_birch_double_slab")) return "timber";
        if (name.startsWith("mzc_ctm_brick_double_slab")) return "clay";
        if (/^(black|blue|brown|cyan|gray|green|light_blue|light_gray|lime|magenta|orange|pink|purple|red|white|yellow)_/.test(name)) return "pane";
        return "rock";
    }
    if (folder === "rail") return name === "fence_nether_brick" ? "rock" : "timber";
    if (folder === "je") {
        if (/^(fern|grass)_/.test(name)) return "foliage";
        if (/^(bookshelf|crafting_table|oak_planks)/.test(name)) return "timber";
        return name === "je_brick_wall" ? "clay" : "rock";
    }
    if (name.startsWith("item_")) return surface("items", name.slice(5), path);
    if (name.startsWith("block_")) {
        const block = name.slice(6);
        if (/^(carrots|beetroots|potatoes|peony|rose_bush|hay_block)/.test(block)) return "foliage";
        if (/^flower_pot/.test(block)) return "clay";
        if (/^cake/.test(block)) return "matte";
        return surface("blocks", block, path);
    }
    // The original lit MERs are dielectric with roughness 196–220.
    // Turning off a lantern should not turn it into polished metal.
    if (name.endsWith("_off")) return "unlit";
    if (name.startsWith("movement_")) return "timber";
    if (!name.startsWith("cit_")) return "matte";
    const cit = name.slice(4);
    if (/^water_still/.test(cit)) return "still";
    if (/^painting|_sign_text_|^(paper|weighing_paper|map|book|enchanted_book|butterfly)/.test(cit)) return "matte";
    if (/bottle|_jar$|potion|^globe/.test(cit)) return "pane";
    if (/^wooden_flower_pot|^tulip_planter/.test(cit)) return "timber";
    if (/^(terracotta|brick|flower_pot|cactus_pot)/.test(cit)) return "clay";
    if (/^plate_gold|^cutlery_gold|^gold_|^light_weighted/.test(cit)) return "gold";
    if (/^(plate|sink|bowl|glowstone)/.test(cit)) return "ceramic";
    if (/^(iron_|main_item_iron|cauldron|lantern|cutlery|kettle|cooking_pot|heavy_weighted)/.test(cit)) return "metal";
    if (/(^|_)bucket|^typewriter|^compass/.test(cit)) return "metal";
    if (/^(bed_|party_flag|lifebuoy|sheep|white_(carpet|banner))/.test(cit)) return "cloth";
    if (/^(leather|rabbit_hide)/.test(cit)) return "leather";
    if (/leaves|sapling|^(fern|vine|grass|bamboo|cactus|wheat|nether_wart)/.test(cit)) return "foliage";
    if (/tulip|^(allium|azure_bluet|blue_orchid|cornflower|dandelion|lily_of_the_valley|oxeye_daisy|poppy|wither_rose)/.test(cit)) return "foliage";
    if (/basket|chest|_sign|_log|trapdoor|_fence|^wall_shelf/.test(cit)) return "timber";
    if (/^(barrel|clock|crafting_table|cutting_board|handle|item_frame|shield|stick|torch)/.test(cit)) return "timber";
    if (cit.startsWith("snow_block")) return "snow";
    return "matte";
}

// A bright coat of paint does not make a lamp. Masks refer to the actual
// lantern cage, torch handle and wick coordinates on each Mizuno frame.
function emission(group, name, x, y, r, g, b, light) {
    if (group === "entity") {
        if (/eyes|bioluminescent|pulsating_spots|warden_heart|glow_squid|^blaze$/.test(name))
            return 13 * ramp(Math.max(r,g,b), 68, 236);
        return 0;
    }
    if (group === "items") {
        if (/^torch_on$|^torch$|^lantern$|^glowstone_dust|^blaze_(powder|rod)|^glow_berries/.test(name))
            return 12 * ramp(r, 165, 252) * ramp(g-b, 24, 92);
        return 0;
    }
    if (group !== "blocks") return 0;
    switch (name) {
        case "sea_lantern": return 23 * ramp(light, 126, 248);
        case "glowstone": return 25 * ramp(light, 96, 223);
        case "redstone_lamp_on": return 26 * ramp(light, 104, 223);
        case "pumpkin_face_on": return 20 * ramp(g, 146, 216);
        case "shroomlight": return 10 * ramp(light, 109, 218);
        case "end_rod": return 26 * ramp(light, 128, 233);
        case "beacon": return 17 * ramp(light, 105, 231);
        case "magma": return 5 * ramp(r, 136, 249);
        case "redstone_torch_on": return y >= 8 && y <= 11 ? 20 * ramp(r, 136, 241) : 0;
        case "torch_on": case "copper_torch": case "soul_torch":
            return y <= 7 ? 25 * ramp(Math.max(r,g,b), 158, 250) : 0;
        case "campfire_log_lit": case "soul_campfire_log_lit":
            return 12 * ramp(Math.max(r,g,b), 151, 242);
        case "smoker_front_on": case "furnace_front_on": case "blast_furnace_front_on":
            return 19 * ramp(r-b, 54, 135) * ramp(r, 120, 225);
        case "cave_vines_head_berries": case "cave_vines_body_berries":
            return 14 * ramp(r-g, 14, 71) * ramp(r, 145, 222);
        case "glow_lichen": case "sea_pickle": case "firefly_bush_firefly":
            return 9 * ramp(light, 58, 215);
        case "repeater_on": case "comparator_on": case "observer_back_lit":
            return 12 * ramp(r-g, 52, 151);
        case "portal": case "end_portal": case "respawn_anchor_top": case "crying_obsidian":
            return 8 * ramp(b, 89, 210);
    }
    if (/lantern$/.test(name)) return x < 6 && ((y >= 3 && y <= 7) || y === 1)
        ? 37 * ramp(light, 68, 217) : 0;
    if (/candle_lit$/.test(name)) return y === 5 || (y < 8 && r > 230 && g > 206) ? 14 : 0;
    if (/copper_bulb_lit/.test(name)) return 22 * ramp(light, 151, 229);
    if (/froglight/.test(name)) return 18 * ramp(light, 117, 225);
    if (/^lava_/.test(name)) return 5 + 7 * ramp(light, 58, 215);
    if (/^fire_[01]|^(soul_)?campfire$/.test(name)) return 5 + 4 * ramp(light, 68, 207);
    return 0;
}

// Separate a vein from its host rock, and tool heads from wooden handles.
// Geometry and hue both matter; judging metal from brightness alone makes
// pale stone, snow and cloth sparkle.
function finish(base, group, name, r, g, b, glow) {
    if (name.endsWith("_ore") || name === "gilded_blackstone") {
        if (name.includes("iron") && r-g > 19 && g-b < 33) return "metal";
        if (name.includes("copper") && (r-g > 28 || g-r > 6)) return g-r > 6 ? "patina" : "copper";
        if (/gold|gilded/.test(name) && r-b > 69 && g-b > 41) return "gold";
        if (/diamond|lapis|emerald/.test(name) && Math.max(g,b) > r+11) return "crystal";
        if (name.includes("redstone") && r > g+42) return "crystal";
    }
    if (group === "items") {
        if (/_axe|_hoe|_shovel|_sword|pickaxe|_spear/.test(name) && r-b > 17 && r > g && g < 133)
            return "timber";
        if (name.startsWith("bucket_") && Math.max(r,g,b)-Math.min(r,g,b) > 56) return "sprite";
        if (/golden_(apple|carrot)/.test(name)) return "wax";
    }
    if (group === "blocks") {
        if (/^(rail_|door_wood|door_spruce|trapdoor$)/.test(name))
            return Math.abs(r-b) < 22 && r > 60 ? "metal" : "timber";
        if (glow && /lantern|copper_bulb/.test(name)) return "ceramic";
        if (name === "grass_side" && r > b+17) return "soil";
    }
    return base;
}

function png(width, height, bytes, type) {
    // MERS alpha stores scattering, not opacity. Its RGB must survive even
    // at zero alpha. Use a real RGB PNG for the tangent-space vectors.
    return PNG.sync.write({width, height, data: bytes}, {
        colorType:type, inputColorType:type, inputHasAlpha:type === 6, deflateLevel:7
    }).toString("base64");
}

function compile(path, width, height, input, tga) {
    const group = path.split("/")[1];
    // Life's terrain variants use paths like oak_planks/3 or gravel/1.
    // Classify those by material, while retaining their real texture keys.
    const file = path.split("/").at(-1);
    const name = group === "blocks" && /^\d+$/.test(file) ? path.split("/").at(-2) : file;
    const life = path.startsWith("textures/blocks/mzc/");
    const base = life ? lifeSurface(path, name) : surface(group, name, path);
    const tool = life && name.startsWith("item_");
    // Don't interpret UV islands, lettering or cutout borders as bumps.
    // The two water strips use their own frame-local, low-amplitude ripples.
    const flat = life && base !== "still" && (/^(cit|item|life|movement)_/.test(name)
        || input.some((v,i) => i%4 === 3 && v < 255));
    const water = base === "liquid";
    const frame = group === "blocks" && height % width === 0 ? width : height;
    const count = width * height;
    if (input.length !== 4 * count) throw Error("Invalid RGBA size for " + path);
    const mers = Buffer.alloc(count * 4);
    const intensity = new Float32Array(count);
    const relief = new Float32Array(count);
    const opacity = new Uint8Array(count);
    let raised = false;
    // Bedrock uses alpha in several TGAs as a tint/overlay mask. RGB may
    // still be visible where it is zero (notably snowed grass).
    for (let i=0; i<count; ++i) {
        const r=input[4*i], g=input[4*i+1], b=input[4*i+2], a=input[4*i+3];
        if (!a && !(tga && (r || g || b))) {
            mers[4*i+2]=255;
            continue;
        }
        opacity[i]=1;
        const light = intensity[i] = .25*r + .60*g + .15*b;
        const x = i%width, y = Math.floor(i/width)%frame;
        const glow = life ? 0 : Math.round(emission(group, name, x, y, r, g, b, light));
        const material = tool ? finish(base, "items", name.slice(5), r, g, b, glow)
                              : finish(base, group, name, r, g, b, glow);
        const [metal, rough, scatter, gain] = surfaces[material];
        const spec = (light-128) / 127;
        mers[4*i] = metal ? Math.round(metal*(.92+.08*spec)) : 0;
        mers[4*i+1] = glow;
        mers[4*i+2] = Math.round(water ? clamp(83-(light-142)*.35, 64, 101)
                                         : clamp(rough-spec*13, 133, 250));
        mers[4*i+3] = Math.round(scatter*(.9+.1*spec));
        // Entity UV islands, painted details, particles and item sprites
        // stay flat. Add no fake silhouettes on luminous pixels.
        if (group === "blocks" && gain && !glow && !flat) {
            relief[i]=life ? gain*.5 : gain;
            raised=true;
        }
    }

    let normal;
    if (raised) {
        const vectors = Buffer.alloc(3*count);
        const bound = life ? 7 : water ? 15 : 18;
        for (let i=0; i<count; ++i) {
            const x=i%width, y=Math.floor(i/width)%frame;
            const row=i-x, col=i-y*width;
            // Never sample above/below this flipbook frame, or borrow colour
            // from a transparent texel on the opposite side of a cutout.
            const sample = j => opacity[j] ? intensity[j] : intensity[i];
            const dx = sample(row+(x+1)%width) - sample(row+(x+width-1)%width);
            const dy = sample(col+((y+1)%frame)*width) - sample(col+((y+frame-1)%frame)*width);
            const u = Math.round(clamp(-dx*relief[i], -bound, bound));
            const v = Math.round(clamp(-dy*relief[i], -bound, bound));
            vectors[3*i] = 128 + u;
            vectors[3*i+1] = 128 + v;
            vectors[3*i+2] = 128 + Math.round(Math.sqrt(127**2-u*u-v*v));
        }
        normal=png(width, height, vectors, 2);
    }
    return [png(width, height, mers, 6), normal];
}

// Preserve the authored metal, roughness and exact lit-pixel mask. These
// inputs are existing three-channel MER images, not albedo samples.
function softenLamp(encoded) {
    const {width, height, data, colorType} = PNG.sync.read(Buffer.from(encoded, "base64"));
    if (colorType !== 2) throw Error("Expected RGB lamp MER");
    const rgb = Buffer.alloc(width*height*3);
    for (let i=0; i<width*height; ++i) {
        const g = data[4*i+1];
        rgb[3*i] = data[4*i];
        rgb[3*i+1] = g ? Math.max(1, Math.round(g*37/255)) : 0;
        rgb[3*i+2] = data[4*i+2];
    }
    return png(width, height, rgb, 2);
}

// Both modes use extension-free Bedrock paths as keys.
const lamps = process.argv.includes("--soft-lamps");
const result = {};
for (const [path, sample] of Object.entries(JSON.parse(fs.readFileSync(0,"utf8")))) {
    if (lamps) {
        result[path] = softenLamp(sample);
    } else {
        const [w,h,rgba,tga] = sample;
        result[path] = compile(path, w, h, Buffer.from(rgba, "base64"), tga);
    }
}
process.stdout.write(JSON.stringify(result));
