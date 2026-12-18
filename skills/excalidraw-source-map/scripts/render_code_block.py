#!/usr/bin/env python3
"""手写代码块：把 TS / JS / JSON 短代码转成带语法高亮的 pre.code。

为什么单独有这个脚本
--------------------
手写 `<pre class="code">` 时，要么整块纯文本没高亮，要么手拼 span 漏闭合、缩进错位。
这个脚本把「上色」变成确定性步骤：

1. **保留原缩进与换行**：只做词法着色，不重排代码；输入怎么缩进，输出就怎么缩进；
2. **统一高亮类**：`.k` 关键字、`.s` 字符串、`.c` 注释、`.n` 数字、`.f` 函数 / 方法调用、
   `.p` 属性名 / JSON 键；样式来自 atlas.css；
3. **校验可读性**：禁止 Tab 缩进、行尾空格、奇数缩进与超过 100 字符的长行；
4. 只用于**手写的短示例 / JSON 样例 / 结构拼合代码**；真实源码切片仍然走 `slice_source.py`。

输入（JSON，单块）：

{
  "lang": "ts",
  "code": "const side = yield* ctx.session.create({ title: \"side\" })"
}

多块（一次输出多个 pre.code）：

{
  "blocks": [
    {"lang": "ts", "code": "..."},
    {"lang": "json", "code": "..."}
  ]
}

`lang` 支持 `ts`（含 js / typescript / javascript 别名）与 `json`。

用法：
    python scripts/render_code_block.py --in code.json --out code.html
    python scripts/render_code_block.py --in code.json --check     # 只校验
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

LANG_ALIASES = {
    "ts": "ts",
    "typescript": "ts",
    "js": "ts",
    "javascript": "ts",
    "jsx": "ts",
    "tsx": "ts",
    "json": "json",
}
MAX_LINE = 100

# TS / JS 关键字；属性名位置（前一个有效字符是 { 或 , 且后面紧跟 :）优先判为属性
KEYWORDS = {
    "const", "let", "var", "function", "return", "if", "else", "for", "of", "in",
    "while", "do", "switch", "case", "break", "continue", "new", "class", "extends",
    "import", "export", "from", "default", "async", "await", "yield", "true", "false",
    "null", "undefined", "this", "super", "throw", "try", "catch", "finally", "typeof",
    "instanceof", "void", "interface", "type", "enum", "implements", "readonly", "as",
    "is", "keyof", "infer", "declare", "namespace", "abstract", "public", "private",
    "protected", "static",
}
IDENT_START = re.compile(r"[A-Za-z_$]")
IDENT_CHAR = re.compile(r"[A-Za-z0-9_$]")
NUMBER_RE = re.compile(r"(?:0[xX][0-9a-fA-F_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?n?)")


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def _prev_significant(code: str, i: int) -> str:
    j = i - 1
    while j >= 0 and code[j] in " \t\r\n":
        j -= 1
    return code[j] if j >= 0 else ""


def _next_significant(code: str, i: int) -> str:
    j = i
    while j < len(code) and code[j] in " \t\r\n":
        j += 1
    return code[j] if j < len(code) else ""


def highlight_ts(code: str) -> str:
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        # 行注释
        if code.startswith("//", i):
            j = code.find("\n", i)
            if j < 0:
                j = n
            out.append(f'<span class="c">{esc(code[i:j])}</span>')
            i = j
            continue
        # 块注释
        if code.startswith("/*", i):
            j = code.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(f'<span class="c">{esc(code[i:j])}</span>')
            i = j
            continue
        # 字符串（含模板字符串）
        if ch in "\"'`":
            quote = ch
            j = i + 1
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == quote:
                    j += 1
                    break
                j += 1
            out.append(f'<span class="s">{esc(code[i:j])}</span>')
            i = j
            continue
        # 数字
        if ch.isdigit():
            m = NUMBER_RE.match(code, i)
            if m:
                out.append(f'<span class="n">{esc(m.group(0))}</span>')
                i = m.end()
                continue
        # 标识符 / 关键字 / 函数 / 属性名
        if IDENT_START.match(ch):
            j = i + 1
            while j < n and IDENT_CHAR.match(code[j]):
                j += 1
            word = code[i:j]
            # yield* 作为一个关键字整体上色（允许 yield 与 * 之间有空格）
            if word == "yield":
                k = j
                while k < n and code[k] in " \t":
                    k += 1
                if k < n and code[k] == "*":
                    j = k + 1
                    word = code[i:j]
            nxt = _next_significant(code, j)
            prev = _prev_significant(code, i)
            is_yield_star = word.replace(" ", "") == "yield*"
            if is_yield_star or word in KEYWORDS:
                # 对象字面量里的属性名（如 type: "boolean"）优先按属性上色
                if prev in "{," and nxt == ":":
                    out.append(f'<span class="p">{esc(word)}</span>')
                else:
                    out.append(f'<span class="k">{esc(word)}</span>')
            elif prev in "{," and nxt == ":":
                out.append(f'<span class="p">{esc(word)}</span>')
            elif nxt == "(":
                out.append(f'<span class="f">{esc(word)}</span>')
            else:
                out.append(esc(word))
            i = j
            continue
        out.append(esc(ch))
        i += 1
    return "".join(out)


def highlight_json(code: str) -> str:
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == '"':
                    j += 1
                    break
                j += 1
            raw = code[i:j]
            k = j
            while k < n and code[k] in " \t\r\n":
                k += 1
            if k < n and code[k] == ":":
                # JSON 键连同冒号一起按属性名上色
                out.append(f'<span class="p">{esc(raw)}:</span>')
                i = k + 1
            else:
                out.append(f'<span class="s">{esc(raw)}</span>')
                i = j
            continue
        if ch.isdigit() or (ch == "-" and i + 1 < n and code[i + 1].isdigit()):
            m = re.match(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", code[i:])
            out.append(f'<span class="n">{esc(m.group(0))}</span>')
            i += m.end()
            continue
        if code.startswith(("true", "false", "null"), i):
            for word in ("false", "true", "null"):
                if code.startswith(word, i):
                    out.append(f'<span class="k">{word}</span>')
                    i += len(word)
                    break
            continue
        out.append(esc(ch))
        i += 1
    return "".join(out)


def normalize_lang(lang: object) -> str | None:
    return LANG_ALIASES.get(str(lang or "").strip().lower())


def check_block(lang: object, code: object, where: str, errs: list[str]) -> str | None:
    norm = normalize_lang(lang)
    if norm is None:
        errs.append(f"{where} lang 只支持 ts / js / json，现在是「{lang}」")
    if not isinstance(code, str) or not code.strip():
        errs.append(f"{where} code 不能为空")
        return norm
    if "\t" in code:
        errs.append(f"{where} 含 Tab：缩进统一用 2 空格层级")
    lines = code.split("\n")
    for ln_no, line in enumerate(lines, 1):
        if line != line.rstrip(" \t"):
            errs.append(f"{where} 第 {ln_no} 行有行尾空白")
        indent = len(line) - len(line.lstrip(" "))
        if line.strip() and indent % 2 != 0:
            errs.append(f"{where} 第 {ln_no} 行缩进 {indent} 空格不是 2 的倍数：按 2 空格层级缩进")
        if len(line) > MAX_LINE:
            errs.append(
                f"{where} 第 {ln_no} 行 {len(line)} 字符超过 {MAX_LINE}：按层级拆行，避免右侧溢出"
            )
    return norm


def highlight(norm_lang: str, code: str) -> str:
    return highlight_json(code) if norm_lang == "json" else highlight_ts(code)


def main() -> int:
    ap = argparse.ArgumentParser(description="手写代码块语法高亮（ts / js / json → pre.code）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON（单块或 blocks）")
    ap.add_argument("--out", help="输出 HTML 片段路径")
    ap.add_argument("--check", action="store_true", help="只校验 JSON，不写文件")
    a = ap.parse_args()

    try:
        data = json.loads(Path(a.inp).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"ERR  读取 JSON 失败：{e}")
        return 1

    errs: list[str] = []
    blocks: list[dict] = []
    if isinstance(data, dict) and "blocks" in data:
        raw_blocks = data.get("blocks")
        if not isinstance(raw_blocks, list) or not raw_blocks:
            errs.append("blocks 必须是非空数组")
            raw_blocks = []
        for i, block in enumerate(raw_blocks, 1):
            if not isinstance(block, dict):
                errs.append(f"blocks 第 {i} 项不是对象")
                continue
            blocks.append(block)
    elif isinstance(data, dict):
        blocks.append(data)
    else:
        errs.append("输入必须是对象（{lang, code} 或 {blocks: [...]}）")

    for i, block in enumerate(blocks, 1):
        where = f"第 {i} 块" if len(blocks) > 1 else "code"
        norm = check_block(block.get("lang"), block.get("code"), where, errs)
        if norm is not None and isinstance(block.get("code"), str):
            block["_norm"] = norm

    if errs:
        print(f"ERR  {len(errs)} 处不符合手写代码块规范：")
        for e in errs:
            print(f"  - {e}")
        return 1

    if a.check:
        print(f"OK  {a.inp}  （{len(blocks)} 块）")
        return 0
    if not a.out:
        print("ERR  没给 --out（或加 --check 只校验）")
        return 1

    frags = []
    for block in blocks:
        body = highlight(block["_norm"], block["code"])
        frags.append(f'<pre class="code">{body}</pre>')
    frag = "\n".join(frags)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(frag + "\n", encoding="utf-8", newline="\n")
    print(f"OK  {dst}  （{len(blocks)} 块 · {len(frag)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
