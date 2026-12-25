// From the checkout root: run cit_features.py and cit_size_audit.py first, then
// run this module with Node 22+ and @oai/artifact-tool available to the builder.
// Use --preview-only to validate a candidate without replacing the published file.
import {FileBlob, SpreadsheetFile, Workbook} from "@oai/artifact-tool";
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";

const audit = "dist/audit";
const scratch = path.join(audit, "cit-checklist");
const output = "outputs/1.2.5/Mizuno_CIT_Checklist.xlsx";
const json = async file => JSON.parse(await fs.readFile(file, "utf8"));
const [data, size, manifest] = await Promise.all([
    json(audit + "/cit_features.json"), json(audit + "/cit_size.json"), json("packs/modules/CIT/BP/manifest.json"),
]);
const version = manifest.header.version.join(".");
const {items, blocks, columns, sounds, full_models} = data;
const {groups} = size;
assert.equal(size.counts.ids, blocks.length);
assert.equal(size.counts.creative_ids, items.length);
assert.equal(new Set(blocks.map(b => b.number)).size, blocks.length);
for (const b of blocks) {
    assert.equal(size.blocks[b.id].main, b.item_id);
    assert.equal(size.blocks[b.id].parts, b.count);
}
await fs.mkdir(scratch, {recursive:true});
const wb = Workbook.create({defaultFont:"Helvetica Neue"});
const color = {
    ink:"#203D3C", title:"#174A44", soft:"#E2F0EB", rule:"#B5CEC5", section:"#165950",
    accent:"#824A30", sand:"#F8ECDE", checked:"#086554", grey:"#47605D", light:"#F3F7F6",
};
const font = {name:"Helvetica Neue", size:10, color:color.ink};
const baseURL = "https://github.com/TBQ4416/Mizuno-CIT-Seasons/";
const check = value => value ? "✓" : null;
const col = n => n > 26 ? col(Math.floor((n-1)/26)) + col((n-1)%26+1) : String.fromCharCode(n+64);
const cell = (sheet, address, value) => { sheet.getRange(address).values = [[value]]; };
const formula = (sheet, address, value) => { sheet.getRange(address).formulas = [[value]]; };
const range = (sheet, row, column, height=1, width=1) => sheet.getRangeByIndexes(row-1, column-1, height, width);
const widths = (sheet, list) => list.forEach((w, j) => { range(sheet, 2, j+2).format.columnWidthPx = w; });
const tabs = new Map(), sections = new Map(), tests = [];
const index = wb.worksheets.add("核对总览");
tabs.set(index.name,index);
const header = 7, body = header + 1;

function title(sheet, name, nc, nr) {
    sheet.showGridLines = false;
    const base = range(sheet, 1, 1, nr, nc+1);
    base.format.font = font;
    base.format.verticalAlignment = "center";
    base.format.rowHeight = 18;
    sheet.getRange("A1").format.columnWidth = 2;
    sheet.getRange("A1").format.rowHeight = 7;
    sheet.getRange("A4").format.rowHeight = 7;
    const label = range(sheet,2,2,1,nc);
    label.format.font = {...font, size:14, bold:true, color:color.title};
    label.format.rowHeight = 27;
    label.format.borders = {bottom:{style:"thin",color:color.rule}};
    cell(sheet,"B2",name);
    cell(sheet,"B3",sheet.name);
    sheet.getRange("B3").format.font = {...font, color:color.grey};
    tabs.set(sheet.name, sheet);
}

function band(sheet, row, start, n, text, alternate=false) {
    cell(sheet, "A"+row, "x");
    range(sheet,row,1).format.font = {...font,color:color.rule};
    const block = range(sheet,row,start,1,n);
    block.format.fill = alternate ? color.accent : color.section;
    block.format.font = {...font,bold:true,color:"#FFFFFF"};
    block.format.rowHeight = 20;
    cell(sheet,col(start)+row,text);
}

function labels(r) {
    r.format.fill = color.soft;
    r.format.font = {...font,bold:true,color:color.title};
    r.format.horizontalAlignment = "center";
    r.format.verticalAlignment = "center";
    r.format.wrapText = true;
    r.format.rowHeight = 27;
    r.format.borders = {bottom:{style:"thin",color:color.rule}};
}

