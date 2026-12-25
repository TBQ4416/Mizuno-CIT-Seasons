// Smoke-test the actual offline release, including the embedded images and demos.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright-core");

const root = path.resolve(__dirname, "..");
const version = require("../packs/BP/manifest.json").header.version.join(".");
const dir = path.resolve(process.argv[2] || path.join(root, "dist/release/v"+version));
const read = name => fs.readFileSync(path.join(dir, name), "utf8");
const index = JSON.parse(read("versions.json"));
const documentName = prefix => index.companions.find(x => x.file.startsWith(prefix)).file;
const html = documentName("Mizuno_Catalog_");
const guide = read(documentName("Mizuno_Visitor_Guide_"));
assert(guide.includes(index.tag) && guide.includes(html));
for (const product of Object.values(index.products)) assert(guide.includes(product.file),product.file);
assert(!read(html).includes("/function mzc/large/"));

async function test() {
    const browser = await chromium.launch({channel:process.env.MZC_BROWSER || "chrome",headless:true});
    try {
        const page = await browser.newPage({offline:true,viewport:{width:1366,height:900}});
        const errors = [];
        page.setDefaultTimeout(6000);
        page.on("pageerror", e => errors.push(e.message));
        page.on("request", req => { if (/^https?:/.test(req.url())) errors.push(req.url()); });
        await page.goto(pathToFileURL(path.join(dir,html)).href,{timeout:30000});
        assert((await page.title()).includes(index.tag));
        const stats = await page.evaluate(async () => {
            for(const o of items){
                if (!byId[o.p] || !groups[o.group] || o.rel.some(k=>!byId[k])) throw Error(o.k);
                const pic=new Image();
                pic.src="data:image/png;base64,"+o.img;
                await pic.decode();
            }
            return {info,count:items.length,primary:new Set(items.map(o=>o.p)).size,
                    outside:items.filter(o=>o.slot===null).length};
        });
        assert.equal(stats.count,stats.info.gallery+stats.outside);
        assert.equal(stats.primary,stats.info.creative+stats.info.materials);
        for(const [kind, product] of Object.entries(index.products)){
            assert.equal(stats.info.versions[kind],product.version);
        }
        const click = s=>page.locator(s).first().click();
        const show = async k=>{
            await page.fill("#q", "mzc:"+k);
            await click('[data-detail="'+k+'"]');
            return page.innerText("#content");
        };
        const close=()=>click("#close");
        await page.fill("#q","#630");
        assert.equal(await page.locator("[data-detail]").first().getAttribute("data-detail"),"paper_0");
        await click("#reset");
        await click('[data-f="surface"]');
        await page.selectOption("#place","ceiling");
        assert(await page.locator('[data-detail="painting_decor_16"]').count());
        await click("#reset");
        assert.match(await show("poppy_0_wall"),/\/give @s mzc:poppy_0\s/);
        await close();
        assert.match(await show("je_fern_4"),/\/give @s minecraft:fern/);
        await close();
        const slab=await show("ctm_quartz_double_slab");
        assert(slab.includes("minecraft:quartz_double_slab") && !slab.includes("mzc:gallery"));
        await close();
        await show("bed_0");
        await click("[data-bed]");
        await click("[data-tone='2']");
        assert.match(await page.innerText("#bedCopy"),/minecraft:bed 1 2/);
        await close();
        await show("clock_1b");
        await click("[data-clock]");
        await page.waitForFunction(()=>document.querySelector("#time")?.textContent);
        await click("#plusFive");
        await close();
        await click("#try");
        await page.selectOption("#colour","terracotta_blue");
        await click("#hole");
        assert.equal(await page.locator("#pane button").count(),25);
        await close();
        await click("#turn");
        await click("#right");
        assert((await page.innerText("#degree")).includes("22.5"));
        await close();
        await page.setViewportSize({width:375,height:812});
        assert.match(await show("painting_decor_16"),/三面放置/);
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
            document.querySelector("dialog").scrollWidth<=document.querySelector("dialog").clientWidth+1));
        await close();
        assert.deepEqual(errors,[]);
        console.log("Offline catalogue and guide verified", stats);
    } finally { await browser.close(); }
}
test().catch(e=>{console.error(e);process.exitCode=1;});
