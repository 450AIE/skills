#!/usr/bin/env python3
"""左选右看查看器（div.explorer）：左侧按组选条目，右侧看事实 / 结构 / 提示词块 / 出处。

信息量密集的「多组线索 + 细节」不要再上下堆卡片。`div.explorer` 用亮色双栏：
* 左栏 266px 分组目录可独立滚动；每条是一个 `<button class="ex-item" data-node>`，选中项按组着色。
* 右栏是详情：`k`（源码位置 / 归属）→ `h` 标题 → `sum` 一句话结论 → 可选场景说明 →
  `warn` 注意框 → `rows` 字段表 → `code` 结构代码块 → `ol` 竖排有序清单 →
  `blocks` 提示词块（`[[n]]` 槽位渲染成黄色高亮 + 上标编号，紧跟同编号的说明列表）→ `srcs` 出处链接。
* 可选顶部场景按钮（`scenes`）：点一下选中目标条目，并在摘要后插一条 `ex-trig` 场景说明。
* 组件高度随右栏内容增长（min-height:500px），≤760px 变上下单栏。

两个典型用法（见 `references/explorer.md`）：
1. 类型 → 细分来源的拼装图：`groups` 按通道 / role 分组，`items` 每条给字段表 + 结构代码块 + 出处；
   `scenes` 写「发生什么 → 往哪条加什么」。
2. 逐节提示词查看器：`groups` 一组按顺序列 12 节，`items` 每节给出现条件 / 内容来源 / 变化时 +
   `blocks`（`tpl` 放提示词原文或中文译文，`slots` 放运行时填入的示例值，`notes` 逐个说明来源）。

用法
----
    python scripts/render_explorer.py --in explorer.json --out explorer.html
    python scripts/render_explorer.py --in explorer.json          # 打印到 stdout

输入 JSON
---------
    {
      "aria_label": "3.4 提示词：模型收到哪几类",        # 可省
      "intro": {                                       # 可省；给了就作为左栏第一项并默认选中
        "id": "_intro", "label": "总览 · 怎么读", "sub": "一句副标题",
        "k": "…", "h": "总览标题", "sum": "…", "rows": [["包含", "…"]], "src": [["x.ts", "src/x.ts", "1–9"]]
      },
      "groups": [
        {"tone": "sys", "label": "请求 system 字段 · 不存历史", "items": [
          {"id": "guide", "label": "① 工具指引", "sub": "system[0] · 每轮现算"},
          {"id": "instr", "label": "② 指令快照", "sub": "system[1] · 条件满足才带"}
        ]}
      ],
      "items": {
        "guide": {
          "k": "请求顶层 system 字段 · system[0]",
          "h": "① 工具指引",
          "sum": "一句话结论（允许 <code> / <b> 等行内标签）",
          "warn": "可选注意框（允许行内标签）",
          "rows": [["包含", "…"], ["何时产生", "…"], ["位置", "…"]],
          "code_title": "模型请求里的结构",             # 可省，默认「数据结构」
          "code": "{\n  \"system\": [\n    // 行尾注释染绿（只认字符串外的 //）\n    { \"text\": \"…\" }\n  ]\n}",
          "ol": [["CodeModeInstructions", "代码模式工具目录"], ["mcp", "MCP 说明"]],
          "blocks": [
            {
              "title": "渲染出的提示词",                # 可省，默认「提示词」
              "cap": "initial（catalog 非空）",         # 可省，标题条右侧的小字
              "tpl": "# 标题\n- [[1]] // [[2]]",       # 必填；槽位写 [[n]]，其余原样转义
              "slots": {"1": "签名示例：运行时填进来的值", "2": "描述第一行"},
              "notes": [[1, "来自哪里（允许 <code> 等行内标签）"], [2, "…"]]
            }
          ],
          "src": [["codemode/instructions.ts", "src/…/codemode/instructions.ts", "8–28"]]
        }
      },
      "scenes": [
        {"id": "send", "label": "用户发消息", "target": "user",
         "say": "用户发送 → 准入 → 落成 <code>type:\"user\"</code> 消息"}
      ],
      "scenes_label": "发生什么 →",                     # 可省
      "foot": "<b>插件改写点</b>：…"                    # 可省，允许行内标签
    }

字段规则（脚本会校验，不合法直接报错退出）
------------------------------------------
* `groups` 非空；组内每条必须有 `id / label / sub`，`id` 必须在 `items` 里有且只能出现一次；
  `items` 里不许有没列进任何组的孤儿条目。`tone` 可选：sys / user / asst / tool / msgsys / tools / info / off。
* 每个条目必须有 `h`（标题）与 `sum`（一句话）；`k / warn / code / ol / blocks / src` 可选。
* `blocks[].tpl` 直接用真实提示词的形状（不要提前 HTML 转义）；`[[n]]` 每个编号都要在 `slots` 里有值，
  且 `slots` 里每个编号都必须被用到；`notes` 的编号必须与 `slots` 完全一一对应（有槽位就必须有说明）。
  渲染后是 `<span class="ex-slot">值<sup>n</sup></span>`，紧跟 `<ol class="ex-notes">` 编号说明。
* `scenes[].target` 必须是已列出的条目；`id` 不重复。`src` 每条是 `[显示名, 链接, 行区间]` 三元组。
* 允许行内 HTML 的字段：`sum / warn / rows 的值与键 / ol / notes / foot / scenes[].say / src 由脚本拼`；
  纯文本转义：`label / sub / k / h / title / cap / tpl / slots 值 / code`。
* 提示词若面向中文读者，把固定散文译成中文，XML 标签、变量名、函数名、工具签名保持原样（见 explorer.md）。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
CSS_FILE = SKILL / "assets" / "explorer.css"
JS_FILE = SKILL / "assets" / "explorer.js"

TOKEN_RE = re.compile(r"\[\[(\d+)\]\]")


class ExplorerError(Exception):
    pass


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def render_code(src: str) -> str:
    """转义代码并把字符串外的 // 到行尾包成绿色注释 span（不解析 [[n]]）。"""
    out = []
    for line in str(src).strip("\n").splitlines():
        quote = None
        cut = -1
        i = 0
        while i < len(line):
            ch = line[i]
            if quote:
                if ch == "\\":
                    i += 2
                    continue
                if ch == quote:
                    quote = None
            elif ch in "\"'`":
                quote = ch
            elif ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                cut = i
                break
            i += 1
        if cut >= 0:
            out.append(esc(line[:cut]) + '<span class="c">' + esc(line[cut:]) + "</span>")
        else:
            out.append(esc(line))
    return "\n".join(out)