const field = (key, label, width, group, options={}) => ({key, label, width, group, ...options});
const identity = [
    field("number","编号",74,"图鉴",{number:"0_0"}), field("name","中文名称",225,"图鉴"),
    field("id","方块 ID",286,"图鉴"), field("group","原分类",150,"图鉴"),
];
const hint = field("hint","操作提示",474,"用法");
const material = field("material", "声音材质",145,"材质音效",{get:b=>sounds[b.sound][0]});
const sign = (key,label,group,fn) => field(key,label,Math.max(86,label.length*16+34),group,
    {mark:true, get:r=>check(fn(r))});
const flags = fields => fields.map(c => sign(c.key,c.label,c.group,r=>r.features.includes(c.key)));
const sortByNumber = rows => [...rows].sort((a,b)=>a.number-b.number);

function table(name, caption, tag, fields, rows, freeze=4) {
    assert(rows.length && fields.length);
    assert.equal(new Set(fields.map(f=>f.label)).size, fields.length);
    const sheet=wb.worksheets.add(name), end=header+rows.length, last=fields.length+1;
    title(sheet,caption,fields.length,end);
    widths(sheet,fields.map(f=>f.width));
    const values=rows.map(r=>fields.map(f=>f.get ? f.get(r) : r[f.key] ?? null));
    const valueRange=range(sheet,body,2,rows.length,fields.length);
    valueRange.values=values;
    const heading=range(sheet,header,2,1,fields.length);
    heading.values=[fields.map(f=>f.label)];
    const t=sheet.tables.add(`B${header}:${col(last)}${end}`,true,tag);
    t.style="TableStyleLight1";
    t.showFilterButton=true;
    labels(heading);
    range(sheet,6,1).format.rowHeight=5;
    const refs=new Map();
    for(let i=0,group=0;i<fields.length;group++){
        const f=fields[i];
        let j=i+1;
        while(j<fields.length && fields[j].group===f.group) j++;
        band(sheet,5,i+2,j-i,f.group,group%2===1);
        if(fields.slice(i,j).every(c=>c.mark)){
            const tick=range(sheet,body,i+2,rows.length,j-i);
            tick.format.horizontalAlignment="center";
            tick.format.font={...font,bold:true,color:color.checked};
            tick.format.borders={left:{style:"thin",color:color.rule}};
            tick.dataValidation={rule:{type:"list",values:["✓"]}};
        }
        i=j;
    }
    for(const [j,f] of fields.entries()){
        const l=col(j+2);
        if(f.number) {
            const r=range(sheet,body,j+2,rows.length,1);
            r.setNumberFormat(f.number);
            r.format.horizontalAlignment="right";
        }
        refs.set(f.key,`'${name}'!$${l}$${body}:$${l}$${end}`);
        if(f.mark && columns.some(c=>c.key===f.key)){
            sections.set(f.key,{name,l,ref:refs.get(f.key), count:values.filter(row=>row[j]==="✓").length});
        }
    }
    sheet.freezePanes.freezeRows(header);
    sheet.freezePanes.freezeColumns(freeze);
    const spec={name,fields,rows,values,sheet,refs,end,last};
    tests.push(spec);
    return spec;
}

