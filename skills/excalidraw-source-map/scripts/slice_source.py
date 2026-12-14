#!/usr/bin/env python3
"""按真实行号切片源码，直接产出可粘贴的 <pre class="sx"> 片段。

设计目标：**代码块不许手抄**。这个脚本从原文件读行、转义、着色、编行号，
产出的 HTML 与源文件逐行对齐，读者的「L879–L905」徽标点开就能对上原文。

用法
----
    # 只要代码体（pre 部分）
    python slice_source.py packages/core/session/src/index.ts --start 879 --end 905

    # 带窗口条、高亮 884/886、把 890-895 折成一行省略
    python slice_source.py session/src/index.ts --start 879 --end 905 \
        --hl 884,886 --gaps 890-895 --bar \
        --label packages/core/session/src/index.ts

    # 只高亮某几行、去掉公共缩进、把整块当成「删除区」
    python slice_source.py a.ts --start 40 --end 52 --cut 41-52 --strip-indent

    # 列出这一片里所有注释行，产出待译的 JSON 骨架（填完再 --zh 传回去）
    python slice_source.py a.ts --start 186 --end 196 --list-comments

    # 把源码里的英文注释换成中文（行号、代码、缩进全部不动）
    python slice_source.py a.ts --start 186 --end 196 --zh zh.json --bar

约定
----
起始行号靠 `style="counter-reset:ln {start-1}"` 交给 CSS 计数器，不在行里写数字；
所以**改一行代码就必须重跑脚本**，不要手工改产出的行号。

注释一律中文：`--list-comments` 列出切片里的注释行（行号 + 英文原文），
照着填一份 `{"191": "内层循环：处理工具调用和插话消息"}`，再用 `--zh` 传回去。
代码行原样保留（标识符、关键字是证据），只把 `//` 后面的散文换掉；
行号与缩进完全不变，`文件:行` 照样能回查。

退出码：0 正常；1 参数/文件错误；2 切片后有超长行（仅在 --strict 时）。
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

# 着色只覆盖读源码真正会看的几类，不追求完整语法
KEYWORDS = {
    # JS / TS
    "const", "let", "var", "function", "return", "if", "else", "for", "while",
    "do", "switch", "case", "break", "continue", "new", "class", "extends",
    "super", "this", "async", "await", "try", "catch", "finally", "throw",
    "typeof", "instanceof", "in", "of", "delete", "void", "yield", "import",
    "export", "from", "default", "as", "interface", "type", "enum", "implements",
    "public", "private", "protected", "readonly", "static", "declare", "namespace",
    "true", "false", "null", "undefined", "satisfies", "keyof", "infer", "is",
    # Go / Rust / Python 常见
    "func", "struct", "impl", "match", "mut", "pub", "fn", "def", "elif", "None",
    "True", "False", "self", "lambda", "pass", "raise", "with",
}

WORD_RE = re.compile(r"[A-Za-z_$][\w$]*")
NUM_RE = re.compile(r"\b\d[\w.]*\b")
CALL_RE = re.compile(r"([A-Za-z_$][\w$]*)(\s*\()")
# 整行注释：JSDoc 块（/* / * / */）、行注释、shell/python 注释。
# 必须先判整行，否则英文散文里的 with / is / in 会被当成关键字染成紫色。
WHOLE_LINE_COMMENT_RE = re.compile(r"^\s*(?://|/\*|\*|\*/|#(?=\s|$))")


def _esc(s: str) -> str:
    return html.escape(s, quote=False)


def highlight(line: str) -> str:
    """行内着色。返回已转义的 HTML。

    顺序盖过一切：整行注释 > 行内注释 > 字符串 > 关键字/数字/调用名。
    模板字符串与跨行字符串只在本行内闭合，跨行部分会退化成普通文本——
    这比误把整段代码染成绿色要安全。
    """
    if WHOLE_LINE_COMMENT_RE.match(line):
        return f'<span class="c">{_esc(line)}</span>'

    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]

        # 行注释：// 或 #（Python/shell 风格，且在行首或空白之后）
        if line.startswith("//", i) or (ch == "#" and (i == 0 or line[i - 1] in " \t")):
            out.append(f'<span class="c">{_esc(line[i:])}</span>')
            break
        if ch == "/" and line.startswith("/*", i):
            end = line.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.append(f'<span class="c">{_esc(line[i:end])}</span>')
            i = end
            continue

        # 字符串
        if ch in "'\"`":
            q = ch
            j = i + 1
            while j < n:
                if line[j] == "\\":
                    j += 2
                    continue
                if line[j] == q:
                    j += 1
                    break
                j += 1
            out.append(f'<span class="s">{_esc(line[i:j])}</span>')
            i = j
            continue

        # 标识符
        m = WORD_RE.match(line, i)
        if m:
            word = m.group(0)
            if word in KEYWORDS:
                out.append(f'<span class="k">{word}</span>')
            elif CALL_RE.match(line, i):
                out.append(f'<span class="f">{word}</span>')
            else:
                out.append(_esc(word))
            i = m.end()
            continue

        # 数字
        m = NUM_RE.match(line, i)
        if m:
            out.append(f'<span class="n">{m.group(0)}</span>')
            i = m.end()
            continue

        out.append(_esc(ch))
        i += 1

    return "".join(out)


def replace_comment(text: str, zh: str) -> str:
    """把一行里的注释换成中文，代码部分与缩进原样保留。

    三种形状：整行 `//`、JSDoc 的 ` *`、行尾注释（`foo();  // …`）。
    换不掉的（这行本来没有注释）返回原样——写错行号的翻译不该把代码改坏。
    """
    stripped = text.lstrip()
    lead = text[: len(text) - len(stripped)]
    if stripped.startswith("//"):
        return f"{lead}// {zh}"
    if stripped.startswith("*"):
        return f"{lead}* {zh}"
    if stripped.startswith("#"):
        return f"{lead}# {zh}"
    i = text.find("//")
    if i >= 0:
        return f"{text[:i].rstrip()}  // {zh}"
    return text


def list_comments(path: Path, start: int, end: int) -> dict[str, str]:
    """切片里所有注释行 → 待译 JSON 骨架。整行注释才收，行尾注释也收。"""
    raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out: dict[str, str] = {}
    for ln in range(start, min(end, len(raw)) + 1):
        text = raw[ln - 1]
        if WHOLE_LINE_COMMENT_RE.match(text):
            body = text.strip()
            for mark in ("//", "/*", "*", "#"):
                if body.startswith(mark):
                    body = body[len(mark):].strip()
                    break
            if body and body != "*/":
                out[str(ln)] = body
        elif "//" in text:
            out[str(ln)] = text.split("//", 1)[1].strip()
    return out


def parse_ranges(spec: str | None, sep: str = "-") -> list[tuple[int, int]]:
    """把 `890-895,900` 解析成 [(890,895),(900,900)]。"""
    if not spec:
        return []
    out: list[tuple[int, int]] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if sep in part:
            a, b = part.split(sep, 1)
            out.append((int(a), int(b)))
        else:
            out.append((int(part), int(part)))
    return out


def parse_int_set(spec: str | None) -> set[int]:
    out: set[int] = set()
    for a, b in parse_ranges(spec):
        out.update(range(a, b + 1))
    return out


def strip_common_indent(lines: list[str]) -> list[str]:
    widths = [len(l) - len(l.lstrip()) for l in lines if l.strip()]
    if not widths:
        return lines
    k = min(widths)
    return [l[k:] if l.strip() else "" for l in lines]


def build(
    path: Path,
    start: int,
    end: int,
    hl: set[int],
    add: set[int],
    cut: set[int],
    dim: set[int],
    gaps: list[tuple[int, int]],
    do_highlight: bool,
    strip_indent: bool,
    zh: dict[int, str] | None = None,
) -> tuple[str, list[tuple[int, int]]]:
    raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
    total = len(raw)
    if start < 1 or end > total or start > end:
        raise SystemExit(f"切片越界：文件共 {total} 行，请求 L{start}–L{end}")

    lines = raw[start - 1:end]
    if strip_indent:
        lines = strip_common_indent(lines)

    gap_map: dict[int, int] = {}
    for a, b in gaps:
        a = max(a, start)
        b = min(b, end)
        if a <= b:
            gap_map[a] = b

    spans: list[str] = []
    lineno = start
    long_lines: list[tuple[int, int]] = []
    while lineno <= end:
        if lineno in gap_map:
            skip_to = gap_map[lineno]
            count = skip_to - lineno + 1
            spans.append(
                f'<span class="l gap" style="counter-increment:ln {count}">'
                f"// …… 省略 {count} 行（L{lineno}–L{skip_to}）</span>"
            )
            lineno = skip_to + 1
            continue

        text = lines[lineno - start] if lineno - start < len(lines) else ""
        if zh and lineno in zh:
            text = replace_comment(text, zh[lineno])
        if len(text) > 100:
            long_lines.append((lineno, len(text)))

        cls = "l"
        if lineno in hl or lineno in add or lineno in cut:
            cls += " hl" if lineno in hl else ""
            cls += " add" if lineno in add else ""
            cls += " cut" if lineno in cut else ""
        if lineno in dim:
            cls += " dim"
        body = highlight(text) if do_highlight else _esc(text)
        spans.append(f'<span class="{cls}">{body}</span>')
        lineno += 1

    code = "\n".join(spans)
    pre = f'<pre class="sx" style="counter-reset:ln {start - 1}">\n{code}\n</pre>'
    return pre, long_lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="按真实行号切片源码，产出 pre.sx 片段",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("file", help="源文件路径")
    ap.add_argument("--start", type=int, required=True, help="起始行（含，1-based）")
    ap.add_argument("--end", type=int, required=True, help="结束行（含）")
    ap.add_argument("--hl", help="高亮行，如 884,886 或 884-890（蓝色）")
    ap.add_argument("--add", help="新增行（绿色）")
    ap.add_argument("--cut", help="切点/删除行（红色）")
    ap.add_argument("--dim", help="弱化行（半透明）")
    ap.add_argument("--gaps", help="折叠区间，如 890-895（折成一行 ⋯）")
    ap.add_argument("--bar", action="store_true", help="同时输出窗口条与 figure 外壳")
    ap.add_argument("--label", help="窗口条里显示的文件路径，默认用 --file")
    ap.add_argument("--no-highlight", action="store_true", help="只转义，不着色")
    ap.add_argument("--strip-indent", action="store_true", help="去掉公共缩进")
    ap.add_argument("--max-width", type=int, default=100, help="长行阈值，默认 100 字符")
    ap.add_argument("--zh", help="中文译文表 JSON：{行号: 注释译文}，把英文注释换成中文")
    ap.add_argument("--list-comments", action="store_true",
                    help="只列出切片里的注释行，输出待译 JSON 骨架")
    ap.add_argument("--strict", action="store_true", help="有长行时退出码 2")
    ap.add_argument("--out", help="写入文件而不是 stdout")
    args = ap.parse_args(argv)

    path = Path(args.file)
    if not path.exists():
        print(f"找不到文件：{path}", file=sys.stderr)
        return 1

    if args.list_comments:
        skeleton = list_comments(path, args.start, args.end)
        print(json.dumps(skeleton, ensure_ascii=False, indent=2))
        return 0

    zh: dict[int, str] = {}
    if args.zh:
        raw_zh = json.loads(Path(args.zh).read_text(encoding="utf-8"))
        for k, v in raw_zh.items():
            ln = int(k)
            if not (args.start <= ln <= args.end):
                print(f"--zh 里的 L{ln} 不在切片 L{args.start}–L{args.end} 内", file=sys.stderr)
                return 1
            if not str(v).strip():
                print(f"--zh 里的 L{ln} 是空的：没译就删掉这一条", file=sys.stderr)
                return 1
            zh[ln] = str(v).strip()

    pre, long_lines = build(
        path,
        args.start,
        args.end,
        parse_int_set(args.hl),
        parse_int_set(args.add),
        parse_int_set(args.cut),
        parse_int_set(args.dim),
        parse_ranges(args.gaps),
        not args.no_highlight,
        args.strip_indent,
        zh,
    )

    text = pre
    if args.bar:
        label = args.label or args.file
        rg = f"L{args.start}–L{args.end}"
        text = (
            '<figure class="shot">\n'
            '  <div class="shot-frame">\n'
            '    <div class="shot-bar">\n'
            '      <span class="dots"><i></i><i></i><i></i></span>\n'
            f'      <span class="fp">{_esc(label)}</span>\n'
            f'      <span class="rg">{rg}</span>\n'
            "    </div>\n"
            f"    {pre}\n"
            "  </div>\n"
            "</figure>"
        )

    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"已写入 {args.out}（{args.end - args.start + 1} 行）", file=sys.stderr)
    else:
        print(text)

    for ln, width in long_lines:
        print(
            f"⚠ L{ln} 有 {width} 字符，超过 {args.max_width}；"
            f"确认该行确实需要整行，否则用 --gaps 折掉或改成分段",
            file=sys.stderr,
        )
    return 2 if (long_lines and args.strict) else 0


if __name__ == "__main__":
    raise SystemExit(main())
