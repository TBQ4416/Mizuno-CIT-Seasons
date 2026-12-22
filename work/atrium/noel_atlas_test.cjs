// Exercise the shipped, self-contained atlas without a web server.
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright-core");

const atlas = path.resolve(__dirname, "../../outputs/水野四季馆/Mizuno_Christmas_Atlas_1.2.1.html");

async function test() {
    // Keep system transport controls from pausing headless playback mid-seek.
    const browser = await chromium.launch({channel: "chrome", headless: true,
        args: ["--disable-features=HardwareMediaKeyHandling,MediaSessionService"]});
    try {
        const page = await browser.newPage({offline: true, viewport: {width: 1440, height: 960}});
        page.setDefaultTimeout(6000);
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text().slice(0, 200)); });
        page.on("request", req => { if (/^https?:/.test(req.url())) errors.push(req.url()); });
        const at = selector => page.locator(selector);
        const images = selector => at(selector).evaluateAll(list => Promise.all(list.map(img => img.decode())));
        await page.goto(pathToFileURL(atlas).href, {timeout: 30000});
        assert.match(await page.title(), /星灯雪镇 · 水野圣诞馆漫游图 1\.2\.1/);
        assert.match(await at("footer").innerText(), /生活装饰 2\.5\.1/);
        assert.equal(await at("#hits").innerText(), "1,065");
        assert.equal(await at("#map .pin").count(), 12);
        await images("#ground, #grid img");
        const stats = await page.evaluate(async () => {
            const canvas = document.createElement("canvas");
            canvas.width = canvas.height = 180;
            const ctx = canvas.getContext("2d", {willReadFrequently: true});
            const art = new Set(), missing = [];
            for (const row of items) {
                const img = new Image();
                img.src = image(row);
                await img.decode();
                for (const id of [row[2],row[14],row[15]].filter(Boolean)) {
                    if (!ids.get(id)?.has(row[0])) missing.push(id);
                }
                if (row[15] && row[2].startsWith("mzc:")) {
                    ctx.clearRect(0,0,180,180);
                    ctx.drawImage(img,0,0,180,180);
                    const rgba = ctx.getImageData(0,0,180,180).data;
                    const colours = new Set(new Uint32Array(rgba.buffer));
                    if (colours.size < 15) missing.push(row[2]);
                    art.add(canvas.toDataURL());
                }
            }
            return [items.length, items.filter(r => r[14]).length, art.size, missing];
        });
        assert.deepEqual(stats, [1065,84,20,[]]);

        await at("#openHelp").click();
        assert.match(await at("#help").innerText(), /自动转换背包材料和新放的方块/);
        await at("#close").click();
        await at("#preview").click();
        await page.waitForFunction(() => document.getElementById("player").currentTime > 0);
        await at("#preview").click();
        for (const [term, count] of [["原版体验",21], ["立体墙",8], ["双层台阶",6], ["连纹石材",5],
                ["minecraft:cake",3], ["minecraft:seagrass",5], ["minecraft:bookshelf",3],
                ["mzc:je_cake_1",1], ["ctm_grass_path",1], ["mzc:ctm_quartz_double_slab",1]]) {
            await at("#query").fill(term);
            assert.equal(await at("#hits").innerText(), String(count), term);
        }
        for (const term of ["#1061","mzc:je_brick_wall","minecraft:brick_wall","brick_wall",
                            "mzc:je_infested_cracked_stone_bricks_1"]) {
            await at("#query").fill(term);
            await at("#grid .card").click();
            await images("#picture");
            assert.equal(await at("#code").innerText(), "mzc:je_brick_wall");
            assert.match(await at("#target").innerText(), /#1061\s+红砖墙/);
            assert.match(await at("#xyz").innerText(), /114\s+64\s+18/);
            await at("#back").click();
        }
        await at("#query").fill("#964");
        await at("#grid .card").click();
        assert.equal(await at("#code").innerText(), "minecraft:cake");
        assert.match(await at("#note").innerText(), /45 秒/);
        await at("#back").click();
        await at("#active").check();
        for (const term of ["会动的画", "动画"]) {
            await at("#query").fill(term);
            assert.equal(await at("#hits").innerText(), "42");
        }
        for (const [id, hint] of [[664, "白虎追蝶"], [661, "铁塔巡灯"], [647, "井字棋"]]) {
            await at("#query").fill("#"+id);
            await at("#grid .card").click();
            const how = await at("#how").innerText();
            assert.ok(how.includes(hint));
            assert.equal(how.includes("潜行点画收起"), id !== 647);
            await at("#back").click();
        }
        await at("#reset").click();
        await at("#query").fill("#628");
        await at("#grid .card").click();
        assert.equal(await at("#title").innerText(), "打字机");
        assert.match(await at("#target").innerText(), /#628\s+打字机/);
        await at("#back").click();
        await at("#reset").click();
        await at(".pin").filter({hasText: "雪夜书院"}).click();
        assert.equal(await at("#song").innerText(), "《月光》");
        await at("#preview").click();
        await page.waitForFunction(() => !player.paused && player.currentTime > 0 &&
            player.currentSrc === "data:audio/mpeg;base64,"+data.previews[5]);
        assert.ok(await at("#player").evaluate(audio => Math.abs(audio.duration-20) < .1));
        await at(".pin").filter({hasText: "水晶球"}).click();
        assert.ok(await at("#player").evaluate(audio => audio.paused));
        assert.equal(await at("#placeName").innerText(), "圣诞水晶球");
        for (const name of ["东岭雪原", "筑梦庭院"]) {
            await at(".plot-choice").filter({hasText: name}).click();
            assert.ok(await at("#landing").isVisible());
            assert.ok((await at("#plotTitle").innerText()).startsWith(name));
            await images("#planImage");
            await at("#town").click();
            assert.equal(await at("#placeName").innerText(), "圣诞水晶球");
        }
        await at("#castBook").click();
        assert.equal(await at("#portraits article").count(), 6);
        await at("#group").selectOption({label: "雪幕剧场"});
        assert.equal(await at("#portraits article").count(), 16);
        assert.equal(await at("#portraits article").filter({hasText: "舞台"}).count(), 4);
        assert.equal(await at("#portraits article").filter({hasText: "西侧 · 第"}).count(), 6);
        assert.equal(await at("#portraits article").filter({hasText: "东侧 · 第"}).count(), 6);
        assert.equal(await at("#portraits img").evaluateAll(nodes=>new Set(nodes.map(img=>img.src)).size), 16);
        assert.equal(await page.evaluate(()=>data.townfolk.portraits.length),70);
        await images("#portraits img");
        await at("#shutAlbum").click();
        await at(".pin").filter({hasText: "雪幕剧场"}).click();
        assert.ok(await at("#movie").isVisible());
        await page.waitForFunction(()=>document.getElementById("movie").readyState>=1);
        const duration=await at("#movie").evaluate(v=>v.duration);
        assert.ok(Math.abs(duration-148)<=.05, "Unexpected preview duration: "+duration);
        assert.match(await at("#show .credits").innerText(), /器乐精华版 · 150 BPM · 2 分 24 秒/);
        assert.equal(await at("#movie").evaluate(v=>v.paused),true);
        for (const [t, story] of [[0,"雪村"],[22.4,"钟楼"],[60.8,"面包房"],[99.2,"圣诞树"]]) {
            await at('#chapters button[data-start="'+t+'"]').click();
            await page.waitForFunction(start=>{
                const video=document.getElementById("movie");
                return !video.paused&&!video.seeking&&video.currentTime>start&&video.currentTime<start+3;
            },t);
            assert.equal(await at("#chapters [aria-current=true]").getAttribute("data-start"),String(t));
            assert.ok((await at("#act").innerText()).includes(story));
        }
        await at("#meetDancers").click();
        assert.equal(await at("#movie").evaluate(v=>v.paused),true);
        assert.equal(await at("#portraits article").count(),16);
        await page.keyboard.press("Escape");
        assert.ok(await at("#show").isVisible());
        for (const [t, story] of [[137.55,"圣诞树"],[137.6,"鞠躬谢礼"],[143.95,"鞠躬谢礼"],[144,"红幕合拢"]]) {
            await at("#movie").evaluate((v,time)=>{v.currentTime=time;},t);
            await page.waitForFunction(expected=>!document.getElementById("movie").seeking&&
                document.getElementById("act").textContent.includes(expected),story);
            assert.equal(await at("#chapters [aria-current=true]").count(),t<144?1:0);
        }
        await at("#endShow").click();
        await page.waitForFunction(()=>document.getElementById("movie").currentTime===0);
        await page.setViewportSize({width:390,height:844});
        await at("#ballroom").click();
        assert.equal(await at("#chapters [aria-current=true]").getAttribute("data-start"),"0");
        assert.ok(await at("#show").evaluate(el=>el.scrollWidth<=el.clientWidth));
        await at("#meetDancers").click();
        assert.ok(await at("#album").evaluate(el=>el.scrollWidth<=el.clientWidth));
        await at("#shutAlbum").click();
        await at("#endShow").click();
        assert.deepEqual(errors, []);
        console.log("Offline atlas OK: 1,065 slots, 20 new thumbnails, 84 material aliases, 42 animated paintings, cat game, search, audio, globe, plots, 70 portraits and four ballroom chapters.",duration,"seconds.");
    } finally {
        await browser.close();
    }
}

test().catch(error => { console.error(error); process.exitCode = 1; });