const topics = columns.filter(c=>c.group==="互动总览");
const placement = columns.filter(c=>c.summary && c.group!=="互动总览");
const combined = new Set(groups.any_downscaled);
assert.deepEqual(combined,new Set([...Object.keys(full_models),"mzc:fern_0_wall"]));
for(const [id,spec] of Object.entries(full_models)) {
    assert.equal(spec.always,groups.base_downscaled.includes(id),id);
    assert.equal(Math.abs(spec.height),size.blocks[id].parts,id);
}
const active = b=>topics.some(c=>b.features.includes(c.key));
const master = table("主款清单",`独立 CIT ${version} 的创意栏物品与互动分类`,"CitItems",[
    ...identity,field("styles","形态数",88,"图鉴",{get:r=>r.block_ids.length,number:"0"}),
    sign("active","可互动","互动总览",active),...flags(topics),
    sign("full","原尺寸显示","模型支持",r=>r.block_ids.some(id=>combined.has(id))),material,hint,
    field("en","英文名称",355,"原始记录"),field("command","推荐获取指令",376,"原始记录"),
    field("block_ids","关联方块 ID（含主款）",632,"原始记录",{get:b=>b.block_ids.join("  ")}),
],sortByNumber(items));
const allBlocks=sortByNumber(blocks);
const base = table("方块与摆放","逐款核对获取方式、占格、转向和声音","CitBlocks",[
    ...identity,field("mount","设计用途",105,"图鉴"),field("count","占格数",80,"图鉴",{number:"0"}),
    ...flags(placement),
    sign("placed","放置声","放置与破坏",b=>sounds[b.sound][1]),
    sign("broken","破坏声","放置与破坏",b=>sounds[b.sound][2]),
    material,field("sound","声音组",186,"材质音效"),field("item_id","取样主款 ID",286,"归属与用法"),
    {...hint,group:"归属与用法"},
],allBlocks);
const pairs = [
    ["家居经营","家具、门窗、陈列与经营",["家居机关","陈列与经营"]],
    ["厨房园艺","饮食、园艺和水景",["餐饮与厨房","园艺与水景"]],
    ["工坊旅行","制作、测量与旅行工具",["工坊与测量","时间与旅行"]],
    ["创作演奏","绘画、阅读、演奏和玩偶",["绘画与阅读","声音与玩偶"]],
    ["游戏节庆","小游戏、节日和互动特效",["游戏与挑战","节庆与特效"]],
];
for (const [i,[name,caption,groups]] of pairs.entries()) {
    const fields=columns.filter(c=>groups.includes(c.group));
    const first=r=>fields.findIndex(c=>r.features.includes(c.key));
    const records=allBlocks.filter(r=>first(r)!==-1).sort((a,b)=>first(a)-first(b));
    table(name,`${caption}的具体功能`,"CitActions"+(i+1),[...identity,...flags(fields),hint],records);
}
assert.equal(sections.size,columns.length,"Assign each new feature group to a detail sheet");

const soundRows = Object.entries(sounds).map(([sound,[name,place,broken]])=>({sound,name,place,broken}));
const audio=table("材质音效","放置与破坏使用的基岩版声音事件","CitSounds",[
    field("name","材质用途",181,"声音来源"),field("sound","声音组",206,"声音来源"),
    field("items","主款数",95,"覆盖范围",{number:"#,##0"}),field("blocks","方块数",95,"覆盖范围",{number:"#,##0"}),
    field("place","放置事件",273,"原生声音事件"),field("broken","破坏事件",273,"原生声音事件"),
],soundRows,3);
range(audio.sheet,body,4,soundRows.length,2).formulas=soundRows.map((_,i)=>[
    `=COUNTIFS(${master.refs.get("material")},$B${body+i})`,
    `=COUNTIFS(${base.refs.get("sound")},$C${body+i})`,
]);
assert.equal(new Set(soundRows.map(r=>r.name)).size,soundRows.length);

const affected = new Set(Object.values(groups).flat());
const sizeKeys = [
    ["java_oversized","原模超限"],["split","多格拆分"],["transparent_crop","裁透明边"],
    ["base_downscaled","正向缩小"],["angle_downscaled","斜角缩小"],["angle_only","仅斜角缩小"],
    ["any_downscaled","需原尺寸显示"],
];
const records = allBlocks.filter(r=>affected.has(r.id))
    .sort((a,b)=>Number(combined.has(b.id))-Number(combined.has(a.id)));
const sizes=table("尺寸核对","受模型尺寸限制影响的方块与原尺寸显示方式","CitGeometry",[
    ...identity,field("mode","显示方式",230,"显示与占格",{get:r=>{
        if (r.id==="mzc:fern_0_wall") return "斜角用壁挂投影";
        if (r.id.startsWith("mzc:painting_3")) return "原尺寸绘画，倾斜用壁挂投影";
        if (combined.has(r.id)) return size.blocks[r.id].base_scale<1 ? "各角度用辅助实体" : "仅受限斜角用辅助实体";
        return "原生多格拼接";
    }}),
    field("count","占格数",88,"显示与占格",{number:"0"}),
    ...sizeKeys.map(([key,label])=>sign(key,label,"尺寸适配",b=>groups[key].includes(b.id))),
    ...["宽","高","深"].map((axis,i)=>field("axis"+i,axis+"（像素）",110,"Java 原模尺寸",
        {get:r=>size.blocks[r.id].java_size?.[i]??null,number:"0.00"})),
    field("scale","正向比例",116,"原方块几何",{get:r=>size.blocks[r.id].base_scale,number:"0.0%"}),
    ...["22.5","45","-22.5"].map(a=>field(a,a+"° 比例",122,"斜角追加缩放",
        {get:r=>size.blocks[r.id].angles[a]?.angle_scale??null,number:"0.0%"})),
],records);