def norm_slots(raw, where: str) -> dict[str, str]:
    if raw is None:
        return {}
    if isinstance(raw, list):
        raw = {str(i + 1): v for i, v in enumerate(raw)}
    if not isinstance(raw, dict):
        raise ExplorerError(f"{where}.slots 必须是对象（编号 → 示例值）或数组")
    out = {}
    for k, v in raw.items():
        ks = str(k)
        if not ks.isdigit():
            raise ExplorerError(f"{where}.slots 的编号 {k!r} 不是数字：槽位统一写 [[1]]、[[2]]…")
        if isinstance(v, (dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        out[ks] = str(v)
    return out


def render_block(block, where: str, stats: dict) -> str:
    if not isinstance(block, dict):
        raise ExplorerError(f"{where} 必须是对象")
    tpl = block.get("tpl")
    if not isinstance(tpl, str) or not tpl.strip():
        raise ExplorerError(f"{where}.tpl 必须是非空字符串（提示词模板，槽位写 [[n]]）")
    slots = norm_slots(block.get("slots"), where)
    notes = block.get("notes") or []
    if not isinstance(notes, list):
        raise ExplorerError(f"{where}.notes 必须是数组：[[编号, 说明], …]")
    note_map: dict[str, str] = {}
    for i, pair in enumerate(notes):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ExplorerError(f"{where}.notes[{i}] 必须是 [编号, 说明]")
        n, text = str(pair[0]), pair[1]
        if n in note_map:
            raise ExplorerError(f"{where}.notes 编号 {n} 重复")
        if n not in slots:
            raise ExplorerError(f"{where}.notes 编号 {n} 在 slots 里没有对应槽位")
        note_map[n] = text

    raw_tpl = tpl.strip("\n")
    escaped = esc(raw_tpl)
    # 未配对的 [[ 或 ]]（不是 [[数字]]）说明模板写错了
    leftover = TOKEN_RE.sub("", raw_tpl)
    if "[[" in leftover or "]]" in leftover:
        raise ExplorerError(f"{where}.tpl 里有没写成 [[数字]] 的方括号：{raw_tpl[:80]!r}")

    used: set[str] = set()

    def rep(m):
        n = m.group(1)
        if n not in slots:
            raise ExplorerError(f"{where}.tpl 里的 [[{n}]] 在 slots 里没有对应示例值")
        used.add(n)
        return f'<span class="ex-slot">{esc(slots[n])}<sup>{n}</sup></span>'

    body = TOKEN_RE.sub(rep, escaped)
    unused = sorted(set(slots) - used, key=int)
    if unused:
        raise ExplorerError(f"{where}.slots 里 [{', '.join(unused)}] 没在 tpl 里出现（多写了示例值）")
    if slots and not note_map:
        raise ExplorerError(f"{where} 有槽位但没有 notes：每个黄色槽位都要有同编号的说明")
    if note_map and set(note_map) != set(slots):
        missing = sorted(set(slots) - set(note_map), key=int)
        raise ExplorerError(f"{where}.notes 缺编号 [{', '.join(missing)}] 的说明：槽位与说明必须一一对应")

    title = block.get("title") or "提示词"
    cap = block.get("cap") or ""
    out = [f'<div class="ex-cap"><b>{esc(title)}</b>' + (f"<span>{esc(cap)}</span>" if cap else "") + "</div>"]
    out.append(f'<pre class="code ex-prompt">{body}</pre>')
    if note_map:
        lis = "".join(
            f'<li><b>{esc(n)}</b><span>{note_map[n]}</span></li>'
            for n in sorted(note_map, key=int)
        )
        out.append(f'<ol class="ex-notes">{lis}</ol>')
    stats["blocks"] += 1
    stats["slots"] += len(slots)
    return "".join(out)


def render_src(raw, where: str) -> str:
    if not raw:
        return ""
    if not isinstance(raw, list):
        raise ExplorerError(f"{where}.src 必须是数组：[[显示名, 链接, 行区间], …]")
    links = []
    for i, item in enumerate(raw):
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ExplorerError(f"{where}.src[{i}] 必须是 [显示名, 链接, 行区间] 三元组")
        label, href, loc = item
        links.append(
            f'<a href="{esc(href)}" target="_blank" rel="noopener">'
            f"<code>{esc(label)}:{esc(loc)}</code></a>"
        )
    return '<div class="ex-srcs"><span class="lb">出处</span>' + "　".join(links) + "</div>"


def render_item(item, where: str, stats: dict) -> str:
    if not isinstance(item, dict):
        raise ExplorerError(f"{where} 必须是对象")
    for req in ("h", "sum"):
        if not isinstance(item.get(req), str) or not item[req].strip():
            raise ExplorerError(f"{where}.{req} 不能为空")
    parts = []
    if item.get("k"):
        parts.append(f'<div class="ex-k">{item["k"]}</div>')
    parts.append(f'<h4>{item["h"]}</h4>')
    parts.append(f'<p class="ex-sum">{item["sum"]}</p>')
    if item.get("warn"):
        parts.append(f'<div class="ex-warn">{item["warn"]}</div>')

    rows = item.get("rows") or []
    if not isinstance(rows, list):
        raise ExplorerError(f"{where}.rows 必须是数组：[[字段, 说明], …]")
    if rows:
        cells = []
        for i, r in enumerate(rows):
            if not isinstance(r, (list, tuple)) or len(r) != 2:
                raise ExplorerError(f"{where}.rows[{i}] 必须是 [字段, 说明] 两格")
            cells.append(f"<dt>{r[0]}</dt><dd>{r[1]}</dd>")
        parts.append("<dl>" + "".join(cells) + "</dl>")

    code = item.get("code")
    if code is not None and str(code).strip():
        title = item.get("code_title") or "数据结构"
        parts.append(f'<div class="ex-cap"><b>{esc(title)}</b></div><pre class="code">{render_code(code)}</pre>')

    ol = item.get("ol") or []
    if not isinstance(ol, list):
        raise ExplorerError(f"{where}.ol 必须是数组：[[名称, 说明], …]")
    if ol:
        lis = []
        for i, o in enumerate(ol):
            if not isinstance(o, (list, tuple)) or len(o) not in (1, 2):
                raise ExplorerError(f"{where}.ol[{i}] 必须是 [名称, 说明]")
            desc = f'<span> — {o[1]}</span>' if len(o) == 2 and o[1] else ""
            lis.append(f'<li><b>{i + 1}</b><em>{o[0]}</em>{desc}</li>')
        parts.append('<ol class="ex-ol">' + "".join(lis) + "</ol>")

    blocks = item.get("blocks") or []
    if not isinstance(blocks, list):
        raise ExplorerError(f"{where}.blocks 必须是数组")
    for i, b in enumerate(blocks):
        parts.append(render_block(b, f"{where}.blocks[{i}]", stats))

    parts.append(render_src(item.get("src"), where))
    return "".join(p for p in parts if p)


def render(doc, css: str, js: str) -> tuple[str, dict]:
    if not isinstance(doc, dict):
        raise ExplorerError("根节点必须是对象")
    groups_raw = doc.get("groups")
    if not isinstance(groups_raw, list) or not groups_raw:
        raise ExplorerError("groups 必须是非空数组")
    items_raw = doc.get("items")
    if not isinstance(items_raw, dict) or not items_raw:
        raise ExplorerError("items 必须是非空对象：{id: 条目详情}")

    stats = {"groups": 0, "items": 0, "scenes": 0, "blocks": 0, "slots": 0}
    nodes: dict[str, str] = {}
    listed: set[str] = set()
    side_parts: list[str] = []
    default = None

    intro = doc.get("intro")
    if intro is not None:
        if not isinstance(intro, dict):
            raise ExplorerError("intro 必须是对象")
        intro_id = str(intro.get("id") or "_intro")
        if intro_id in items_raw or intro_id in nodes:
            raise ExplorerError(f"intro.id={intro_id!r} 与已有条目 id 冲突")
        for req in ("label", "sub"):
            if not isinstance(intro.get(req), str) or not intro[req].strip():
                raise ExplorerError(f"intro.{req} 不能为空")
        nodes[intro_id] = render_item(intro, "intro", stats)
        side_parts.append(
            '<div class="ex-grp g-intro">'
            f'<button class="ex-item" type="button" data-node="{esc(intro_id)}" aria-pressed="false">'
            f'<b>{esc(intro["label"])}</b><span>{esc(intro["sub"])}</span></button></div>'
        )
        default = intro_id
        stats["items"] += 1

    for gi, g in enumerate(groups_raw):
        if not isinstance(g, dict):
            raise ExplorerError(f"groups[{gi}] 必须是对象")
        glabel = g.get("label")
        if not isinstance(glabel, str) or not glabel.strip():
            raise ExplorerError(f"groups[{gi}].label 不能为空")
        gitems = g.get("items")
        if not isinstance(gitems, list) or not gitems:
            raise ExplorerError(f"groups[{gi}].items 必须是非空数组")
        tone = g.get("tone") or ""
        cls = "ex-grp" + (f" g-{tone}" if tone else "")
        buttons = []
        for ii, it in enumerate(gitems):
            where = f"groups[{gi}].items[{ii}]"
            if not isinstance(it, dict):
                raise ExplorerError(f"{where} 必须是对象")
            for req in ("id", "label", "sub"):
                if not isinstance(it.get(req), str) or not it[req].strip():
                    raise ExplorerError(f"{where}.{req} 不能为空")
            iid = it["id"]
            if iid in listed:
                raise ExplorerError(f"{where}: 条目 id {iid!r} 在左侧重复出现")
            if iid not in items_raw:
                raise ExplorerError(f"{where}: items 里没有 {iid!r} 的详情")
            listed.add(iid)
            buttons.append(
                f'<button class="ex-item" type="button" data-node="{esc(iid)}" aria-pressed="false">'
                f'<b>{esc(it["label"])}</b><span>{esc(it["sub"])}</span></button>'
            )
        side_parts.append(
            f'<div class="{cls}"><div class="ex-group"><i></i>{esc(glabel)}</div>' + "".join(buttons) + "</div>"
        )
        stats["groups"] += 1
        if default is None:
            default = gitems[0]["id"]

    orphans = [k for k in items_raw if k not in listed]
    if orphans:
        raise ExplorerError(
            "items 里有没有列进任何 group 的条目：" + "、".join(orphans) + "（不会被渲染，删掉或补进 groups）"
        )
    for iid in listed:
        nodes[iid] = render_item(items_raw[iid], f"items.{iid}", stats)
    stats["items"] += len(listed)

    # 场景：target 必须已列出；say 里允许行内 HTML
    scenes_raw = doc.get("scenes") or []
    if not isinstance(scenes_raw, list):
        raise ExplorerError("scenes 必须是数组")
    scenes_html = ""
    scenes_data: dict[str, dict] = {}
    if scenes_raw:
        chips = []
        for si, sc in enumerate(scenes_raw):
            where = f"scenes[{si}]"
            if not isinstance(sc, dict):
                raise ExplorerError(f"{where} 必须是对象")
            for req in ("id", "label", "target"):
                if not isinstance(sc.get(req), str) or not sc[req].strip():
                    raise ExplorerError(f"{where}.{req} 不能为空")
            sid, label, target = sc["id"], sc["label"], sc["target"]
            if sid in scenes_data:
                raise ExplorerError(f"{where}: 场景 id {sid!r} 重复")
            if target not in nodes:
                raise ExplorerError(f"{where}.target={target!r} 不是左侧已列出的条目")
            say = sc.get("say") or ""
            scenes_data[sid] = {
                "target": target,
                "say": f"<b>场景</b>：{esc(label)}" + (f" — {say}" if say else ""),
            }
            chips.append(
                f'<button class="ex-scene" type="button" data-scene="{esc(sid)}" aria-pressed="false">{esc(label)}</button>'
            )
        slabel = doc.get("scenes_label") or "发生什么 →"
        scenes_html = (
            '<div class="ex-scenes"><span class="lb">' + esc(slabel) + "</span>" + "".join(chips) + "</div>"
        )
        stats["scenes"] = len(scenes_data)

    payload = {"default": default, "nodes": {k: {"html": v} for k, v in nodes.items()}, "scenes": scenes_data}
    json_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    aria = doc.get("aria_label") or "左选右看查看器"
    foot = doc.get("foot") or ""
    foot_html = f'<div class="ex-foot">{foot}</div>' if foot else ""
    if not css.strip() or not js.strip():
        raise ExplorerError("explorer.css / explorer.js 为空：检查 assets 路径")

    side_html = "\n    ".join(side_parts)
    out = f'''<style id="explorer-style">
{css.rstrip()}
</style>
<div class="explorer" data-explorer aria-label="{esc(aria)}">
  <div class="ex-side"><div class="ex-side-in">
    {side_html}
  </div></div>
  <div class="ex-main">
    {scenes_html}
    <div class="ex-detail" aria-live="polite"></div>
    {foot_html}
  </div>
  <script type="application/json" class="ex-data">{json_text}</script>
</div>
<script id="explorer-js">
{js.rstrip()}
</script>
'''
    return out, stats


def main() -> int:
    ap = argparse.ArgumentParser(description="生成左选右看查看器（div.explorer）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON")
    ap.add_argument("--out", dest="out", help="输出 HTML 片段；省略打印到 stdout")
    ap.add_argument("--css", default=str(CSS_FILE), help="explorer.css 路径（默认 assets/explorer.css）")
    ap.add_argument("--js", default=str(JS_FILE), help="explorer.js 路径（默认 assets/explorer.js）")
    args = ap.parse_args()

    try:
        doc = json.loads(Path(args.inp).read_text(encoding="utf-8"))
        css = Path(args.css).read_text(encoding="utf-8")
        js = Path(args.js).read_text(encoding="utf-8")
        frag, stats = render(doc, css, js)
    except (OSError, json.JSONDecodeError, ExplorerError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(frag, encoding="utf-8", newline="\n")
        print(
            f"written: {out} ({len(frag)} chars); groups {stats['groups']} / items {stats['items']} / "
            f"scenes {stats['scenes']} / prompt blocks {stats['blocks']} / slots {stats['slots']}"
        )
    else:
        sys.stdout.buffer.write(frag.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
