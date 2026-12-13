#!/usr/bin/env python3
"""图集页结构校验：标签配对、锚点、目录同步、编号一致、Markdown 残留。

它替代的是「肉眼扫一遍」——一万多行的页面里，断掉一个 `</div>`、
目录里漏一条、`<span class="n">7</span>` 配 `id="fk8"`，这些肉眼都发现不了，
但读者点一下就撞墙。

用法
----
    python lint_atlas.py docs/atlas.html
    python lint_atlas.py docs/atlas.html --json
    python lint_atlas.py docs/ --strict       # 目录下所有 .html；warning 也算失败

退出码：0 通过；1 有 error；2 只跑 --strict 时出现 warning。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
RAW_TEXT = {"script", "style", "textarea", "title"}

TAG_RE = re.compile(r"<(/?)([a-zA-Z][\w:-]*)([^>]*?)(/?)>", re.S)
ID_RE = re.compile(r'\bid="([^"]+)"')
HREF_RE = re.compile(r'href="#([^"]+)"')
NUMBERED_H3_RE = re.compile(
    r'<h3[^>]*\bid="([^"]+)"[^>]*>\s*<span class="n">(\d+)</span>'
)
TOC_RE = re.compile(r'<div class="toc".*?</div>\s*(?=<)', re.S)
SX_PRE_RE = re.compile(r'<pre class="sx"[^>]*>(.*?)</pre>', re.S)
SX_LINE_RE = re.compile(r'<span class="l[^"]*"[^>]*>(.*?)</span>\s*(?=<span class="l|$)', re.S)


@dataclass
class Issue:
    level: str      # error | warn
    line: int
    code: str
    msg: str

    def __str__(self) -> str:
        tag = "ERROR" if self.level == "error" else "WARN "
        return f"{tag} L{self.line:<6} [{self.code}] {self.msg}"


@dataclass
class Report:
    path: Path
    issues: list[Issue] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def add(self, level: str, line: int, code: str, msg: str) -> None:
        self.issues.append(Issue(level, line, code, msg))

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warns(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "warn"]


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def check_tags(text: str, rep: Report) -> None:
    """栈式配对检查。`<` 后面不是字母或 / 就当普通文本，避免误判 `a < b`。"""
    stack: list[tuple[str, int]] = []
    for m in TAG_RE.finditer(text):
        closing, name, attrs, self_close = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
        if name in RAW_TEXT or self_close or name in VOID:
            continue
        pos_line = line_of(text, m.start())
        if closing:
            if not stack:
                rep.add("error", pos_line, "tag-extra-close", f"多余的 </{name}>")
                continue
            top, top_line = stack[-1]
            if top == name:
                stack.pop()
            else:
                rep.add(
                    "error", pos_line, "tag-mismatch",
                    f"</{name}> 关不掉 <{top}>（它在 L{top_line} 打开）；"
                    f"大概率是 L{top_line} 附近漏了闭合，或多写了一个 </{name}>",
                )
                # 尽量恢复：往回找同名标签
                for k in range(len(stack) - 1, -1, -1):
                    if stack[k][0] == name:
                        del stack[k:]
                        break
        else:
            stack.append((name, pos_line))
    for name, ln in stack:
        rep.add("error", ln, "tag-unclosed", f"<{name}> 在 L{ln} 打开，全文没闭合")


def check_anchors(text: str, rep: Report, dynamic: re.Pattern[str]) -> None:
    ids = {m.group(1) for m in ID_RE.finditer(text)}
    seen: dict[str, int] = {}
    for m in HREF_RE.finditer(text):
        target = m.group(1)
        if target in ids or dynamic.match(target):
            continue
        seen.setdefault(target, line_of(text, m.start()))
    for target, ln in sorted(seen.items(), key=lambda kv: kv[1]):
        rep.add("error", ln, "anchor-missing", f'href="#{target}" 没有对应 id')
    rep.stats["ids"] = len(ids)
    rep.stats["links"] = len(seen)


def check_toc(text: str, rep: Report, dynamic: re.Pattern[str]) -> None:
    ids = {m.group(1) for m in ID_RE.finditer(text)}
    for m in TOC_RE.finditer(text):
        block = m.group(0)
        base = line_of(text, m.start())
        for lm in HREF_RE.finditer(block):
            target = lm.group(1)
            if target in ids or dynamic.match(target):
                continue
            rep.add(
                "error", base + block.count("\n", 0, lm.start()),
                "toc-dead", f"目录里的 #{target} 指向不存在的章节",
            )


def check_numbering(text: str, rep: Report) -> None:
    """h3 的编号徽标必须和 id 后缀一致：id="fk3" ↔ <span class="n">3</span>。"""
    for m in NUMBERED_H3_RE.finditer(text):
        anchor, shown = m.group(1), m.group(2)
        tail = re.search(r"(\d+)$", anchor)
        if tail and tail.group(1) != shown:
            rep.add(
                "error", line_of(text, m.start()), "number-drift",
                f'id="{anchor}" 显示编号 {shown}，重编号时漏改了',
            )
    # 同一篇内编号应从 1 连续递增（第 0 节「前置总览」允许 0 起）
    for am in re.finditer(r'<article\b[^>]*\bid="([^"]+)"', text):
        start = am.start()
        end = text.find("</article>", start)
        body = text[start:end]
        nums = [int(x.group(2)) for x in NUMBERED_H3_RE.finditer(body)]
        expect = [list(range(1, len(nums) + 1)), list(range(0, len(nums)))]
        if nums and nums not in expect:
            rep.add(
                "warn", line_of(text, start), "number-gap",
                f'article#{am.group(1)} 的章节编号是 {nums}，不是从 1（或 0）连续排下来的',
            )


def mask_raw(text: str) -> str:
    """把 <style> / <script> 的内容换成等长空白。

    CSS 注释里常出现 `<pre>`、`<span>` 这类词，script 里会有 `<div>` 字符串；
    不遮掉会被当成真标签，报出一堆假错。
    """
    def blank(m: re.Match[str]) -> str:
        head, body, tail = m.group(1), m.group(2), m.group(3)
        return head + re.sub(r"[^\n]", " ", body) + tail

    return re.sub(
        r"(<(?:style|script)\b[^>]*>)(.*?)(</(?:style|script)>)",
        blank, text, flags=re.S | re.I,
    )


def mask_comments(text: str) -> str:
    """把 <!-- … --> 换成等长空白。注释里写 `<article>`、`**粗体**` 是说明文字，
    不是标签也不是排版错误——不遮掉会一片假报。"""
    def blank(m: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))

    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


def mask_pre(text: str) -> str:
    """把 <pre>…</pre> 的内容替换成等长空白（保留换行），用于做「正文级」检查。

    代码块里出现 `## 标题`、`**粗体**`、`|---|` 是**内容**（比如贴的 prompt 原文、
    Markdown 样例），不是排版错误。不遮掉就会一片假报。
    """
    def blank(m: re.Match[str]) -> str:
        body = m.group(0)
        return re.sub(r"[^\n]", " ", body)

    return re.sub(r"<pre\b.*?</pre>", blank, text, flags=re.S)


def check_markdown(text: str, rep: Report) -> None:
    body = mask_pre(mask_raw(mask_comments(text)))
    for m in re.finditer(r"\*\*[^*<\n]{1,40}\*\*", body):
        rep.add("error", line_of(text, m.start()), "md-bold",
                f"Markdown 粗体漏进 HTML：{m.group(0)[:40]}")
    for m in re.finditer(r"^\s{0,4}#{2,6}\s+\S", body, re.M):
        rep.add("error", line_of(text, m.start()), "md-heading",
                "Markdown 标题漏进 HTML，应改成 <h3 class=\"fl\">")
    for m in re.finditer(r"^\s*\|[-\s|:]+\|\s*$", body, re.M):
        rep.add("error", line_of(text, m.start()), "md-table",
                "Markdown 表格分隔行漏进 HTML，应改成 <table class=\"cmp\">")


def check_sx(text: str, rep: Report, max_width: int = 160) -> None:
    """源码截图块：长行与空块。"""
    for m in SX_PRE_RE.finditer(text):
        body = m.group(1)
        base = line_of(text, m.start())
        lines = [re.sub(r"<[^>]+>", "", x.group(1)) for x in SX_LINE_RE.finditer(body)]
        lines = [x.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&") for x in lines]
        if not lines:
            rep.add("warn", base, "sx-empty", "pre.sx 里没有 .l 行，行号会全空")
        longest = max((len(x) for x in lines), default=0)
        if longest > max_width:
            rep.add("warn", base, "sx-long",
                    f"pre.sx 有 {longest} 字符的长行（阈值 {max_width}）：确认 .l 的换行没被覆盖；"
                    "若是必须整行显示的真实源码（如整段 prompt 原文），用 --sx-max 放宽")
        if not re.search(r"counter-reset:ln\s+\d+", m.group(0)):
            rep.add("error", base, "sx-no-start",
                    "pre.sx 缺 style=\"counter-reset:ln N\"，行号会从 1 开始")
    rep.stats["shots"] = len(SX_PRE_RE.findall(text))


def check_svg(text: str, rep: Report) -> None:
    """内联 SVG 的两个常见塌方。

    1. `<svg>` 没 viewBox → 尺寸随容器乱跳。
    2. `dominant-baseline` 一半写一半没写 → 同一张图里文字一半偏上一半居中。
       整张图都没写不算错（作者按 alphabetic 基准调的坐标），所以只报不一致。
    """
    for m in re.finditer(r"<svg\b.*?</svg>", text, re.S):
        block = m.group(0)
        base = line_of(text, m.start())
        if "viewBox" not in block[:400]:
            rep.add("error", base, "svg-viewbox", "<svg> 缺 viewBox")
        texts = re.findall(r"<text\b([^>]*)>", block)
        if not texts:
            continue
        with_baseline = [t for t in texts if "dominant-baseline" in t]
        if 0 < len(with_baseline) < len(texts):
            rep.add("warn", base, "svg-baseline",
                    f"{len(texts) - len(with_baseline)}/{len(texts)} 个 <text> 没写 "
                    "dominant-baseline，同一张图里文字基线会不一致")


def check_harness(text: str, rep: Report) -> None:
    """十维骨架与四类组件的硬检查（只在 --harness 时跑）。

    这些不是风格问题：缺一条流程条，读者就得先啃源码；缺一棵嵌套树，
    数据结构那一章就只剩字段表。查看器没有 data-zoom 则全屏/拖动全失效。
    """
    dims = ["3.1", "3.2", "3.3", "3.4", "3.5", "3.6", "3.7", "3.8", "3.9", "3.10"]
    for d in dims:
        if not re.search(r'<span class="n"[^>]*>\s*%s\s*</span>' % re.escape(d), text):
            rep.add("error", 0, "harness-dim", "缺 3.%s 这一维" % d.split(".")[1])

    def section(start_id: str) -> str:
        m = re.search(r'<h3[^>]*\bid="%s"' % re.escape(start_id), text)
        if not m:
            return ""
        rest = text[m.start():]
        nxt = re.search(r'<h3[^>]*\bid="|</article>', rest[10:])
        return rest[:nxt.start() + 10] if nxt else rest

    # 链路章：必须有一条流程条
    trace = text[text.find('id="trace"'):] if 'id="trace"' in text else ""
    if 'id="trace"' in text and 'class="flw"' not in trace[:trace.find("</article>")]:
        rep.add("error", line_of(text, text.find('id="trace"')), "harness-flow",
                "执行链路章没有 .flw 流程条")

    # 数据结构章：必须有一棵嵌套树
    if 'id="data"' in text:
        seg = text[text.find('id="data"'):]
        seg = seg[:seg.find("</article>")]
        if 'class="ns"' not in seg:
            rep.add("error", line_of(text, text.find('id="data"')), "harness-tree",
                    "数据结构章没有 .ns 嵌套树")

    # 3.1–3.10 每一维：至少有一条流程条或一张时序图
    for i in range(31, 311):
        sid = "a%d" % i
        seg = section(sid)
        if not seg:
            continue
        if 'class="flw"' not in seg and 'class="seq"' not in seg:
            line = line_of(text, text.find('id="%s"' % sid))
            rep.add("error", line, "harness-visual", "%s 这一维既没有流程条也没有时序图" % sid)

    # 查看器：必须带 data-zoom，否则 atlas.js 不接管
    for m in re.finditer(r'<div class="viewer"([^>]*)>', text):
        if "data-zoom" not in m.group(1):
            rep.add("error", line_of(text, m.start()), "viewer-zoom",
                    "viewer 缺 data-zoom：滚轮/拖动/全屏都不会生效")

    # 注入后必须有退出按钮（未注入时给 warning，提醒跑 build_page）
    if 'class="viewer"' in text and "vfs-exit" not in text:
        rep.add("warn", 0, "viewer-inject", "页面里没有「退出全屏」按钮，先跑 build_page.py 注入 atlas.js")

    # 图内字号：低于 11px 直接算错
    for m in re.finditer(r'<text\b[^>]*font-size="([\d.]+)"[^>]*>', text):
        size = float(m.group(1))
        if size < 11:
            rep.add("warn", line_of(text, m.start()), "svg-font",
                    "图内文字 %.1fpx < 11px，读者得放大才看得清" % size)

    # ── 以下是 3.1 新增：密度与「现场」的检查 ─────────────────────
    # 这些不是风格偏好。两格流程条读者读不出过程；没有注释的源码卡只是摘录；
    # 没有场景推演，第 1 维就只剩「动作」而没有「那一刻的结构」。

    # 流程条密度：主框数 / 条数
    chunks = text.split('<div class="flw">')[1:]
    if chunks:
        per = []
        for c in chunks:
            seg = c.split('class="flw"')[0]
            per.append(seg.count('class="flw-row"'))
        avg = sum(per) / len(per)
        if avg < 2.5:
            rep.add("error", 0, "flw-density",
                    "%d 条流程条平均只有 %.1f 个主框：入口→出口两格等于表格，不是流程" % (len(per), avg))
        elif avg < 3.5:
            rep.add("warn", 0, "flw-density",
                    "流程条平均 %.1f 个主框，偏薄；主干建议 4–7 环" % avg)
        if max(per) < 4:
            rep.add("warn", 0, "flw-density",
                    "最长的一条流程条只有 %d 个主框，主干应当展开到 4 环以上" % max(per))

    # 源码卡：行数上限 + 注释密度
    for body in re.findall(r'<pre class="sx"[^>]*>(.*?)</pre>', text, re.S):
        lines = body.count('<span class="l')
        cmts = body.count('<span class="c">')
        if lines > 22:
            rep.add("warn", 0, "sx-size",
                    "有一张源码卡 %d 行：超过 22 行读者只滚屏，不读代码，用 trim_sx.py 裁到关键分支" % lines)
        if lines >= 6 and cmts / lines < 0.12:
            rep.add("warn", 0, "sx-comment",
                    "有一张源码卡 %d 行只有 %d 条注释：注解写「为什么走这条」，读者才知道哪行是链路" % (lines, cmts))

    # 场景推演：第 1 维的「现场」层，缺了流程条就只是动作清单
    if 'class="scene-cta"' not in text and "sandbox" not in text.lower():
        rep.add("error", 0, "harness-scene",
                "第 1 维没有场景推演入口：用 build_scene.py 生成一页，再用 .scene-cta 链过去")


def lint(path: Path, dynamic: re.Pattern[str], sx_max: int = 160, harness: bool = False) -> Report:
    rep = Report(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    # 顺序很重要：先遮注释，再遮 style/script。
    # 反过来的话，注释里提到的 <style> 会被当成真标签，一路吃到真正的 </style>。
    scannable = mask_raw(mask_comments(text))
    rep.stats["lines"] = text.count("\n") + 1
    rep.stats["articles"] = len(re.findall(r"<article\b", scannable))
    rep.stats["figures"] = len(re.findall(r"<figure\b", scannable))
    check_tags(scannable, rep)
    check_anchors(text, rep, dynamic)
    check_toc(text, rep, dynamic)
    check_numbering(text, rep)
    check_markdown(text, rep)
    check_sx(text, rep, sx_max)
    check_svg(text, rep)
    if harness:
        check_harness(text, rep)
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="图集页结构校验",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("target", help="HTML 文件或目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="warning 也让退出码非 0")
    ap.add_argument("--dynamic-anchor", default=r"^f\d+$",
                    help="由 JS 注入、不该要求静态 id 的锚点正则，默认 ^f\\d+$")
    ap.add_argument("--sx-max", type=int, default=160,
                    help="pre.sx 单行字符数告警阈值，默认 160")
    ap.add_argument("--harness", action="store_true",
                    help="按 harness 十维检查：节是否齐全、每维有没有流程图、数据结构有没有嵌套树")
    args = ap.parse_args(argv)

    dynamic = re.compile(args.dynamic_anchor)
    target = Path(args.target)
    files = sorted(target.rglob("*.html")) if target.is_dir() else [target]
    if not files:
        print(f"没有 HTML 文件：{target}", file=sys.stderr)
        return 1

    reports = [lint(f, dynamic, args.sx_max, args.harness) for f in files]
    total_err = sum(len(r.errors) for r in reports)
    total_warn = sum(len(r.warns) for r in reports)

    if args.json:
        print(json.dumps(
            [{
                "path": str(r.path),
                "stats": r.stats,
                "issues": [vars(i) for i in r.issues],
            } for r in reports],
            ensure_ascii=False, indent=2,
        ))
    else:
        for r in reports:
            head = (f"{r.path}  {r.stats.get('lines', 0)} 行 · "
                    f"{r.stats.get('articles', 0)} 篇 · "
                    f"{r.stats.get('shots', 0)} 个源码截图")
            print(head)
            if not r.issues:
                print("  ✓ 无问题")
            for i in sorted(r.issues, key=lambda x: (x.line, x.code)):
                print("  " + str(i))
            print()

    print(f"合计：{total_err} error / {total_warn} warn")
    if total_err:
        return 1
    if args.strict and total_warn:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