const dictionary=table("功能字典","功能分类、判断依据与标记数量","CitFeatureMap",[
    field("group","大功能",148,"功能分层"),field("label","核对项",150,"功能分层"),
    field("count","打勾数",100,"统计范围",{number:"#,##0"}),field("tab","所在页",126,"统计范围",
        {get:c=>sections.get(c.key).name}),field("scope","单位",95,"统计范围",
        {get:c=>sections.get(c.key).name===master.name ? "主款" : "方块 ID"}),
    field("description","判断依据",480,"核对方法"),field("key","功能键",154,"维护"),field("source","项目来源",219,"维护"),
],columns.map(c=>({...c,source:null})),3);
range(dictionary.sheet,body,4,columns.length,1).formulas=columns.map(c=>[`=COUNTIFS(${sections.get(c.key).ref},"✓")`]);
const sourceLink=(source, label=path.basename(source))=>
    `=HYPERLINK("${baseURL}${source.endsWith("blocks")?"tree":"blob"}/develop/${source}","${label}")`;
const links=range(dictionary.sheet,body,9,columns.length,1);
links.formulas=columns.map(c=>[sourceLink(c.source)]);
links.format.font={...font,color:color.title,underline:"single"};

const details = [
    ["wand","放置方向和手动微调分开统计。水平杖每次转 22.5°。"],
    ["roll","壁挂杖沿墙面每次转 22.5°。三面放置款仅贴墙时可用。"],
    ["replaceable","只有“藤蔓与庭院”分组的植物可用其他方块直接覆盖。"],
    ["flower_ao","郁金香花叶关闭环境光遮蔽（AO），箱体保留原有明暗。"],
    ["wrap","持树叶点彩球或花叶装入，用剪刀或潜行空手取回树叶。"],
    ["wrap_direct","持装饰右击树叶直接套上。潜行右击可单独放置装饰。"],
    ["wrap_drop","生存模式按掉落规则返还树叶和装饰各一件。创造模式不掉落。"],
    ["surface","点上表面平放，点侧面贴墙，点底面贴顶。贴墙时两把杖都可转。"],
];
const overviewEnd=25+details.length;
title(index,`水野 CIT ${version} 功能核对表`,8,overviewEnd);
widths(index,[184,98,148,122,30,188,106,229]);
band(index,5,2,4,"物品与摆放");
band(index,5,7,3,"交互功能按主款统计",true);
const metricFor = key => {
    const i=columns.findIndex(c=>c.key===key);
    const section=sections.get(key);
    return [columns[i].label,`='功能字典'!D${body+i}`,section.count,section.name,"方块 ID",key];
};
const kpis = [
    ["创意栏主款",`=COUNTA(${master.refs.get("id")})`,items.length,"主款清单","主款"],
    ["方块 ID",`=COUNTA(${base.refs.get("id")})`,blocks.length,"方块与摆放"],
    ["归并变体","=C8-C7",blocks.length-items.length,"方块与摆放"],
    ["可互动主款",`=COUNTIFS(${master.refs.get("active")},"✓")`,items.filter(active).length,"主款清单","主款"],
    ...["yaw","cardinal","locked"].map(metricFor),
    ["声音材质组",`=COUNTA(${audio.refs.get("sound")})`,soundRows.length,"材质音效","声音组"],
    ["有放置声",`=COUNTIFS(${base.refs.get("placed")},"✓")`,blocks.length,"方块与摆放"],
    ["有破坏声",`=COUNTIFS(${base.refs.get("broken")},"✓")`,blocks.length,"方块与摆放"],
];
const checks=new Map();
const metricList=(start, metrics, headings, top=7)=>{
    if (headings) {
        const r=range(index,top-1,start,1,headings.length);
        r.values=[headings];labels(r);
    }
    metrics.forEach(([label,expr,count,tab,unit="方块 ID",key],i)=>{
        const row=top+i;
        if(key)checks.set(key,row);
        cell(index,col(start)+row,label);
        formula(index,col(start+1)+row,expr);
        cell(index,col(start+2)+row,tab);
        if(start===2)cell(index,"E"+row,unit);
        if(i%2===0)range(index,row,start,1,headings?.length??4).format.fill=color.light;
    });
    const nums=range(index,top,start+1,metrics.length);
    nums.format.horizontalAlignment="right";
    nums.format.font={...font,bold:true,color:color.title};
    nums.setNumberFormat("#,##0");
};
metricList(2,kpis,["统计项目","数量","核对页","单位"]);
const topicKpis=topics.map(c=>[c.label,`='功能字典'!D${body+columns.indexOf(c)}`,sections.get(c.key).count,
    pairs.find(p=>p[2].includes(c.label))[0]]);
