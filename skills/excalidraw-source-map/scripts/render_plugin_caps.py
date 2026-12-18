#!/usr/bin/env python3
"""3.1「插件能加什么」能力表：产出固定 3 列的 table.cmp 片段。

为什么单独有这个脚本
--------------------
插件能力表最容易写走样成两件事：给「依据」单开第四列、把源码链接塞到表格最右边。
列一多，横向空间被占满，能力名称和依据对不上号。所以把表结构固化成脚本：

1. **固定 3 列**：能加什么（名称下面附源码链接）、怎么加、效果与边界；
2. **源码链接放在第一列名称下面**（`span.evt-src` + `a.srclink`），不单独设依据列；
3. **多项步骤 / 效果用竖排有序列表**：`how` / `effect` 传数组时自动渲染 `<ol>`，
   传字符串时按一段话渲染；
4. **只允许行内标签**：`<code>` / `<b>`，不允许 `<pre>` 或其它块级标签。

输入（JSON）：

{
  "rows": [
    {
      "name": "新工具（<code>tool</code>）",
      "basis": [
        {"href": "src/opencode/packages/core/src/tool.ts", "text": "tool.ts:72–86"},
        {"href": "src/opencode/packages/core/src/plugin/host.ts", "text": "plugin/host.ts:544–549"}
      ],
      "how": [
        "<code>ctx.tool.transform(editor =&gt; ...)</code> 进入工具表编辑器",
        "<code>editor.add</code> 新增工具"
      ],
      "effect": "插件激活时通过编辑器接口改宿主注册表，不直接改内部数据"
    }
  ]
}

字段说明：
- `rows[].name`：第一列名称，允许 `<code>` / `<b>`；
- `rows[].basis`：名称下面的源码链接数组，至少 1 条；渲染时用 ` · ` 连接；
  每项必须有 `href`（`src/opencode/…` 快照路径）与 `text`（写成 `文件:行号`）；
- `rows[].how` / `rows[].effect`：字符串或字符串数组；数组渲染为 `<ol>`；
  字符串里允许 `<code>` / `<b>`，不允许块级标签。

用法：
    python scripts/render_plugin_caps.py --in plugin_caps.json --out plugin_caps.html
    python scripts/render_plugin_caps.py --in plugin_caps.json --check     # 只校验
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

REF_RE = re.compile(
    r"[A-Za-z0-9_.][A-Za-z0-9_./-]*\.(?:ts|tsx|txt|md|json|sql|yml|yaml):\d+"
)
TAG_RE = re.compile(r"<(/?[a-zA-Z][\w-]*)(?:\s[^>]*)?>")
ALLOWED_TAGS = {"code", "b"}


def esc(s: object, quote: bool = False) -> str:
    return html.escape(str(s), quote=quote)


def check_inline(text: str, where: str, errs: list[str]) -> None:
    """行内文本只允许 <code> / <b>；出现其它标签或裸 < 就报错。"""
    for m in TAG_RE.finditer(text):
        tag = m.group(1).lstrip("/").lower()
        if tag not in ALLOWED_TAGS:
            errs.append(f"{where} 出现不允许的标签 <{m.group(1)}>：只允许 <code> / <b> 行内标签")
    stripped = TAG_RE.sub("", text)
    if "<" in stripped:
        errs.append(f"{where} 含裸 <：写成转义或放进 <code> 里")
    if REF_RE.search(stripped):
        errs.append(f"{where} 出现裸「文件:行号」：源码引用要放到 basis 链接里")


def check_text_or_list(value: object, where: str, errs: list[str]) -> None:
    if isinstance(value, str):
        text = value.strip()
        if not text:
            errs.append(f"{where} 不能为空字符串")
            return
        check_inline(text, where, errs)
    elif isinstance(value, list):
        if not value:
            errs.append(f"{where} 数组不能为空")
            return
        for j, item in enumerate(value, 1):
            if not isinstance(item, str) or not item.strip():
                errs.append(f"{where} 第 {j} 项必须是非空字符串")
                continue
            check_inline(item.strip(), f"{where} 第 {j} 项", errs)
    else:
        errs.append(f"{where} 必须是字符串或字符串数组")


def check(data: dict) -> list[str]:
    errs: list[str] = []
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        return ["缺 rows（至少要有 1 行能力）"]

    for i, row in enumerate(rows, 1):
        where = f"第 {i} 行"
        if not isinstance(row, dict):
            errs.append(f"{where} 不是对象")
            continue

        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            errs.append(f"{where} 缺 name（「能加什么」的显示名称）")
        else:
            check_inline(name.strip(), f"{where} name", errs)

        basis = row.get("basis")
        if not isinstance(basis, list) or not basis:
            errs.append(f"{where} 缺 basis（名称下面的源码链接，至少 1 条）")
        else:
            for j, item in enumerate(basis, 1):
                if not isinstance(item, dict):
                    errs.append(f"{where} basis 第 {j} 项不是对象")
                    continue
                href = str(item.get("href") or "").strip()
                text = str(item.get("text") or "").strip()
                if not href:
                    errs.append(f"{where} basis 第 {j} 项缺 href")
                elif not href.startswith("src/opencode/") or any(c in href for c in '"<>'):
                    errs.append(f"{where} basis 第 {j} 项 href 必须指向 src/opencode/… 快照文件")
                if not text:
                    errs.append(f"{where} basis 第 {j} 项缺 text")
                elif not REF_RE.search(text):
                    errs.append(
                        f"{where} basis 第 {j} 项链接文字要写「文件:行号」，现在是「{text}」"
                    )
                elif "<" in text or ">" in text:
                    errs.append(f"{where} basis 第 {j} 项 text 不要写 HTML")

        if "how" not in row:
            errs.append(f"{where} 缺 how（怎么加）")
        else:
            check_text_or_list(row.get("how"), f"{where} how", errs)
        if "effect" not in row:
            errs.append(f"{where} 缺 effect（效果与边界）")
        else:
            check_text_or_list(row.get("effect"), f"{where} effect", errs)
    return errs


def render_items(value: object) -> tuple[list[str], bool]:
    """返回渲染行；第二项表示是否需要 <ol> 包裹（数组）。"""
    if isinstance(value, list):
        lines = ["          <ol>"]
        for item in value:
            lines.append(f"            <li>{str(item).strip()}</li>")
        lines.append("          </ol>")
        return lines, True
    return [str(value).strip()], False


def render(data: dict) -> str:
    lines = [
        '  <table class="cmp wide">',
        '    <thead><tr><th>能加什么</th><th>怎么加</th><th>效果与边界</th></tr></thead>',
        '    <tbody>',
    ]
    for row in data["rows"]:
        name = str(row["name"]).strip()
        links = " · ".join(
            f'<a class="srclink" href="{esc(item["href"].strip(), quote=True)}">'
            f'{esc(item["text"].strip())}</a>'
            for item in row["basis"]
        )
        lines.append(
            f"      <tr>\n"
            f"        <td>{name}\n"
            f'          <span class="evt-src">{links}</span></td>'
        )

        how_lines, how_is_list = render_items(row["how"])
        if how_is_list:
            lines.append("        <td>")
            lines.extend(how_lines)
            lines.append("        </td>")
        else:
            lines.append(f"        <td>{how_lines[0]}</td>")

        effect_lines, effect_is_list = render_items(row["effect"])
        if effect_is_list:
            lines.append("        <td>")
            lines.extend(effect_lines)
            lines.append("        </td>")
        else:
            lines.append(f"        <td>{effect_lines[0]}</td>")
        lines.append("      </tr>")

    lines += ["    </tbody>", "  </table>"]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="渲染 3.1 插件能力表（固定 3 列）")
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
        print(f"ERR  {len(errs)} 处不符合 3.1 插件能力表规范：")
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
