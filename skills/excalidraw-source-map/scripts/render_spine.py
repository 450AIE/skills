#!/usr/bin/env python3
"""执行链路 1.2：简化版主线代码 + 支线页签（div.spine）。

第一眼只看到主线：装配与启动 → 主循环 drain → 退出结算；`runStep` / `SessionStep.attempt` /
`advanceToStep` 这类大块只写带下划线的名字，点击（或 Ctrl + 点击 / Ctrl + 右键）在顶部新开
一个页签，显示它的完整简化代码，支线里可以继续下钻。规范见 `references/trace-spine.md`。

用法
----
    python scripts/render_spine.py --in spine.json --out spine.html
    python scripts/render_spine.py --in spine.json            # 打印到 stdout

输入 JSON
---------
    {
      "aria_label": "整体链路：主要流程与支线",     # 可省
      "main_label": "主要流程",                    # 可省
      "hint": "Ctrl + 点击 <b>带下划线的名字</b> 展开支线（Ctrl + 右键 也可以）",  # 可省，允许 <b> 等行内标签
      "main": {
        "rows": [
          {"act": "① 装配与启动：读服务 → 准入消息 → 按门铃 → 执行 fiber 起跑　　runner/llm.ts · session.ts"},
          "const bus = yield* Bus.Service",
          "// ★ hook session.prompt（见 {{promptPrepare}}）",
          {"note": "…其余服务略…"},
          {"code": "多行代码\\n用换行拆开"}
        ]
      },
      "branches": {
        "advanceToStep": {
          "title": "advanceToStep",
          "file": "packages/core/src/session/runner/llm.ts",
          "range": "L107–L239",
          "note": "advanceToStep：读边界 → Ready（或 Complete / Moved / Reloaded）",
          "rows": ["…与 main.rows 同样的写法…"]
        }
      }
    }

rows 每一项四种写法：
    "代码"           一行代码（含 \\n 会拆成多行）
    {"code": "…"}    同上，显式写法
    {"act": "…"}     阶段横幅（主线用：① 装配与启动 / ② 主循环 drain / ③ 退出结算）
    {"note": "…"}    灰色省略说明（写清省掉的是什么）
代码行（含行内注释）里写 {{id}} 或 {{id|显示文字}} 会渲染成跳转支线的下划线链接，
id 必须出现在 branches 里，否则报错退出；★ = 插件钩子（hook），◆ = 发布的事件（emit），渲染成黄色。

输出片段 = <style id="spine-style">（assets/spine.css）+ div.spine 骨架 + .spine-data JSON +
<script id="spine-js">（assets/spine.js）。直接贴进图集模板（放在 1.2 的说明段之后），不要手写 CSS / JS。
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
CSS_FILE = SKILL / "assets" / "spine.css"
JS_FILE = SKILL / "assets" / "spine.js"

DEFAULT_HINT = "Ctrl + 点击 <b>带下划线的名字</b> 展开支线（Ctrl + 右键 也可以）"
DEFAULT_ARIA = "整体链路：主要流程与支线"

KEYWORDS = {
    "const", "let", "var", "function", "return", "if", "else", "for", "while", "of", "in",
    "yield", "new", "class", "extends", "implements", "type", "interface", "export",
    "import", "from", "as", "async", "await", "true", "false", "null", "undefined", "void",
    "never", "break", "continue", "switch", "case", "default", "throw", "try", "catch",
    "finally", "typeof", "instanceof", "this", "readonly", "public", "private", "static",
    "declare", "any", "string", "number", "boolean", "unknown",
}

XREF_RE = re.compile(r"\{\{([^}]+)\}\}")


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


class SpineError(Exception):
    pass


# ── 数据规整 ────────────────────────────────────────────────────────────────
def norm_rows(raw, where: str) -> list[tuple[str, str]]:
    """把 JSON 的 rows 规整成 [(kind, text)]，kind ∈ act | note | code。"""
    if not isinstance(raw, list):
        raise SpineError(f"{where}.rows 必须是数组")
    out: list[tuple[str, str]] = []
    for i, item in enumerate(raw):
        if isinstance(item, str):
            out.extend(("code", ln) for ln in item.split("\n"))
            continue
        if not isinstance(item, dict) or len(item) != 1:
            raise SpineError(f"{where}.rows[{i}] 只能是字符串或 {{act|note|code}} 单键对象")
        (kind, val), = item.items()
        if kind not in ("act", "note", "code"):
            raise SpineError(f"{where}.rows[{i}] 不认识的行类型 {kind!r}（只支持 act / note / code）")
        if not isinstance(val, str):
            raise SpineError(f"{where}.rows[{i}].{kind} 必须是字符串")
        if kind == "code":
            out.extend(("code", ln) for ln in val.split("\n"))
        else:
            out.append((kind, val))
    return out


def check_xrefs(rows: list[tuple[str, str]], branches: dict, where: str) -> None:
    for kind, text in rows:
        if kind != "code":
            continue
        for m in XREF_RE.finditer(text):
            bid = m.group(1).split("|", 1)[0].strip()
            if bid not in branches:
                raise SpineError(f"{where}: 引用了不存在的支线 {{{{{m.group(1)}}}}}（branches 里没有 {bid!r}）")
        rest = XREF_RE.sub("", text)
        if "{{" in rest or "}}" in rest:
            raise SpineError(f"{where}: 有没配对的花括号，不会被渲染成链接：{text.strip()[:80]}")


# ── 语法着色（TS / JS 够用：注释、字符串、关键字、调用名、数字、★/◆） ──────────
def xref_html(spec: str, branches: dict) -> str:
    bid, label = (spec.split("|", 1) if "|" in spec else (spec, spec))
    bid, label = bid.strip(), label.strip()
    title = branches.get(bid, {}).get("title", bid)
    return (
        f'<a class="xref" role="button" tabindex="0" data-fn="{esc(bid)}"'
        f' title="展开支线：{esc(title)}">{esc(label)}</a>'
    )


def comment_html(text: str, branches: dict) -> str:
    """注释里也允许 {{id}} 支线引用：文字仍是注释色，引用单独成链接。"""
    out = []
    pos = 0
    for m in XREF_RE.finditer(text):
        if m.start() > pos:
            out.append('<span class="c">' + esc(text[pos:m.start()]) + "</span>")
        out.append(xref_html(m.group(1), branches))
        pos = m.end()
    if pos < len(text):
        out.append('<span class="c">' + esc(text[pos:]) + "</span>")
    return "".join(out)


def hl(line: str, branches: dict) -> str:
    out = []
    i = 0
    n = len(line)
    while i < n:
        if line.startswith("{{", i):
            j = line.find("}}", i + 2)
            if j != -1:
                out.append(xref_html(line[i + 2:j], branches))
                i = j + 2
                continue
        if line.startswith("//", i):
            out.append(comment_html(line[i:], branches))
            break
        ch = line[i]
        if ch in "\"'`":
            j = i + 1
            while j < n and line[j] != ch:
                j += 2 if line[j] == "\\" else 1
            j = min(j + 1, n)
            out.append('<span class="s">' + esc(line[i:j]) + "</span>")
            i = j
            continue
        m = re.match(r"[A-Za-z_$][\w$]*", line[i:])
        if m:
            w = m.group(0)
            j = i + len(w)
            if w in KEYWORDS:
                cls = "k"
            elif re.match(r"\s*\(", line[j:]) and w not in KEYWORDS:
                cls = "f"
            else:
                cls = None
            out.append(f'<span class="{cls}">{esc(w)}</span>' if cls else esc(w))
            i = j
            continue
        m = re.match(r"\d[\d_]*(?:\.\d+)?", line[i:])
        if m:
            out.append('<span class="n">' + m.group(0) + "</span>")
            i += len(m.group(0))
            continue
        out.append(esc(ch))
        i += 1
    return "".join(out)


def render_rows(rows: list[tuple[str, str]], branches: dict) -> str:
    out = []
    for kind, payload in rows:
        if kind == "act":
            out.append(f'<span class="l act">{esc(payload)}</span>')
        elif kind == "note":
            out.append(f'<span class="l gp">{esc(payload)}</span>')
        elif payload == "":
            out.append('<span class="l"> </span>')
        else:
            h = hl(payload, branches).replace("★", '<span class="p">★</span>').replace("◆", '<span class="p">◆</span>')
            out.append(f'<span class="l">{h}</span>')
    return "\n".join(out)


# ── 组装片段 ────────────────────────────────────────────────────────────────
def render(doc: dict, css: str, js: str, max_len: int = 118) -> tuple[str, dict]:
    if not isinstance(doc, dict):
        raise SpineError("根节点必须是对象")
    if not isinstance(doc.get("main"), dict) or "rows" not in doc["main"]:
        raise SpineError("缺少 main.rows")
    branches_raw = doc.get("branches", {})
    if not isinstance(branches_raw, dict):
        raise SpineError("branches 必须是对象：{id: {title, file, range, note, rows}}")

    branches: dict[str, dict] = {}
    for bid, b in branches_raw.items():
        if not isinstance(b, dict):
            raise SpineError(f"branches.{bid} 必须是对象")
        for req in ("title", "file", "range", "rows"):
            if req not in b:
                raise SpineError(f"branches.{bid} 缺少字段 {req}")
        branches[bid] = b

    main_rows = norm_rows(doc["main"]["rows"], "main")
    check_xrefs(main_rows, branches, "main")
    branch_rows: dict[str, list[tuple[str, str]]] = {}
    for bid, b in branches.items():
        rows = norm_rows(b["rows"], f"branches.{bid}")
        check_xrefs(rows, branches, f"branches.{bid}")
        branch_rows[bid] = rows

    # 支线数据：html = fn-head + pre（打开页签时由 spine.js 写进 .spine-pane）
    data = {}
    for bid, b in branches.items():
        head = (
            '<div class="fn-head">'
            f'<b>{esc(b["title"])}</b>'
            f'<i>{esc(b["file"])} · {esc(b["range"])}</i>'
            f'<span>{esc(b.get("note", ""))}</span>'
            "</div>"
        )
        data[bid] = {
            "title": b["title"],
            "file": b["file"],
            "range": b["range"],
            "html": head + '\n<pre class="sx spine">\n' + render_rows(branch_rows[bid], branches) + "\n</pre>",
        }

    main_label = doc.get("main_label") or "主要流程"
    aria = doc.get("aria_label") or DEFAULT_ARIA
    hint = doc.get("hint") or DEFAULT_HINT
    json_text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    body = f'''<style id="spine-style">
{css.rstrip()}
</style>
<div class="spine" data-spine>
  <div class="spine-bar" role="tablist" aria-label="{esc(aria)}">
    <button type="button" class="spine-tab main active" role="tab" aria-selected="true" data-pane="main">{esc(main_label)}</button>
    <span class="spine-hint">{hint}</span>
  </div>
  <div class="spine-body">
    <section class="spine-pane active" data-pane="main" role="tabpanel" aria-label="{esc(main_label)}">
<pre class="sx spine">
{render_rows(main_rows, branches)}
</pre>
    </section>
  </div>
  <script type="application/json" class="spine-data">{json_text}</script>
</div>
<script id="spine-js">
{js.rstrip()}
</script>
'''

    # 统计与行宽告警（只统计代码行，act / note 不算）
    stats = {"main_code": 0, "main_act": 0, "main_note": 0, "branches": {}, "long": []}
    for kind, text in main_rows:
        if kind == "code":
            stats["main_code"] += 1
            if len(text) > max_len:
                stats["long"].append(("main", len(text), text.strip()[:60]))
        else:
            stats["main_" + kind] += 1
    for bid, rows in branch_rows.items():
        code = [t for k, t in rows if k == "code"]
        stats["branches"][bid] = len(code)
        for t in code:
            if len(t) > max_len:
                stats["long"].append((bid, len(t), t.strip()[:60]))
    return body, stats


def main() -> int:
    ap = argparse.ArgumentParser(description="生成执行链路 1.2：简化版主线 + 支线页签（div.spine）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON")
    ap.add_argument("--out", dest="out", help="输出 HTML 片段；省略则打印到 stdout")
    ap.add_argument("--max-len", type=int, default=118, help="代码行宽告警阈值，默认 118")
    ap.add_argument("--css", default=str(CSS_FILE), help="spine.css 路径（默认 assets/spine.css）")
    ap.add_argument("--js", default=str(JS_FILE), help="spine.js 路径（默认 assets/spine.js）")
    args = ap.parse_args()

    try:
        doc = json.loads(Path(args.inp).read_text(encoding="utf-8"))
        css = Path(args.css).read_text(encoding="utf-8")
        js = Path(args.js).read_text(encoding="utf-8")
        frag, stats = render(doc, css, js, args.max_len)
    except (OSError, json.JSONDecodeError, SpineError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(frag, encoding="utf-8", newline="\n")
        print(f"written: {out} ({len(frag)} chars)")
    else:
        sys.stdout.buffer.write(frag.encode("utf-8"))

    print(
        f"main: {stats['main_code']} code lines / {stats['main_act']} act / {stats['main_note']} note; "
        f"branches: {len(stats['branches'])}",
        file=sys.stderr if not args.out else sys.stdout,
    )
    for bid, n in stats["branches"].items():
        print(f"  {bid:20s} {n:3d} lines", file=sys.stderr if not args.out else sys.stdout)
    if stats["long"]:
        print(f"warn: {len(stats['long'])} 行超过 {args.max_len} 字符（pre.sx 会折行，能拆则拆）：", file=sys.stderr)
        for where, n, text in stats["long"][:20]:
            print(f"  [{where}] {n}: {text}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