metricList(7,topicKpis,["大功能","主款数","细项核对页"]);
range(index,7,4,10,2).format.horizontalAlignment="center";
range(index,7,9,10).format.horizontalAlignment="center";
range(index,19,4,5,2).format.horizontalAlignment="center";
range(dictionary.sheet,body,5,columns.length,2).format.horizontalAlignment="center";
band(index,18,2,4,"模型尺寸影响范围",true);
band(index,18,7,3,"阅读说明");
const sizeKpis=[["java_oversized","原模超限"],["split","多格拆分"],["base_downscaled","各角度恢复原尺寸"],
    ["angle_only","仅斜角恢复原尺寸"],["any_downscaled","原尺寸显示合计"]];
for(const [i,[key,label]] of sizeKpis.entries()){
    const row=19+i;
    cell(index,"B"+row,label);
    formula(index,"C"+row,`=COUNTIFS(${sizes.refs.get(key)},"✓")`);
    cell(index,"D"+row,sizes.name);cell(index,"E"+row,"方块 ID");
}
range(index,19,3,5).format.horizontalAlignment="right";
range(index,19,3,5).format.font={...font,bold:true,color:color.accent};
range(index,23,2,1,4).format.fill=color.sand;
[
    "✓ 表示该功能有实现。空白表示不适用或未实现。",
    "主款合并各形态的功能。逐个 ID 请查“方块与摆放”。",
    "同一主款可有多项互动，各类主款数不宜直接相加。",
    "多格拆分与斜角缩小可重叠，原尺寸合计按 ID 去重。",
    "查找操作或实现依据，请筛选“功能字典”中的核对项。",
].forEach((text,i)=>cell(index,"G"+(19+i),text));
band(index,25,2,4,"摆放、旋转与植物");
band(index,25,7,3,"操作说明",true);
const detailKpis=details.map(([key])=>metricFor(key));
metricList(2,detailKpis,null,26);
range(index,26,4,detailKpis.length,2).format.horizontalAlignment="center";
details.forEach(([,text],i)=>cell(index,"G"+(26+i),text));
index.tabColor=color.section;

