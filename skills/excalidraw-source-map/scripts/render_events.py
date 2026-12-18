#!/usr/bin/env python3
"""3.11「事件时机」名录表：产出固定 3 列的 table.evt-table 片段。

为什么单独有这个脚本
--------------------
事件名录最容易写走样成三件事：贴核心代码、单开「依据」列、触发时机写成内部步骤名
（如「入口准入后」「边界判空」「开流前」）。读者只想知道「什么时候触发、能改什么」，
代码和内部步骤名反而挡路。所以把表结构固化成脚本：

1. **固定 3 列**：事件 / 钩子（源码依据链接放事件名下面）、什么时候触发、作用；
2. **不展示核心代码、不单独设依据列**：`basis` 里的文件行号一律渲染成 a.srclink，
   不给写 `<pre>` / 代码块的机会；
3. **触发时机必须说人话**：校验禁用一批内部步骤黑话，提示改成
   「请求大模型前」「工具执行前」「工具执行后」「一轮对话开始时 / 结束时」这类表述。

输入（JSON）：

{
  "rows": [
    {
      "prefix": "",
      "names": ["session.tool.called"],
      "basis": [
        {"href": "src/opencode/packages/core/src/session/runner/publish-stream-event.ts",
         "text": "session/runner/publish-stream-event.ts:524"}
      ],
      "timing": "工具执行前（前置检查钩子跑完后）",
      "effect": "只通知；本地工具等它落库才开跑"
    },
    {
      "prefix": "钩子 ",
      "names": ["tool.execute.before", "after"],
      "basis": [
        {"href": "src/opencode/packages/core/src/tool.ts", "text": "tool.ts:259–260, 298"}
      ],
      "timing": "工具执行前 / 工具执行完后",
      "effect": "前：能改入参、改名、<b>能拦</b>；后：能改结果"
    }
  ]
}

`basis` 可混排链接对象和纯文字（`{"text": "；投影在"}`），但至少有一条链接；
链接文字里必须自带 `文件:行号`，纯文字里不允许出现裸 `文件:行号`。
`effect` 只允许 `<b>` / `<code>` 两种行内标签。

文字规则：
- `timing` 用大白话写清「什么时候」，禁止内部步骤名；
- 事件目录按先 Bus 事件、后插件钩子排列；钩子行 `prefix` 写 `"钩子 "`。

用法：
    python scripts/render_events.py --in events.json --out events.html
    python scripts/render_events.py --in events.json --check     # 只校验
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.*-]*$")
REF_RE = re.compile(
    r"[A-Za-z0-9_.][A-Za-z0-9_./-]*\.(?:ts|tsx|txt|md|json|sql|yml|yaml):\d+"
)
ALLOWED_EFFECT_TAG = re.compile(r"</?(?:b|code)>")


def esc(s: object, quote: bool = False) -> str:
    return html.escape(str(s), quote=quote)


def check(data: dict) -> list[str]:
    errs: list[str] = []
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        return ["缺 rows（至少要有一行事件 / 钩子）"]

    # 触发时机禁用词：出现即说明还在写内部步骤名，不是读者能懂的时间点
    banned_timing = [
        "准入后", "边界判空", "开流前", "流式结算", "中断结算", "规则求值后",
        "请求组装", "空闲返回前", "前置钩子之后", "逻辑步失败", "推理分片开始",
        "工具入参分片", "文本分片", "结算归类", "开执行窗口",
    ]
    for i, row in enumerate(rows, 1):
        where = f"第 {i} 行"
        if not isinstance(row, dict):
            errs.append(f"{where} 不是对象")
            continue

        prefix = row.get("prefix", "")
        if prefix not in ("", "钩子 "):
            errs.append(f"{where} prefix 只能是空串或 \"钩子 \"")

        names = row.get("names")
        if not isinstance(names, list) or not names:
            errs.append(f"{where} 缺 names（事件名数组）")
        else:
            for name in names:
                n = str(name).strip()
                if not NAME_RE.match(n):
                    errs.append(f"{where} 事件名「{name}」不合法：只写标识符和 . * -，不要带空格或 HTML")

        basis = row.get("basis")
        if not isinstance(basis, list) or not basis:
            errs.append(f"{where} 缺 basis（事件名下面的源码依据）")
        else:
            links = 0
            for j, item in enumerate(basis, 1):
                if not isinstance(item, dict):
                    errs.append(f"{where} basis 第 {j} 项不是对象")
                    continue
                text = str(item.get("text") or "").strip()
                href = item.get("href")
                if not text:
                    errs.append(f"{where} basis 第 {j} 项缺 text")
                    continue
                if "<" in text or ">" in text:
                    errs.append(f"{where} basis 第 {j} 项 text 不要写 HTML")
                if href is not None:
                    href = str(href).strip()
                    links += 1
                    if not href.startswith("src/opencode/") or any(c in href for c in '"<>'):
                        errs.append(f"{where} basis 第 {j} 项 href 必须指向 src/opencode/… 快照文件")
                    if not REF_RE.search(text):
                        errs.append(f"{where} basis 第 {j} 项链接文字要写「文件:行号」，现在是「{text}」")
                elif REF_RE.search(text):
                    errs.append(f"{where} basis 第 {j} 项出现裸「{text}」：文件:行号要写成带 href 的链接对象")
            if links == 0:
                errs.append(f"{where} basis 至少要有一条源码链接（名称下面必须能点回源码）")

        timing = str(row.get("timing") or "").strip()
        if not timing:
            errs.append(f"{where} 缺 timing（什么时候触发）")
        else:
            if "<" in timing or ">" in timing:
                errs.append(f"{where} timing 用纯文字写，不要写 HTML")
            hits = [w for w in banned_timing if w in timing]
            if hits:
                errs.append(
                    f"{where} timing 不是人话，出现内部步骤名：{ '、'.join(hits) }；"
                    "改成「请求大模型前 / 工具执行前 / 工具执行后 / 一轮对话开始时 / 结束时」这种说法"
                )

        effect = str(row.get("effect") or "").strip()
        if not effect:
            errs.append(f"{where} 缺 effect（作用：能改 / 能拦 / 只通知）")
        else:
            stripped = ALLOWED_EFFECT_TAG.sub("", effect)
            if "<" in stripped or ">" in stripped:
                errs.append(f"{where} effect 只允许 <b> / <code> 行内标签")
            if "evt-code" in effect:
                errs.append(f"{where} effect 不要放核心代码：3.11 不展示源码")
    return errs


def render(data: dict) -> str:
    lines = [
        '  <table class="cmp wide evt-table">',
        '    <thead><tr><th>事件 / 钩子</th><th>什么时候触发</th><th>作用</th></tr></thead>',
        '    <tbody>',
    ]
    for row in data["rows"]:
        prefix = esc(row.get("prefix", ""))
        name = " / ".join(f"<code>{esc(n.strip())}</code>" for n in row["names"])
        parts: list[str] = []
        for item in row["basis"]:
            text = str(item["text"]).strip()
            if "href" in item and item.get("href") is not None:
                parts.append(
                    f'<a class="srclink" href="{esc(item["href"], quote=True)}">{esc(text)}</a>'
                )
            else:
                parts.append(esc(text))
        basis = "".join(parts)
        timing = esc(str(row["timing"]).strip())
        effect = str(row["effect"]).strip()
        lines.append(
            f"      <tr><td>{prefix}{name}\n"
            f'        <span class="evt-src">{basis}</span></td>'
            f"<td>{timing}</td><td>{effect}</td></tr>"
        )
    lines += ["    </tbody>", "  </table>"]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="渲染 3.11 事件名录表（table.evt-table）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON（rows 数组）")
    ap.add_argument("--out", help="输出 HTML 片段路径")
    ap.add_argument("--check", action="store_true", help="只校验 JSON，不写文件")
    a = ap.parse_args()

    try:
        data = json.loads(Path(a.inp).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"ERR  读取 JSON 失败：{e}")
        return 1

    errs = check(data)
    if errs:
        print(f"ERR  {len(errs)} 处不符合 3.11 事件表规范：")
        for e in errs:
            print(f"  - {e}")
        return 1

    n = len(data["rows"])
    if a.check:
        print(f"OK  {a.inp}  （{n} 行，3 列固定）")
        return 0
    if not a.out:
        print("ERR  没给 --out（或加 --check 只校验）")
        return 1

    frag = render(data)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(frag + "\n", encoding="utf-8", newline="\n")
    print(f"OK  {dst}  （{n} 行 · {len(frag)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
