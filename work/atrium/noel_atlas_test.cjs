// Exercise the shipped, self-contained atlas without a web server.
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright-core");

const atlas = path.resolve(__dirname, "../../outputs/水野四季馆/Mizuno_Christmas_Atlas.html");

async function test() {
    const browser = await chromium.launch({channel: "chrome", headless: true});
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
        assert.match(await page.title(), /星灯雪镇/);
        assert.equal(await at("#hits").innerText(), "1,059");
        assert.equal(await at("#map .pin").count(), 12);
        await images("#ground, #grid img");

        await at("#openHelp").click();
        assert.match(await at("#help").innerText(), /自动转换新放的原版方块/);
        await at("#close").click();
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
        await at(".pin").filter({hasText: "水晶球"}).click();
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
        assert.equal(await at("#portraits article").count(), 4);
        await images("#portraits img");
        await at("#shutAlbum").click();
        await at(".pin").filter({hasText: "雪幕剧场"}).click();
        assert.ok(await at("#movie").isVisible());
        await at("#endShow").click();
        assert.deepEqual(errors, []);
        console.log("Offline atlas OK: 1,059 exhibits, 42 animated paintings, cat game, search, globe, plots, residents and theatre.");
    } finally {
        await browser.close();
    }
}

test().catch(error => { console.error(error); process.exitCode = 1; });
