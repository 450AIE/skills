#!/usr/bin/env python3
"""关键数据结构的「字段注释卡」：真源码 + 逐字段注释，产出 figure.sxf 片段。

为什么单独有这个脚本
--------------------
嵌套树（.ns）回答「谁装在谁里面」，字段表回答「可变不可变」，
但两样都没有回答读者最先卡住的那件事：**这个字段是谁写的、什么时候写、读它的人是谁。**
把结构的真实定义切出来、在每个字段上方压两行注释，读者才能从「有这么个字段」
走到「所以这里会这样」。

注释是脚本插进去的，源码行一行不动：行号仍是原文行号（注释行不推进行号计数器），
文件路径与行区间照旧可回查。JSON 里只写「哪一行、注什么」，不许手抄代码。

输入（JSON）：

{
  "name": "SessionManager",
  "src": "../../pi/packages/coding-agent/src/core/session-manager.ts",
  "file": "core/session-manager.ts",
  "start": 999,
  "end": 1013,
  "strip_indent": true,
  "skip": [[1008, 1009]],
  "caption": "十几个字段里只有一个会来回动：当前分支末端。",
  "fields": [
    {"line": 1007, "note": ["唯一的账本：只追加，不修改，也不删除。", "读它的人：投影、压缩、分叉 —— 都是从它现算"]},
    {"line": 1013, "note": ["当前分支末端。回退和分叉改的是它，不是数组本身"]}
  ]
}

注释只用中文，**一个英文单词都不许夹带**（`caption` 同样）。
源码是英文的，注释就是把那一行在说什么译成中文；字段名不用抄，
它就在注释的下一行。写「只追加，不改不删」而不是「只 push」，
写「当前分支末端」而不是「leafId 是游标」——读者读注释是为了跳过读源码，
不是为了在两种语言之间来回切。

用法：
    python scripts/render_struct.py --in struct.json --out struct.html
    python scripts/render_struct.py --in struct.json --check     # 只校验

校验项：
    1. name / src / file / start / end 必填，src 必须真能读到
    2. 字段 ≥ 5 个，行号必须落在切片区间内
    3. 每个字段至少 1 行注释，单行 ≤ 60 字（再长就换行）
    4. **注释只用中文**：出现任何英文单词就报错。源码是英文的，注释要译成中文，
       字段名不用抄（它就在注释下一行）；「只 push」写成「只追加」，
       「leafId 是游标」写成「当前分支末端是游标」。中英夹带读者得来回切一遍语言。
    5. 注释行 / 代码行 ≥ 0.35：只注三个字段、其余留白，等于没讲

产物依赖 assets/atlas.css 里的 `pre.sx .l.nt`（注释行不占行号）。样式只能从那里来，
页面里不要另起 style 块改它。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from slice_source import highlight  # noqa: E402  （着色规则与源码卡同一套）

MIN_FIELDS = 5
MIN_RATIO = 0.35
MAX_NOTE_LEN = 60
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")


def esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def indent_cols(line: str) -> int:
    """行首缩进的显示列数。源码里常见 tab，按 tab-size:4 折算，否则注释会比代码左偏。"""
    n = 0
    for ch in line:
        if ch == " ":
            n += 1
        elif ch == "\t":
            n += 4 - n % 4
        else:
            break
    return n


def load(src: Path) -> list[str]:
    return src.read_text(encoding="utf-8", errors="replace").splitlines()


DOC_ONLY = re.compile(r"^\s*(?://|/\*|\*)")


def dropped_lines(block: list[str], start: int, keep_doc: bool) -> dict[int, int]:
    """切片里「整行都是注释」的那些行，折叠成一段省略。

    源码的注解是英文的，夹在中文注释之间，读者得在两套语言里来回跳一次。
    这些行本身没有可执行语义，字段卡要讲的东西已经写在字段上方的中文注释里，
    所以默认折叠掉；`keep_doc: true` 才原样保留。
    """
    if keep_doc:
        return {}
    out: dict[int, int] = {}
    run: list[int] = []

    def flush() -> None:
        if run:
            out[run[0]] = run[-1]
            run.clear()

    for i, line in enumerate(block):
        ln = start + i
        s = line.strip()
        is_doc = bool(s) and bool(DOC_ONLY.match(line))
        if is_doc:
            run.append(ln)
        else:
            flush()
    flush()
    return out


def check(data: dict, base: Path) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    for k in ("name", "src", "file", "start", "end"):
        if not str(data.get(k) or "").strip():
            errs.append(f"缺 {k}")
    if errs:
        return errs, warns

    src = (base / str(data["src"])).resolve()
    if not src.exists():
        errs.append(f"src 指向 {src}，但文件不存在：字段卡必须切真源码")
        return errs, warns
    lines = load(src)
    start, end = int(data["start"]), int(data["end"])
    if start < 1 or end > len(lines) or start > end:
        errs.append(f"切片越界：{src.name} 共 {len(lines)} 行，请求 L{start}–L{end}")
        return errs, warns

    fields = data.get("fields") or []
    if len(fields) < MIN_FIELDS:
        errs.append(f"只注了 {len(fields)} 个字段：少于 {MIN_FIELDS} 个，读者只看到零星几行，"
                    "不像「这个结构长什么样」")
    latin = list(dict.fromkeys(LATIN_WORD.findall(str(data.get("caption") or ""))))
    if latin:
        errs.append(f"caption 夹带英文「{'、'.join(latin[:4])}」：卡下方的说明也一律中文，"
                    "要提字段就用它的中文说法")
    seen: set[int] = set()
    note_lines = 0
    for f in fields:
        ln = int(f.get("line") or 0)
        tag = f"L{ln}"
        if not ln or not (start <= ln <= end):
            errs.append(f"{tag} 不在切片区间 L{start}–L{end} 内")
            continue
        if ln in seen:
            warns.append(f"{tag} 重复注释")
        seen.add(ln)
        note = f.get("note") or []
        if isinstance(note, str):
            note = [note]
        if not note:
            errs.append(f"{tag} 没有注释：字段卡的价值全在注释，不注就别放进来")
            continue
        for one in note:
            if len(str(one)) > MAX_NOTE_LEN:
                warns.append(f"{tag} 有一行注释 {len(str(one))} 字：超过 {MAX_NOTE_LEN} 字就该换行")
            latin = list(dict.fromkeys(LATIN_WORD.findall(str(one))))
            if latin:
                errs.append(f"{tag} 注释夹带英文「{'、'.join(latin[:4])}」：注释一律中文直译，"
                            "字段名不用抄（它就在下一行），术语也要译——读者是来跳过读源码的，"
                            "不是来在两种语言之间来回切的")
            note_lines += 1
        if len(note) < 2:
            warns.append(f"{tag} 只有 1 行注释：写清「谁写 / 谁读 / 什么时候清」需要两行")

    folded: set[int] = set()
    for a, b in (data.get("skip") or []):
        folded.update(range(max(int(a), start), min(int(b), end) + 1))
    for a, b in dropped_lines(lines[start - 1:end], start,
                              bool(data.get("keep_doc", False))).items():
        folded.update(range(a, b + 1))
    code_lines = end - start + 1 - len(folded)
    if code_lines > 0 and note_lines / code_lines < MIN_RATIO:
        errs.append(
            f"注释密度 {note_lines}/{code_lines} = {note_lines / code_lines:.0%}，低于 {MIN_RATIO:.0%}："
            "字段卡就是靠注释读的，代码占了版面却没人解释，读者等于又看了一遍源码"
        )
    return errs, warns


def render(data: dict, base: Path) -> str:
    src = (base / str(data["src"])).resolve()
    lines = load(src)
    start, end = int(data["start"]), int(data["end"])
    block = lines[start - 1:end]

    if data.get("strip_indent", True):
        widths = [len(l) - len(l.lstrip()) for l in block if l.strip()]
        k = min(widths) if widths else 0
        block = [l[k:] if l.strip() else "" for l in block]

    notes: dict[int, list[str]] = {}
    for f in data.get("fields") or []:
        note = f.get("note") or []
        notes[int(f["line"])] = [note] if isinstance(note, str) else list(note)

    # 省略区间：手写 skip（折掉无关实现）+ 自动折叠的英文注解行
    docs = dropped_lines(block, start, bool(data.get("keep_doc", False)))
    raw: list[tuple[int, int, str]] = []
    for a, b in data.get("skip") or []:
        a, b = max(int(a), start), min(int(b), end)
        if a <= b:
            raw.append((a, b, "skip"))
    for a, b in docs.items():
        raw.append((a, b, "doc"))
    raw.sort()
    merged: list[list] = []
    for a, b, kind in raw:
        if merged and a <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], b)
            if merged[-1][2] != kind:
                merged[-1][2] = "mix"
        else:
            merged.append([a, b, kind])
    gaps: dict[int, tuple[int, str]] = {a: (b, k) for a, b, k in merged}

    spans: list[str] = []
    ln = start
    pending = 0          # 被折叠掉的行数，累到下一个可见行上，行号才不会错位
    had_doc = False
    while ln <= end:
        if ln in gaps:
            to, kind = gaps[ln]
            n = to - ln + 1
            if kind == "doc":
                # 源码自带的英文注解：整段不占版面，只在行号上让过去
                had_doc = True
                pending += n
                ln = to + 1
                continue
            if kind == "mix":
                had_doc = True
            tail = f"L{ln}" if n == 1 else f"L{ln}–L{to}"
            spans.append(f'<span class="l gap" style="counter-increment:ln {n}">'
                         f"// …… 省略 {n} 行（{tail}）</span>")
            ln = to + 1
            continue

        text = block[ln - start] if ln - start < len(block) else ""
        for one in notes.get(ln, []):
            pad = " " * (indent_cols(text) + 2)
            spans.append(f'<span class="l nt">{esc(pad + "// " + str(one))}</span>')
        inc = 1 + pending
        pending = 0
        attr = "" if inc == 1 else f' style="counter-increment:ln {inc}"'
        spans.append(f'<span class="l"{attr}>{highlight(text)}</span>')
        ln += 1

    name = esc(data["name"])
    file = esc(data["file"])
    rg = f"{file}:{start}" if start == end else f"{file}:{start}–{end}"
    cap = (data.get("caption") or "").strip()
    if had_doc:
        cap = (cap + " · " if cap else "") + "源码自带的英文注解已折叠，卡里的注释都是中文直译。"
    cap_html = f'\n    <figcaption>{esc(cap)}</figcaption>' if cap else ""

    return (
        '<figure class="shot sxf">\n'
        '  <div class="shot-frame">\n'
        '    <div class="shot-bar">\n'
        f'      <span class="sfn">{name}</span>\n'
        f'      <span class="rg">{rg}</span>\n'
        "    </div>\n"
        f'    <pre class="sx" style="counter-reset:ln {start - 1}">\n'
        + "\n".join(spans)
        + "\n    </pre>"
        + cap_html
        + "\n  </div>\n</figure>"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="关键数据结构的字段注释卡生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--in", dest="src", required=True, help="结构 JSON")
    ap.add_argument("--out", help="输出 HTML 片段")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args(argv)

    p = Path(a.src).resolve()
    data = json.loads(p.read_text(encoding="utf-8"))
    errs, warns = check(data, p.parent)
    for w in warns:
        print("warn  " + w)
    for e in errs:
        print("ERROR " + e)
    if errs:
        print(f"\n{len(errs)} 个错误，未生成")
        return 1

    fields = len(data.get("fields") or [])
    if a.check and not a.out:
        print(f"OK  {data['name']}：{fields} 个字段，L{data['start']}–L{data['end']}")
        return 0

    frag = render(data, p.parent)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(frag + "\n", encoding="utf-8", newline="\n")
    print(f"OK  {dst}  （{data['name']} · {fields} 个字段 · {len(frag)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
