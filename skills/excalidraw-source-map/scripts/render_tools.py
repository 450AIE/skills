#!/usr/bin/env python3
"""「内置工具分类及其数目」清单卡：产出默认折叠的 figure.tinv 片段（注册工具 + 模式两张卡）。

为什么单独有这个脚本
--------------------
读者判断一个 harness 的工具面，第一个问的从来不是「审批几层」，而是
**「它到底给了模型哪些工具、各几个、默认开几个」**。答不出这个数，
后面的权限、沙箱、提示词全都悬空：工具都没数清，谈哪一道关管谁？

两件事必须交给脚本：
1. **数**。每行个数 = 工具名个数，总数 = 各行之和。手写数字迟早与列表对不上，
   一改列表忘了改总数，读者一数就发现你在编。
2. **口径**。插件型 harness（dsh 这种「一切即插件」）里「内置」不是一个集合，
   而是「官方默认装配了哪些行」：默认关的行不算、按模式开的单列一行。
   口径写进卡里，而不是留在作者脑子里。

输入（JSON）：

{
  "title": "dsh 默认装配：29 个内置工具，分 13 类",
  "caption": "口径：`dsh-base` 装配（非 Windows）。29 个来自 13 行插件；按模式开启的见下表。",
  "source": "packages/bundle/base/cordis.patch.yml 的 tool-* 行 + docs/tool-catalog.md",
  "groups": [
    {"cat": "文件读写", "tools": ["read", "read_image", "write", "edit", "apply_patch"], "from": "tool-fs"},
    {"cat": "终端", "tools": ["bash"], "from": "tool-bash", "cond": "Windows 下换成 `pwsh`"}
  ],
  "descs": {
    "read": "读取文件内容，支持文本、图片和 `PDF`",
    "bash": "执行一条终端命令并返回输出"
  },
  "modes": [
    {"name": "标准（默认）", "entry": "29 个工具直接可调", "count": 29, "note": "`tool-registry-native`"},
    {"name": "`PTC`", "entry": "只有 `run_code` 一个入口", "count": 1, "note": "29 个工具折成 `tools.xxx()` 绑定"}
  ]
}

两种 harness 怎么填：
- **一切即插件**（dsh）：groups 对应官方默认装配里的 `tool-*` 插件行，`from` 写行 id；
  默认关的、靠模式开的（PTC / Team / 预设）放 `modes`，别混进默认总数。
- **内建工具集**（pi 这类）：groups 对应源码里的内置工具（按 `allToolNames` 之类常量分组），
  `from` 写源文件；默认启用集合、只读/全量预设放 `modes`。

文字规则与字段卡一致：**说明文字只用中文**；标识符、缩写、命令一律包进反引号，
脚本渲染成 <code>。`` `PTC` `` 而不是 PTC，`` `run_code` `` 而不是 run_code——
中英混排读者要来回切一次语言。

用法：
    python scripts/render_tools.py --in tools.json --out tools.html
    python scripts/render_tools.py --in tools.json --check     # 只校验

校验项：
    1. groups ≥ 3 类，工具合计 ≥ 5 个（只有一类两三个，不成其为「分类」）
    2. 工具名必须匹配 ^[a-z][a-z0-9_]*$，全文不得重名（重名会把总数算大）
    3. descs 必须给每个工具一句中文说明，且不得夹带未包反引号的英文单词
    4. 分类名必须含中文；caption / cond / note / entry 去掉反引号后不得出现英文单词
    5. modes 里 count 是可选的：写了必须是非负整数；所有模式都有 count 才显示「入口数」列
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

MIN_GROUPS = 3
MIN_TOOLS = 5
TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
FROM_OK = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./@:\-]*(\s*[·+]\s*[A-Za-z0-9_][A-Za-z0-9_./@:\-]*)*$")
CJK = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD = re.compile(r"[A-Za-z]{2,}")
TICK = re.compile(r"`([^`]+)`")


def esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def inline(s: str) -> str:
    """反引号包起来的走 <code>，其余按普通文本转义。"""
    out: list[str] = []
    pos = 0
    for m in TICK.finditer(s):
        out.append(esc(s[pos:m.start()]))
        out.append(f"<code>{esc(m.group(1))}</code>")
        pos = m.end()
    out.append(esc(s[pos:]))
    return "".join(out)


def plain(s: str) -> str:
    """去掉反引号片段后的纯文字，用来查「夹带英文」。"""
    return TICK.sub("", str(s))


def check(data: dict) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []

    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        return ["缺 groups（至少三类工具）"], warns

    seen: dict[str, str] = {}
    seen_cat: set[str] = set()
    total = 0
    for i, g in enumerate(groups, 1):
        cat = str(g.get("cat") or "").strip()
        tools = g.get("tools")
        frm = str(g.get("from") or "").strip()
        if not cat:
            errs.append(f"第 {i} 行缺 cat（分类名）")
        elif not CJK.search(cat):
            errs.append(f"第 {i} 行分类名「{cat}」没有中文：分类名用中文，标识符放反引号里")
        elif cat in seen_cat:
            errs.append(f"第 {i} 行分类名「{cat}」重复")
        seen_cat.add(cat)
        if not isinstance(tools, list) or not tools:
            errs.append(f"第 {i} 行（{cat or '?'}）没有 tools")
            continue
        if not frm:
            errs.append(f"第 {i} 行（{cat}）缺 from：读者要知道这组工具是哪一行插件 / 哪个文件注册的")
        elif not FROM_OK.match(frm):
            errs.append(f"第 {i} 行 from「{frm}」不像行 id / 路径：只写标识符，不要夹解释")
        for t in tools:
            if not isinstance(t, str) or not TOOL_NAME.match(t):
                errs.append(f"第 {i} 行工具名「{t}」不像工具名（小写字母开头，只含小写字母/数字/下划线）")
                continue
            if t in seen:
                errs.append(f"工具 {t} 同时出现在「{seen[t]}」和「{cat}」：重名会把总数算大")
            seen[t] = cat
        total += len(tools)
        cond = str(g.get("cond") or "").strip()
        if cond and LATIN_WORD.search(plain(cond)):
            errs.append(f"第 {i} 行 cond 夹带英文「{LATIN_WORD.search(plain(cond)).group(0)}」："
                        "标识符包进反引号，其余写中文")

    if len(groups) < MIN_GROUPS:
        errs.append(f"只分了 {len(groups)} 类，至少 {MIN_GROUPS} 类：一类两三个工具不算「分类」")
    if total < MIN_TOOLS:
        errs.append(f"工具合计只有 {total} 个，至少 {MIN_TOOLS} 个：太少的清单说明还没数全")

    descs = data.get("descs")
    if not isinstance(descs, dict) or not descs:
        errs.append("缺 descs：每个工具都要有一句中文说明（工具名 → 一句话）")
        descs = {}
    else:
        for name in descs:
            if name not in seen:
                errs.append(f"descs 里的「{name}」不在任何分类的工具清单里")
        for tool in seen:
            d = str(descs.get(tool) or "").strip()
            if not d:
                errs.append(f"工具 {tool} 缺说明：请在 descs 里给每个工具补一句中文解释")
                continue
            if not CJK.search(d):
                errs.append(f"工具 {tool} 的说明没有中文：「{d}」")
            m = LATIN_WORD.search(plain(d))
            if m:
                errs.append(f"工具 {tool} 的说明夹带英文「{m.group(0)}」：标识符包进反引号，其余写中文")

    if not str(data.get("title") or "").strip():
        errs.append("缺 title（卡片标题直接写「N 个工具，分 M 类」）")
    # title / caption 是讲解文字，按字段卡同一把尺子：要么中文，要么反引号里的代码
    for k in ("title", "caption", "modes_title", "modes_caption"):
        v = str(data.get(k) or "").strip()
        m = LATIN_WORD.search(plain(v))
        if v and m:
            errs.append(f"{k} 夹带英文「{m.group(0)}」：标识符包进反引号，其余写中文")

    modes = data.get("modes") or []
    if not isinstance(modes, list):
        errs.append("modes 必须是数组")
        modes = []
    for i, m in enumerate(modes, 1):
        if not str(m.get("name") or "").strip():
            errs.append(f"modes 第 {i} 行缺 name")
        if "count" in m and (not isinstance(m.get("count"), int) or m.get("count") < 0):
            errs.append(f"modes 第 {i} 行 count 若填写必须是非负整数")
        for k in ("name", "entry", "note"):
            v = str(m.get(k) or "").strip()
            if v and LATIN_WORD.search(plain(v)):
                errs.append(f"modes 第 {i} 行 {k} 夹带英文「{LATIN_WORD.search(plain(v)).group(0)}」："
                            "标识符包进反引号")

    return errs, warns


def render(data: dict) -> str:
    groups = data["groups"]
    descs = data.get("descs") or {}
    modes = data.get("modes") or []
    total = sum(len(g["tools"]) for g in groups)

    rows: list[str] = []
    for g in groups:
        cond = str(g.get("cond") or "").strip()
        cond_html = f'<span class="tinv-cond">{inline(cond)}</span>' if cond else ""
        for j, t in enumerate(g["tools"]):
            desc = inline(str(descs.get(t) or "").strip())
            if j == 0:
                rows.append(
                    f'      <tr><td class="tinv-cat" rowspan="{len(g["tools"])}">'
                    f'{inline(g["cat"])}<span class="tinv-cnt">{len(g["tools"])} 个</span>{cond_html}</td>'
                    f'<td class="tinv-tool"><code>{esc(t)}</code></td><td class="tinv-desc">{desc}</td></tr>'
                )
            else:
                rows.append(
                    f'      <tr><td class="tinv-tool"><code>{esc(t)}</code></td>'
                    f'<td class="tinv-desc">{desc}</td></tr>'
                )

    cap = str(data.get("caption") or "").strip()
    cap_html = f'\n      <p class="tinv-cap">{inline(cap)}</p>' if cap else ""
    src = str(data.get("source") or "").strip()
    src_html = (f'\n      <p class="tinv-foot">来源：<code>{esc(src)}</code></p>'
                if src else "")

    mode_html = ""
    if modes:
        has_count = all(isinstance(m.get("count"), int) for m in modes)
        if has_count:
            mhead = ('<tr><th>模式</th><th>模型直接看到</th><th class="n">入口数</th>'
                     '<th>怎么来的</th></tr>')
            mrows = "\n".join(
                f'        <tr><td>{inline(m["name"])}</td><td>{inline(m.get("entry") or "")}</td>'
                f'<td class="n">{int(m["count"])}</td><td>{inline(m.get("note") or "")}</td></tr>'
                for m in modes
            )
        else:
            mhead = '<tr><th>模式</th><th>模型直接看到</th><th>怎么来的</th></tr>'
            mrows = "\n".join(
                f'        <tr><td>{inline(m["name"])}</td><td>{inline(m.get("entry") or "")}</td>'
                f'<td>{inline(m.get("note") or "")}</td></tr>'
                for m in modes
            )
        mcap = str(data.get("modes_caption") or "").strip()
        mcap_html = f'\n      <p class="tinv-cap">{inline(mcap)}</p>' if mcap else ""
        mt = str(data.get("modes_title") or "模式").strip()
        mode_html = (
            '\n  <details class="tinv-fold">\n'
            f'    <summary><b>{inline(mt)}</b><i class="tag">{len(modes)} 种</i></summary>\n'
            '    <div class="tinv-body">' + mcap_html + '\n'
            '      <table class="cmp tinv-m">\n'
            f'        <thead>{mhead}</thead>\n'
            '        <tbody>\n' + mrows + '\n        </tbody>\n'
            '      </table>\n'
            '    </div>\n'
            '  </details>'
        )

    return (
        f'<figure class="tinv" data-total="{total}">\n'
        '  <details class="tinv-fold">\n'
        f'    <summary><b>{inline(data["title"])}</b>'
        f'<i class="tag">{total} 个 · {len(groups)} 类</i>'
        '<span class="tinv-sum">按分类列出每个工具和一句说明</span></summary>\n'
        '    <div class="tinv-body">' + cap_html + '\n'
        '      <table class="cmp tinv-t">\n'
        '        <thead><tr><th>分类</th><th>工具</th><th>一句话说明</th></tr></thead>\n'
        '        <tbody>\n' + "\n".join(rows) + '\n        </tbody>\n'
        f'        <tfoot><tr><td>合计</td><td>{total} 个工具 · {len(groups)} 类</td>'
        '<td>逐行相加，不手写</td></tr></tfoot>\n'
        '      </table>' + src_html + '\n'
        '    </div>\n'
        '  </details>'
        + mode_html
        + '\n</figure>'
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="内置工具分类及其数目的清单卡生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--in", dest="src", required=True, help="工具清单 JSON")
    ap.add_argument("--out", help="输出 HTML 片段")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args(argv)

    p = Path(a.src).resolve()
    data = json.loads(p.read_text(encoding="utf-8"))
    errs, warns = check(data)
    for w in warns:
        print("warn  " + w)
    for e in errs:
        print("ERROR " + e)
    if errs:
        print(f"\n{len(errs)} 个错误，未生成")
        return 1

    groups = data["groups"]
    total = sum(len(g["tools"]) for g in groups)
    if a.check and not a.out:
        print(f"OK  {data['title']}：{len(groups)} 类 / {total} 个工具"
              + (f" / {len(data.get('modes') or [])} 种模式" if data.get("modes") else ""))
        return 0

    frag = render(data)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(frag + "\n", encoding="utf-8", newline="\n")
    print(f"OK  {dst}  （{len(groups)} 类 · {total} 个工具 · {len(frag)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
