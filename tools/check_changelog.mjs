import { readFileSync } from "node:fs";

const verbs = [
  "新增", "添加", "支持", "开放", "引入", "整合", "更新", "调整", "改用", "改进",
  "优化", "修复", "解决", "纠正", "恢复", "移除", "删除", "停用", "替换", "保留",
  "增加", "减少", "提高", "降低", "缩短", "延长", "允许", "限制", "取消", "避免",
  "重构", "重写", "重命名", "拆分", "合并", "简化", "统一", "同步", "对齐", "补充",
  "升级", "迁移", "备份", "使用", "启用", "禁用", "检查", "核对", "验证", "记录",
  "修正", "适配", "完善", "改为", "更换", "发布", "补齐", "还原", "扩展", "移植",
];

const header = /^■ (\d{4}-\d{2}-\d{2}) (未发布|\d+\.\d+\.\d+)$/;
const section = /^\[([^\[\]]+)\]$/;
const file = process.argv[2] ?? new URL("../changelog.txt", import.meta.url);
const lines = readFileSync(file, "utf8").replace(/^\uFEFF/, "").split(/\r?\n/);

function fail(line, message) {
  console.error(`${process.argv[2] ?? "changelog.txt"}:${line}  ${message}`);
  process.exit(1);
}

const headers = new Set();
const sections = new Set();
let lastDate;
let pendingLine;
let entries = 0;

for (const [index, line] of lines.entries()) {
  const n = index + 1;
  if (!line) continue;
  if (line.trim() !== line) fail(n, "请去掉行首或行尾的空白。");

  const title = line.match(header);
  const group = line.match(section);
  if (title) {
    if (pendingLine) fail(pendingLine, "标题或分组下缺少更新条目。");
    const date = title[1];
    const day = new Date(date);
    if (Number.isNaN(day.getTime()) || !day.toISOString().startsWith(date)) {
      fail(n, "日期无效，请使用真实的年月日。");
    }
    if (lastDate && date > lastDate) fail(n, "请把较新的日期放在前面。");
    if (headers.has(line)) fail(n, "请合并同一天、同一版本的记录。");
    headers.add(line);
    sections.clear();
    lastDate = date;
    pendingLine = n;
    continue;
  }

  if (!lastDate || line.startsWith("■")) {
    fail(n, "标题格式为「■ YYYY-MM-DD 未发布」或「■ YYYY-MM-DD a.b.c」。");
  }
  if (group) {
    if (sections.size && pendingLine) fail(pendingLine, "分组下缺少更新条目。");
    if (group[1].trim() !== group[1]) fail(n, "请去掉分组名两端的空白。");
    if (sections.has(line)) fail(n, "请合并同一标题下的同名分组。");
    sections.add(line);
    pendingLine = n;
    continue;
  }
  if (!sections.size) fail(n, "请先用方括号写分组名，例如 [更新亮点]。");
  if (!line.startsWith("- ")) fail(n, "每条更新以短横线和一个空格开头。");
  const text = line.slice(2);
  const verb = verbs.find(word => text.startsWith(word));
  if (!verb) fail(n, "请用动词开头，例如“新增”“调整”“修复”“移除”。");
  if (!text.endsWith("。")) fail(n, "请用中文句号结尾。");
  if (!text.slice(verb.length, -1).trim()) fail(n, "请在动词后写出具体改动。");
  pendingLine = undefined;
  entries++;
}

if (!headers.size) fail(1, "更新日志为空。");
if (pendingLine) fail(pendingLine, "标题或分组下缺少更新条目。");
console.log(`更新日志检查通过，共 ${headers.size} 个标题、${entries} 条更新。`);