const guide=wb.worksheets.add("维护说明");
title(guide,"扩展核对项与复核来源",4,22);
widths(guide,[212,338,294,265]);
band(guide,5,2,4,"从物品到功能");
const guideText=[
    ["主款与变体","图鉴编号不重排。先用方块 ID 对照旧表，再按取样关系合并到创意栏主款。"],
    ["大功能与细项","主款清单按互动类型打勾。主题页按首个适用功能分组，同组内按原图鉴编号排序。"],
    ["标记的含义","✓ 表示有实现，不代表所有客户端均已实测。要逐项检查条件，按功能键到功能字典查找。"],
    ["尺寸与占格","原方块几何仍可能缩小。斜角追加缩放相对正向模型，空白表示没有该角度。复合显示不增加占格。"],
    ["声音与材质","方块与摆放页列出每款的声音组。用声音组查材质音效页中的两个事件，可区分放置和破坏。"],
    ["摆放方式","地面、壁挂和吊挂沿用图鉴的设计用途。筛选“三面放置”可找出同一方块能平放、贴墙和贴顶的款式。"],
];
guideText.forEach(([term,text],i)=>{cell(guide,"B"+(6+i),term);cell(guide,"C"+(6+i),text);});
band(guide,12,2,4,"维护顺序与来源",true);
const instructions=[
    ["图鉴编号","按 ID 保留原编号、中文名、英文名和原分类。","outputs/1.2.5/Mizuno_Catalog.csv"],
    ["样品归属","新增独立款时登记主款，换面款在取样映射中指向主款。","work/atrium/build/TAKE.json"],
    ["功能规则","在目标分类添加唯一功能键、说明、来源和适用 ID。","tools/cit_features.py"],
    ["材质与声音","补充材质规则并核对放置、破坏两个原版事件。","tools/cit_sounds.py"],
    ["尺寸筛查","比较 Java 原模和各分件的静态几何，复查受限角度。","tools/cit_size_audit.py"],
    ["重新生成","重建功能和尺寸两份统计数据后运行表格生成器。新分类还需分配到主题页。","tools/cit_checklist.mjs"],
    ["复核结果","改勾后可在功能字典试算。需要同步到主款和变体时，更新源规则再重建。","docs/addons.md"],
];
instructions.forEach(([term,text,src],i)=>{
    const row=13+i;
    cell(guide,"B"+row,term);cell(guide,"C"+row,text);
    formula(guide,"E"+row,sourceLink(src));
});
range(guide,13,5,instructions.length).format.font={...font,color:color.title,underline:"single"};
range(guide,6,2,guideText.length).format.font=range(guide,13,2,instructions.length).format.font={...font,bold:true};
range(guide,13,3,instructions.length,1).format.wrapText=true;
range(guide,13,3,instructions.length,1).format.rowHeight=38;
guide.tabColor=color.accent;
wb.worksheets.setActiveWorksheet(index.name);
console.log("Recalculating",tabs.size,"sheets");
wb.recalculate();
const file=await SpreadsheetFile.exportXlsx(wb);
const candidate=path.join(scratch,"Mizuno_CIT_Checklist.xlsx");
await file.save(candidate);
console.log("Exported",candidate);
const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(candidate));
const get=name=>saved.worksheets.getItem(name);
const overview=get(index.name);
for(const [i,tab] of [...tabs.keys()].entries())assert.equal(saved.worksheets.getItemAt(i).name,tab);
for(const {name,fields,values,end} of tests){
    const sheet=get(name);
    assert.equal(sheet.tables.items.length,1,name);
    const rows=range(sheet,body,2,values.length,fields.length).values;
    for(let i=0;i<rows.length;i++)for(let j=0;j<fields.length;j++){
        const value=values[i][j];
        if(fields[j].mark || value!=null) assert.equal(rows[i][j]??null,value==="" ? null : value,`${name} ${col(j+2)}${body+i}`);
    }
}
function verify(sheet,row,c,n) {
    const r=range(sheet,row,c);
    assert(r.formulas[0][0]?.startsWith("="),`Formula missing ${sheet.name} ${col(c)}${row}`);
    assert.equal(r.values[0][0],n,`${sheet.name} ${col(c)}${row}`);
}
kpis.forEach((metric,i)=>verify(overview,7+i,3,metric[2]));
detailKpis.forEach((metric,i)=>verify(overview,26+i,3,metric[2]));
topicKpis.forEach((metric,i)=>verify(overview,7+i,8,metric[2]));
sizeKpis.forEach(([key],i)=>verify(overview,19+i,3,groups[key].length));
columns.forEach((c,i)=>verify(get(dictionary.name),body+i,4,sections.get(c.key).count));
soundRows.forEach((s,i)=>{
    verify(get(audio.name),body+i,4,items.filter(x=>x.sound===s.sound).length);
    verify(get(audio.name),body+i,5,blocks.filter(x=>x.sound===s.sound).length);
});
const errors=await saved.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
    options:{useRegex:true,maxResults:20}});
console.log("Errors",errors.ndjson.slice(0,600));
console.log((await saved.inspect({kind:"table",range:"核对总览!B6:E11",include:"values,formulas",
    tableMaxRows:6,tableMaxCols:4})).ndjson.slice(0,650));
const previews = new Map([[index.name,`A1:I${overviewEnd}`],[guide.name,"A1:E19"]]);
for(const test of tests)previews.set(test.name,`A1:${col(Math.min(12,test.last))}15`);
for(const [name,area] of previews){
    const blob=await saved.render({sheetName:name,range:area,scale:1,format:"png"});
    await fs.writeFile(path.join(scratch,name+".png"),new Uint8Array(await blob.arrayBuffer()));
}
// Remove one mark per feature on the reopened copy and check both summary levels.
for (const key of checks.keys()) {
    const {name,l}=sections.get(key);
    const id=tests.find(t=>t.name===name).rows.findIndex(b=>b.features.includes(key));
    assert(id!==-1,key);
    cell(get(name),l+(body+id),null);
}
saved.recalculate();
checks.forEach((row,key)=>{
    const n=sections.get(key).count-1;
    verify(get(dictionary.name),body+columns.findIndex(c=>c.key===key),4,n);
    verify(overview,row,3,n);
});
const previewOnly=process.argv.includes("--preview-only");
if(!previewOnly)await fs.copyFile(candidate,output);
console.log("Checked tables, marks, counts, formula response and previews",previewOnly?candidate:output);
