#!/usr/bin/env python3
"""真实接口字段结构块：产出「每个字段上方一行中文注释」的 pre.code。

为什么单独有这个脚本
--------------------
讲「插件和宿主靠什么联动」时，最容易拿自己编的 `ctx = { ... }` 当接口结构，
或者只列字段名不写用途。读者既不知道这是不是 harness 真实类型，也不知道每个字段能干什么。
所以把字段结构块固化成脚本：

1. **标题必须是真实类型名**（如 `Plugin.Context`），不是假对象；
2. **每个字段独占一行**，字段名用 `.p` 高亮；
3. **每个字段上方必须有中文注释**（同缩进），用 `.c` 高亮，写清含义 / 用途；
4. 输出固定 `<pre class="code">...</pre>`，样式来自 atlas.css，不新增类名。

输入（JSON）：

{
  "title": "Plugin.Context",
  "fields": [
    {"name": "app", "comment": "应用服务实例"},
    {"name": "location", "comment": "当前项目位置：目录、工作区与项目信息"}
  ]
}

字段说明：
- `title`：结构 / 类型名，只允许标识符与 `.`（如 `Plugin.Context`）；
- `fields`：字段数组，至少 1 项；`name` 为合法标识符且不重复；
- `fields[].comment`：必填、单行、中文，不写 HTML，不写行尾注释。

用法：
    python scripts/render_fields_block.py --in fields.json --out fields.html
    python scripts/render_fields_block.py --in fields.json --check     # 只校验
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

TITLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
NAME_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def esc(s: object, quote: bool = False) -> str:
    return html.escape(str(s), quote=quote)


def check(data: dict) -> list[str]:
    errs: list[str] = []
    title = str(data.get("title") or "").strip()
    if not title:
        errs.append("缺 title（真实类型名，如 Plugin.Context）")
    elif not TITLE_RE.match(title):
        errs.append(f"title「{title}」不合法：只写真实类型名（标识符与 .），不要带空格或 HTML")

    fields = data.get("fields")
    if not isinstance(fields, list) or not fields:
        errs.append("缺 fields（至少 1 个字段）")
        return errs

    seen: set[str] = set()
    for i, field in enumerate(fields, 1):
        where = f"第 {i} 个字段"
        if not isinstance(field, dict):
            errs.append(f"{where} 不是对象")
            continue
        name = str(field.get("name") or "").strip()
        if not name:
            errs.append(f"{where} 缺 name")
        elif not NAME_RE.match(name):
            errs.append(f"{where} 字段名「{name}」不合法：只写标识符")
        elif name in seen:
            errs.append(f"{where} 字段名「{name}」重复")
        else:
            seen.add(name)

        comment = str(field.get("comment") or "").strip()
        if not comment:
            errs.append(f"{where} 缺 comment：字段上方必须有中文注释，写清含义 / 用途")
            continue
        if "\n" in comment or "\r" in comment:
            errs.append(f"{where} comment 只写一行")
        if "<" in comment or ">" in comment:
            errs.append(f"{where} comment 用纯文字写，不要写 HTML")
        if not CJK_RE.search(comment):
            errs.append(f"{where} comment 必须是中文注释：现在是「{comment}」")
    return errs


def render(data: dict) -> str:
    title = str(data["title"]).strip()
    lines = [f'<pre class="code"><span class="k">{esc(title)}</span> {{']
    for field in data["fields"]:
        name = str(field["name"]).strip()
        comment = str(field["comment"]).strip()
        lines.append(f'  <span class="c">// {esc(comment)}</span>')
        lines.append(f'  <span class="p">{esc(name)}</span>')
    lines.append("}</pre>")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="渲染真实接口字段结构块（逐字段上方注释 + 高亮）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON（title + fields）")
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
        print(f"ERR  {len(errs)} 处不符合真实接口字段块规范：")
        for e in errs:
            print(f"  - {e}")
        return 1

    n = len(data["fields"])
    if a.check:
        print(f"OK  {a.inp}  （{data['title']} · {n} 个字段）")
        return 0
    if not a.out:
        print("ERR  没给 --out（或加 --check 只校验）")
        return 1

    frag = render(data)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(frag + "\n", encoding="utf-8", newline="\n")
    print(f"OK  {dst}  （{n} 个字段 · {len(frag)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
