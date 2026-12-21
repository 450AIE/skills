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
import html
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
SRC_REF_RE = re.compile(
    r"[A-Za-z0-9_.][A-Za-z0-9_./-]*\.(?:ts|tsx|txt|md|json|sql|yml|yaml):\d+"
)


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


def check_src_refs(text: str, rep: Report) -> None:
    """正文、表格、图注里的「文件:行号」必须包成 a.srclink 源码链接。

    代码块（pre）里的注释没法加链接，已由 mask_pre 排除；链接内文字也跳过。
    """
    s = mask_pre(mask_comments(mask_raw(text)))

    def blank(m: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))

    s = re.sub(r"(?is)<a\b[^>]*>.*?</a>", blank, s)
    s = re.sub(r"<[^>]+>", blank, s)
    seen = 0
    last_pos = 0
    for m in SRC_REF_RE.finditer(s):
        seen += 1
        last_pos = m.start()
        if seen <= 8:
            rep.add(
                "error", line_of(s, m.start()), "src-ref",
                f"源码行引用「{m.group(0)}」没有包成链接：用 "
                '<a class="srclink" href="src/opencode/..."> 包起来',
            )
    if seen > 8:
        rep.add("error", line_of(s, last_pos), "src-ref",
                f"还有 {seen - 8} 处源码行引用没有包成链接")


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
    dims = ["3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13"]
    for d in dims:
        if not re.search(r'<span class="n"[^>]*>\s*%s\s*</span>' % re.escape(d), text):
            rep.add("error", 0, "harness-dim", "缺 %s 这一维" % d)

    def section(start_id: str) -> str:
        m = re.search(r'<h3[^>]*\bid="%s"' % re.escape(start_id), text)
        if not m:
            return ""
        rest = text[m.start():]
        nxt = re.search(r'<h3[^>]*\bid="|</article>', rest[10:])
        return rest[:nxt.start() + 10] if nxt else rest

    # 执行链路：全文要有流程条，且第 1 维那一节里要有。
    # 按维度锚点（a3）定位，不按章节名（trace）：同一条链路在不同页面里
    # 可能被放成「总览」「链路」「专题」，写死锚点就会把合规页面判成缺图。
    def has_flw(seg: str) -> bool:
        return 'class="flw' in seg

    if not has_flw(text):
        rep.add("error", 0, "harness-flow", "全文没有一条 .flw 流程条：读者只能先啃源码")
    else:
        first = section("a3") or section("trace")
        if first and not has_flw(first):
            rep.add("error", line_of(text, text.find('id="a3"') if 'id="a3"' in text else 0),
                    "harness-flow", "第 1 维（整体执行链路）没有 .flw 流程条")

    # 数据结构章：必须有一棵嵌套树，且至少一张字段注释卡
    if 'id="data"' in text:
        seg = text[text.find('id="data"'):]
        seg = seg[:seg.find("</article>")]
        if 'class="ns' not in seg:
            rep.add("error", line_of(text, text.find('id="data"')), "harness-tree",
                    "数据结构章没有 .ns 嵌套树")
        # 树只说包含关系，字段表只说可变性：没有字段注释卡，读者仍然不知道
        # 某个字段是谁写的、什么时候写、读它的人是谁。
        if 'class="shot sxf"' not in seg:
            rep.add("error", line_of(text, text.find('id="data"')), "harness-struct",
                    "数据结构章没有字段注释卡（figure.sxf）："
                    "关键结构要切真源码、逐字段注「谁写 / 谁读」，用 render_struct.py 生成")

    # 3–13 每一维（12 回退除外）：至少有一条流程条或一张时序图
    for sid in ["a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10", "a11", "a12", "a13"]:
        if sid in ("a7", "a12"):
            continue  # 7 压缩：只给 8 判断点表格；12 回退：只给策略说明 + 情况列表，都不画任何图
        seg = section(sid)
        if not seg:
            continue
        # 这一项的目的是「不许某维纯文字」。所以流程条、时序图、时间线、
        # 以及任何内联 SVG / 图卡都算数；只查类名会把自绘的图判成没有图。
        if not re.search(r'class="(flw|seq|tl)|<svg\b|<figure\b', seg):
            line = line_of(text, text.find('id="%s"' % sid))
            rep.add("error", line, "harness-visual",
                    "%s 这一维没有任何图：纯文字读者只能先啃源码，补一条流程条或一张时序图" % sid)

    # 12 回退是固定例外：只要策略说明 + 情况列表，不贴源码、不画任何图
    seg310 = section("a12")
    if seg310 and re.search(
        r'class="(?:flw|seq|tl)|<svg\b|<figure\b|class="[^"]*\bsrc-entry\b|class="[^"]*\bsx\b|class="[^"]*\bshot\b',
        seg310,
    ):
        rep.add("error", line_of(text, text.find('id="a12"')), "revert-plain",
                "12 回退不展示源码卡 / 源码入口 / 代码片段，也不画任何图（流程条 / 时序图 / SVG）："
                "只要策略说明 + 情况列表")

    # 9 subagent 固定标准：不发源码卡 / 源码片段，用大白话表层控制表解释，
    # 表格固定覆盖 12 个维度（进程模型 → 自我认知），依据列用 a.srclink 源码链接。
    seg37 = section("a9")
    if seg37:
        a37_line = line_of(text, text.find('id="a9"'))
        if re.search(r'class="[^"]*\bshot\b|class="[^"]*\bsx\b|<pre[^>]*\bsx\b', seg37):
            rep.add("error", a37_line, "subagent-plain",
                    "9 subagent 不发源码卡（.shot / pre.sx）也不贴源码片段："
                    "直接用大白话在「维度 / 子代理怎么来 / 依据」表里解释表层控制策略")
        tb = re.search(r"<tbody>(.*?)</tbody>", seg37, re.S)
        first_cells = re.findall(r"<tr[^>]*>\s*<td[^>]*>(.*?)</td>", tb.group(1) if tb else "", re.S)
        labels = " | ".join(re.sub(r"<[^>]+>", "", c).strip() for c in first_cells)
        required = [
            ("进程模型", r"进程模型"),
            ("能派哪些代理", r"能派哪些代理|可派生的代理"),
            ("深度上限", r"深度上限|最大深度"),
            ("模型", r"模型"),
            ("工具与代理", r"工具"),
            ("权限", r"权限"),
            ("工作位置/沙箱", r"工作位置|沙箱"),
            ("并发", r"并发"),
            ("结果回传", r"结果回传|回传"),
            ("续聊", r"续聊"),
            ("取消", r"取消"),
            ("自我认知", r"自我认知"),
        ]
        missing = [name for name, pat in required if not re.search(pat, labels)]
        if missing:
            rep.add("error", a37_line, "subagent-plain",
                    "9 subagent 表层控制表缺固定行：%s（固定覆盖 进程模型、能派哪些代理、深度上限、模型、"
                    "工具与代理、权限、工作位置、并发、结果回传、续聊、取消、自我认知）" % "、".join(missing))

    # 源码入口：每一维（1、2、3–13）开头都要有 .src-entry 块，列 1–5 条「符号 — 路径:行号」。
    # 光有源码切片不够：切片说明「这段怎么跑」，入口回答「这一维从哪个函数读起」。
    # 例外：12 回退按规范只给「策略说明 + 情况列表」，不展示源码卡、源码入口与任何图。
    def _article(id_: str) -> str:
        m = re.search(r'<article[^>]*\bid="%s"' % re.escape(id_), text)
        if not m:
            return ""
        rest = text[m.start():]
        end = rest.find("</article>")
        return rest[:end] if end >= 0 else rest

    def _has_src_entry(seg: str) -> bool:
        return bool(seg) and re.search(r'class="[^"]*\bsrc-entry\b', seg) is not None

    if 'id="trace"' in text and not _has_src_entry(_article("trace")):
        rep.add("error", line_of(text, text.find('id="trace"')), "src-entry",
                "第 1 维（整体执行链路）没有「源码入口」（.src-entry）：节首列 1–5 个核心 loop 函数的位置，格式「符号 — 路径:行号」")
    if 'id="data"' in text and not _has_src_entry(_article("data")):
        rep.add("error", line_of(text, text.find('id="data"')), "src-entry",
                "第 2 维（数据结构）没有「源码入口」（.src-entry）：列关键类 / 结构 / 投影函数的位置")
    for sid in ["a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10", "a11", "a12", "a13"]:
        if sid == "a12":
            continue  # 12 回退：不展示源码，改为策略说明 + 情况列表
        seg = section(sid)
        if seg and not _has_src_entry(seg):
            rep.add("error", line_of(text, text.find('id="%s"' % sid)), "src-entry",
                    "%s 这一维没有「源码入口」（.src-entry）：节首列 1–5 条「符号 — 路径:行号」；"
                    "日志这类分散的维度要分开列写日志的函数与日志记录类 / 结构" % sid)

    # 13 事件时机：必须有一张事件名录表（table.evt-table），逐条列 事件名 / 什么时候触发 / 依据 / 作用；
    # 不展示核心代码；触发时机必须说人话，不写内部步骤名。
    seg311 = section("a13")
    if seg311:
        a311_line = line_of(text, text.find('id="a13"'))
        if 'evt-table' not in seg311:
            rep.add("error", a311_line, "event-catalog",
                    "13 事件时机没有事件名录表（table.evt-table）：固定 3 列——事件 / 钩子（名称下面附源码链接）/ "
                    "什么时候触发（大白话）/ 作用（能改 / 能拦 / 只通知）")
        else:
            if 'evt-code' in seg311 or '核心代码' in seg311:
                rep.add("error", a311_line, "event-plain",
                        "13 事件表不展示核心代码：删掉 pre.evt-code / 「核心代码」列")
            tm = re.search(r'<table[^>]*\bevt-table\b.*?</table>', seg311, re.S)
            bad_terms = [
                "准入后", "边界判空", "开流前", "流式结算", "中断结算", "规则求值后",
                "请求组装", "空闲返回前", "前置钩子之后", "逻辑步失败", "推理分片开始",
                "工具入参分片", "文本分片",
            ]
            if tm:
                table_html = tm.group(0)
                head = re.search(r'<thead>(.*?)</thead>', table_html, re.S)
                ths = [re.sub(r'<[^>]+>', '', x).strip() for x in
                       re.findall(r'<th[^>]*>(.*?)</th>', head.group(1) if head else '', re.S)]
                if len(ths) != 3 or any(('依据' in x) or ('代码' in x) for x in ths):
                    rep.add("error", a311_line, "event-plain",
                            "13 事件表固定 3 列：事件 / 钩子（名称下面附源码链接）、什么时候触发、作用；"
                            "不要单独设依据列 / 核心代码列")
                data_rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table_html, re.S)[1:]
                if any(
                    ('class="srclink"' not in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)[0])
                    for r in data_rows
                    if re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
                ):
                    rep.add("error", a311_line, "event-plain",
                            "13 事件表要在事件名下面附源码依据链接（a.srclink），不要只写事件名")
                for r in data_rows:
                    cells = re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
                    if len(cells) >= 2:
                        timing = re.sub(r'<[^>]+>', '', cells[1])
                        hit = [w for w in bad_terms if w in timing]
                        if hit:
                            rep.add("error", a311_line, "event-plain",
                                    "13 触发时机要写大白话（如 请求大模型前 / 工具执行前 / 工具执行后 / "
                                    "一轮对话开始时 / 结束时），不要写内部步骤名：%s" % "、".join(hit))
                            break

    # 10 日志：必须贴出日志格式的一条真实记录（<pre> 里含 "type" 与 "timestamp"）。
    # 只说「JSONL / append-only」不够：读者要知道每行到底存的是消息、事件还是带父指针的树节点。
    seg38 = section("a10")
    if seg38:
        if not re.search(r'<pre[^>]*>(?:(?!</pre>).)*"type"\s*:(?:(?!</pre>).)*(?:"timestamp"|"time")\s*:', seg38, re.S):
            rep.add("error", line_of(text, text.find('id="a10"')), "log-format",
                    "10 日志没有贴出日志样例：<pre> 里要有一条含 \"type\" 与 \"timestamp\" 的真实记录"
                    "（header 一行、entry 一行），并写清字段含义与 entry 的 type 取值")
        # 写入时机：必须用拼合的源码代码块（// 1. // 2. …）+ 写出 entry 的 JSON 对象代码块，不能只给文字表
        if "写入时机" in seg38:
            if "// 1." not in seg38:
                rep.add("warn", line_of(text, text.find('id="a10"')), "log-timing-code",
                        "10 的写入时机没有拼合代码块（// 1. … // 2. …）：贴核心几行真实源码，多段函数拼在同一张代码卡里，不要用文字表格")
            if not re.search(r'<pre class="code[^"]*">\s*\{', seg38, re.S):
                rep.add("warn", line_of(text, text.find('id="a10"')), "log-timing-code",
                        "10 没把写出的 entry 贴成 JSON 对象代码块（<pre class=\"code\"> 里以 { 开头）：不要写成 type:\"message\" 这种散文")
        # 日志写入时序图：10 必须用 render_log_timeline.py 的竖向日志时序图（figure.dia.logtl）
        if not re.search(r'<figure[^>]*class="[^"]*\blogtl\b', seg38):
            rep.add("error", line_of(text, text.find('id="a10"')), "log-timeline",
                    "10 日志没有竖向日志时序图（figure.dia.logtl）：必须用 scripts/render_log_timeline.py 生成，"
                    "中间动作框 + 向下箭头 + 左侧同步/异步写库标注（规范见 references/log-timeline.md）")
        if re.search(r'class="[^"]*\bseq\b', seg38):
            rep.add("error", line_of(text, text.find('id="a10"')), "log-timeline",
                    "10 日志不得用横版时序图（.seq）：改用 render_log_timeline.py 的竖向日志时序图（figure.dia.logtl）")
        # 日志类型目录：10 必须有 render_log_catalog.py 生成的交互区
        if not re.search(r'<div[^>]*class="[^"]*\blogcat\b', seg38) or "lc-item" not in seg38 or "lc-pane" not in seg38:
            rep.add("error", line_of(text, text.find('id="a10"')), "log-catalog",
                    "10 日志缺少日志类型目录交互区（div.logcat，含 lc-item / lc-pane）："
                    "必须用 scripts/render_log_catalog.py 生成，左侧选全部落盘类型、右侧字段结构、变种用 Tab")

    # 3 插件：能力表 3 列（名称下面附源码链接）、真实接口结构块（逐字段上方注释 + 高亮）、
    # 按用途分组的最短联动示例；介入点还必须落到 loop 源码行（文件:行号）。
    seg31 = section("a3")
    if seg31:
        a31_line = line_of(text, text.find('id="a3"'))
        if not re.search(r'[\w./-]+\.(?:ts|tsx|js|mjs|py|go|rs):\d+', seg31):
            rep.add("warn", a31_line, "plugin-loop",
                    "3 插件没有给出 loop 的 `文件:行号`：每个介入点要写出 loop 跑到哪几行时插件被调用、此阶段能改什么")

        # 能力表：能加什么（名称下面附源码链接）/ 怎么加 / 效果与边界，不单独设依据列
        caps = None
        for tm in re.finditer(r"<table\b[^>]*>.*?</table>", seg31, re.S):
            blk = tm.group(0)
            head = re.search(r"<thead>(.*?)</thead>", blk, re.S)
            if head and "能加什么" in head.group(1):
                caps = blk
                break
        if caps is None:
            rep.add("error", a31_line, "plugin-caps",
                    "3 插件没有「插件能加什么」能力表：固定 3 列——能加什么（名称下面附源码链接）/ 怎么加 / 效果与边界；"
                    "用 scripts/render_plugin_caps.py 生成，规范见 references/plugin-chapter.md")
        else:
            head = re.search(r"<thead>(.*?)</thead>", caps, re.S)
            ths = [re.sub(r"<[^>]+>", "", x).strip() for x in
                   re.findall(r"<th[^>]*>(.*?)</th>", head.group(1) if head else "", re.S)]
            if len(ths) != 3 or any(("依据" in x) or ("代码" in x) for x in ths):
                rep.add("error", a31_line, "plugin-caps",
                        "3 插件能力表固定 3 列：能加什么（名称下面附源码链接）、怎么加、效果与边界；不要单独设依据列 / 核心代码列")
            data_rows = re.findall(r"<tr[^>]*>(.*?)</tr>", caps, re.S)[1:]
            if not data_rows:
                rep.add("error", a31_line, "plugin-caps", "3 插件能力表没有数据行")
            for r in data_rows:
                cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
                if len(cells) != 3:
                    rep.add("error", a31_line, "plugin-caps",
                            "3 插件能力表每行固定 3 个单元格：能加什么、怎么加、效果与边界")
                    continue
                if "evt-src" not in cells[0] or 'class="srclink"' not in cells[0]:
                    rep.add("error", a31_line, "plugin-caps",
                            "3 插件能力表要把源码链接（a.srclink）放在第一列名称下面（span.evt-src），不要只写能力名")

        # 真实接口结构块：形如 `Type { 字段... }` 的 pre.code；每个字段上方必须有中文注释且字段高亮
        field_blocks = 0
        for pm in re.finditer(r'<pre class="code[^"]*">(.*?)</pre>', seg31, re.S):
            inner = pm.group(1)
            raw_lines = [ln.strip() for ln in inner.split("\n") if ln.strip()]
            plain_lines = [re.sub(r"<[^>]+>", "", ln).strip() for ln in raw_lines]
            if len(plain_lines) < 3:
                continue
            if not (re.match(r"^[A-Za-z_][\w.]*\s*\{$", plain_lines[0]) and plain_lines[-1] == "}"):
                continue
            body_plain = plain_lines[1:-1]
            if not all(re.match(r"^(?://.*|[A-Za-z_$][\w$]*)$", ln) for ln in body_plain):
                continue
            field_blocks += 1
            raw_body = raw_lines[1:-1]
            ok = True
            for idx, raw in enumerate(raw_body):
                p = re.sub(r"<[^>]+>", "", raw).strip()
                if p.startswith("//"):
                    if 'class="c"' not in raw or not re.search(r"[\u4e00-\u9fff]", p):
                        ok = False
                        break
                else:
                    if idx == 0:
                        ok = False
                        break
                    prev = re.sub(r"<[^>]+>", "", raw_body[idx - 1]).strip()
                    if not prev.startswith("//"):
                        ok = False
                        break
                    if not re.fullmatch(r'<span class="p">[A-Za-z_$][\w$]*</span>', raw):
                        ok = False
                        break
            if not ok:
                rep.add("error", a31_line, "plugin-fields",
                        "3 真实接口结构块要逐字段写中文注释并用高亮：每个字段上一行同缩进的 "
                        '<span class="c">// 注释</span>，字段名包 <span class="p">；用 scripts/render_fields_block.py 生成')
        if field_blocks == 0:
            rep.add("error", a31_line, "plugin-fields",
                    "3 缺真实接口结构块（如 Plugin.Context { ... }）：按 harness 真实类型逐字段列出并注释，"
                    "不要拿自己编的 ctx 对象当接口结构；用 scripts/render_fields_block.py 生成")

        # 按用途分组的最短联动示例：有序列表内至少 3 个 li 各含一段高亮代码块
        example_pres: list[str] = []
        for blk in re.findall(r"<ol[^>]*>(.*?)</ol>", seg31, re.S):
            lis = re.findall(r"<li\b.*?</li>", blk, re.S)
            with_pre = [li for li in lis if re.search(r'<pre class="code[^"]*">', li)]
            if len(with_pre) >= 3:
                for li in with_pre:
                    example_pres.extend(
                        re.findall(r'<pre class="code[^"]*">(.*?)</pre>', li, re.S)
                    )
        if not example_pres:
            rep.add("error", a31_line, "plugin-examples",
                    "3 缺按用途分组的最短联动示例：用有序列表分组（会话与执行 / 注册表编辑 / 事件与数据 / 权限 / 界面交互），"
                    "每组一段最短代码示例，至少 3 组；代码用 scripts/render_code_block.py 生成高亮")
        elif any(not re.search(r'<span class="(?:k|s|c|n|f|p)">', inner) for inner in example_pres):
            rep.add("error", a31_line, "plugin-examples",
                    "3 联动示例代码块没有语法高亮：用 scripts/render_code_block.py 生成带 .k/.s/.c/.n/.f/.p 的 pre.code")

    # 6 提示词：必须写「插件能控制哪些 section」（至少出现插件/extension 字样）
    seg34 = section("a6")
    if seg34 and not re.search(r'插件|extension|plugin', seg34, re.I):
        rep.add("warn", line_of(text, text.find('id="a6"')), "prompt-plugin",
                "6 提示词没写「插件能控制哪些 section」：至少列出 promptSnippet → <tools>、promptGuidelines → <rules> 等入口并配示例代码")

    # 查看器：必须带 data-zoom，否则 atlas.js 不接管
    for m in re.finditer(r'<div class="viewer"([^>]*)>', text):
        if "data-zoom" not in m.group(1):
            rep.add("error", line_of(text, m.start()), "viewer-zoom",
                    "viewer 缺 data-zoom：滚轮/拖动/全屏都不会生效")

    # 有 .viewer 却没有按钮 = atlas.js 没注入，滚轮、拖动、全屏全是死的。
    # 这是确定性错误，不是风格问题，所以按 error 报。
    if 'class="viewer"' in text and "vfs-exit" not in text:
        rep.add("error", 0, "viewer-inject",
                "页面有 .viewer 但没有「退出全屏」按钮：atlas.js 没注入，缩放/拖动/全屏全部不生效。"
                "跑 build_page.py --in/--out 注入")

    # 图内字号：低于 11px 算错。按「一张图」报一次，不逐条报：
    # 一张 2800 宽的外部大图能有 90 个 10.2px 的 <text>，逐条报就把真问题淹了。
    # 同时折算成页面宽（1200）下的等效字号，那个数字才是读者眼睛感受到的大小。
    for blk in re.finditer(r'<svg\b.*?</svg>', text, re.S):
        body = blk.group(0)
        sizes = [float(x) for x in re.findall(r'font-size="([\d.]+)"', body)]
        if not sizes:
            continue
        # viewBox 是「minX minY w h」，宽是第 3 个数；取第 1 个会拿到 0
        vb = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)', body)
        vbw = float(vb.group(1)) if vb else 1200.0
        k = 1200.0 / vbw if vbw else 1.0
        # 判据是等效字号：680 宽画布里的 9px，在 1200 宽的容器里显示成 15.9px，
        # 本来就清楚。只有等效之后仍小于 11px 才算「得放大才看得清」。
        small = [x for x in sizes if x * k < 11]
        if not small:
            continue
        eff = min(small) * k
        rep.add("warn", line_of(text, blk.start()), "svg-font",
                "这张图画布 %.0f 宽，图内最小字号 %.1fpx（页面宽下约 %.1fpx）："
                "要么把字号提到 11px 以上，要么整图交给查看器放大看"
                % (vbw, min(small), eff))

    # ── 以下是 3 新增：密度与「现场」的检查 ─────────────────────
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
    # 字段注释卡（.sxf）的注释行是脚本插的（.l.nt），也算注释；但它天生比普通卡长，
    # 不适用 22 行上限——它的价值就在「字段多、每条都注」，砍短了反而没用。
    sxf_blocks = 0
    for m in re.finditer(r'<figure class="shot sxf">.*?</figure>', text, re.S):
        sxf_blocks += 1
        body = m.group(0)
        spans = re.findall(r'<span class="(l[^"]*)">', body)
        note_lines = sum(1 for c in spans if "nt" in c.split())
        code_lines = len(spans) - note_lines
        if code_lines and note_lines / code_lines < 0.35:
            rep.add("warn", line_of(text, m.start()), "struct-density",
                    "字段注释卡注释密度 %d/%d：每个字段都该有「谁写 / 谁读」两行，"
                    "只注一半，读者还是得自己读代码" % (note_lines, code_lines))
        if code_lines > 60:
            rep.add("warn", line_of(text, m.start()), "struct-size",
                    "字段卡切了 %d 行源码：超过 60 行就该只留关键字段（用 skip 折掉无关行）" % code_lines)

    for body in re.findall(r'<pre class="sx"[^>]*>(.*?)</pre>', text, re.S):
        lines = body.count('<span class="l')
        cmts = body.count('<span class="c">')
        if lines > 22 and '<span class="l nt">' not in body:
            rep.add("warn", 0, "sx-size",
                    "有一张源码卡 %d 行：超过 22 行读者只滚屏，不读代码，用 trim_sx.py 裁到关键分支" % lines)
        if lines >= 6 and cmts / lines < 0.12 and '<span class="l nt">' not in body:
            rep.add("warn", 0, "sx-comment",
                    "有一张源码卡 %d 行只有 %d 条注释：注解写「为什么走这条」，读者才知道哪行是链路" % (lines, cmts))

    # ── 源码链：流程图有环号，就必须有一条把它和代码钉起来的链 ────────
    # 只有流程条 + 一堆孤立的源码卡，读者看到的是「图讲顺序」「卡讲实现」，
    # 但两者之间没有接头：第 3 环到底对应哪张卡？只能自己猜。
    # 按 div 配平切流程条：flow 内部有嵌套 div，用 "</div>\n\n" 切会提前截断，
    # 一条 9 环的流程条只能数到第 1 环。
    flw_nums = []
    for m in re.finditer(r'<div class="flw">', text):
        i = m.start()
        depth = 0
        seg = text[i:i + 20000]
        for t in re.finditer(r'<div\b|</div>', seg):
            depth += 1 if t.group(0) == '<div' else -1
            if depth == 0:
                seg = seg[:t.end()]
                break
        got = [int(n) for n in re.findall(r'class="flw-num">\s*(\d+)\s*<', seg)]
        if got:
            flw_nums.append(got)
    chains = re.findall(r'<div class="sxchain">(.*?)(?=<div class="sxchain">|</article>)', text, re.S)
    chain_nums = [[int(n) for n in re.findall(r'class="sxc-n">\s*(\d+)\s*<', c)] for c in chains]

    has_spine = re.search(r'<div class="spine"', text) is not None
    if flw_nums and not chains and not has_spine:
        rep.add("error", 0, "sx-chain",
                "流程条有环号，但页面既没有源码链 .sxchain、也没有执行链路 .spine："
                "环号对应的代码散在各处，读者只能自己猜「第 3 环是哪张卡」。"
                "用 render_spine.py 做 1.2（简化版主线 + 支线页签）或 render_sxchain.py 做源码链，环号对齐")
    elif chains and flw_nums:
        # 不要求覆盖全部环：有的环没有值得贴的代码（比如「回到 idle」）。
        # 但必须是对应流程图环号的子集，且至少 3 环，否则链太短看不出链路。
        ok = any(set(c) and set(c) <= set(f) and len(c) >= 3
                 for c in chain_nums for f in flw_nums)
        if not ok:
            rep.add("error", 0, "sx-chain",
                    "源码链的环号 %s 不是任何一条流程条环号的子集（且至少 3 环）："
                    "两条线要能互相跳，环号必须来自同一条流程条"
                    % (chain_nums[0] if chain_nums else []))

    # 场景推演：第 1 维的「现场」层，缺了流程条就只是动作清单
    if 'class="scene-cta"' not in text and "sandbox" not in text.lower():
        rep.add("error", 0, "harness-scene",
                "第 1 维没有场景推演入口：用 build_scene.py 生成一页，再用 .scene-cta 链过去")

    # ── 以下三项在 3.1.1 补：都是「生成时能查、事后才暴露」的坑 ─────

    # 组件样式被重写：页面已经在用 atlas 的 .flw / .ns / .viewer，
    # 却又另起一个 style 块把同名类重定义一遍。后定义的一定覆盖 atlas.css，
    # 于是同一个组件在两个页面里栅格、字号、圆角都不一样。
    # 判据按「块」而不是按「全文」：atlas 块里一定有 CSS 变量定义，
    # 数全文出现次数会被 atlas.css 自身的 .flw-box.on 之类带偏。
    COMPONENT = r'\.(flw|flw-[a-z]+|ns|ns-[a-z]+|viewer|vp|qzoom|scene-cta)\s*[{,:]'
    for bi, blk in enumerate(re.findall(r'<style[^>]*>(.*?)</style>', text, re.S), 1):
        if '--line:' in blk and ('.flw-box' in blk or '.viewer' in blk):
            continue  # 这一块就是 atlas.css，允许
        hits = sorted({m.group(1) for m in re.finditer(COMPONENT, blk)})
        if hits:
            rep.add("error", 0, "atlas-rewrite",
                    "第 %d 个 style 块重定义了 atlas 组件 %s：这里的规则会覆盖 atlas.css，"
                    "同一组件在两个页面里长得不一样。改样式请改 assets/atlas.css"
                    % (bi, "、".join("." + h for h in hits[:5])))

    # 流程条的环号：链表里「第 N 环」是正文、源码卡、推演步号三处的接头。
    # 环号断了或重号，读者就没法从流程条跳到对应的卡。
    for ci, raw in enumerate(text.split('<div class="flw">')[1:], 1):
        seg = raw.split('</div>\n\n')[0]
        nums = [int(n) for n in re.findall(r'class="flw-num">\s*(\d+)\s*<', seg)]
        boxes = seg.count('class="flw-box')
        if not nums:
            continue  # 没有环号的流程条交给 flw-density 判
        if len(nums) != boxes:
            rep.add("warn", 0, "flw-number",
                    "第 %d 条流程条有 %d 个主框、只有 %d 个环号：每个主框都要编号，读者才能往下跳"
                    % (ci, boxes, len(nums)))
        want = list(range(1, len(nums) + 1))
        if nums != want:
            rep.add("error", 0, "flw-number",
                    "第 %d 条流程条的环号是 %s，应为 1..%d 连续：断了号，正文里的「第 N 环」就对不上"
                    % (ci, nums, len(nums)))


def check_css_font(text: str, rep: Report) -> None:
    """样式里的字号同样有 11px 下限。

    SVG 的字号由 render_*.py 控制，但流程条、嵌套树这些是 HTML+CSS，
    字号写在 atlas.css 里。只查 SVG 会漏掉这一半，最后两头标准不一样。
    """
    lines = text.splitlines()
    for m in re.finditer(r'font-size://s*([//d.]+)px', text):
        size = float(m.group(1))
        if size >= 11:
            continue
        ln = line_of(text, m.start())
        src = lines[ln - 1] if 0 < ln <= len(lines) else ""
        if 'kf-tag' in src:  # 折叠控件上的小标签，不是图内容
            continue
        rep.add("warn", ln, "css-font",
                "样式里 %.1fpx < 11px：图内小字必须放大才读得清" % size)


def check_topbar(text: str, rep: Report) -> None:
    """顶栏必须是 body 第一块。

    顶栏是 sticky 的，滚到哪儿都在；标题不是。顺序写反（header 在前、nav 在后），
    读者一往下读就没有章节入口了，只能拉回顶部。这条不是审美问题。
    """
    b = text.find("<body")
    if b < 0:
        return
    nav = re.search(r"<nav\b", text[b:])
    head = re.search(r"<header\b", text[b:])
    if not nav or not head:
        return
    if head.start() < nav.start():
        rep.add("error", line_of(text, b + nav.start()), "topbar-first",
                "顶栏写在 <header> 后面：往下读就滚没了。nav 要放在 body 第一块，header 在它下面")


def check_scene_link(path: Path, text: str, rep: Report) -> None:
    """场景入口卡指向的文件必须存在。指向一个没生成的页面，读者点了就是 404。"""
    for m in re.finditer(r'<a class="scene-cta"[^>]*href="([^"]+)"', text):
        href = m.group(1).split('#')[0]
        if not href or href.startswith(('http', '//', 'mailto:')):
            continue
        target = (path.parent / href).resolve()
        if not target.exists():
            rep.add("error", line_of(text, m.start()), "scene-link",
                    "场景入口卡指向 %s，但这个文件不存在：先跑 build_scene.py 生成" % href)
            continue
        body = target.read_text(encoding="utf-8", errors="replace")
        if '"tab":' not in body:
            rep.add("error", line_of(text, m.start()), "scene-link",
                    "%s 不是 build_scene.py 的产物：没有场景数据，点进去是一张空页" % href)
            continue
        steps = body.count('"title":')
        if steps < 8:
            rep.add("warn", line_of(text, m.start()), "scene-steps",
                    "%s 只有 %d 步：少于 8 步看不出结构怎么变，补到 10–14 步" % (href, steps))


def check_scene_kinds(path: Path, text: str, rep: Report) -> None:
    """推演页的场景数不能只有一个。

    只讲「一条消息」是走马观花：循环真正的分支在工具调用与上下文压缩上，
    这两条不讲，读者遇到「为什么会话越跑越慢」「为什么改完文件模型还记得」就答不上来。
    """
    # build_scene 产物用 scn-tabs；早期手写的沙盘用 scens，两者都要按同一把尺子量
    anchor = 'id="scn-tabs"' if 'id="scn-tabs"' in text else ('id="scens"' if 'id="scens"' in text else "")
    if not anchor:
        return
    kinds = re.findall(r'["\']?kind["\']?\s*:\s*["\']([a-z][a-z\-]*)["\']', text)
    tabs = len(re.findall(r'["\']?tab["\']?\s*:', text))
    line = line_of(text, text.find(anchor))
    if tabs < 3:
        rep.add("error", line, "scene-kinds",
                "推演页只有 %d 个场景：少于 3 个，读者只看到主路径，看不到工具调用与上下文压缩" % tabs)
    missing = [k for k in ("turn", "tool", "compact") if k not in kinds]
    if missing:
        rep.add("error", line, "scene-kinds",
                "推演页缺场景 kind：%s（turn = 一条消息、tool = 一次工具调用、compact = 一次上下文压缩）"
                % " / ".join(missing))


def check_scene_back(path: Path, text: str, rep: Report) -> None:
    """推演页是独立文件，必须自己能回图集。

    读者是从 `.scene-cta` 点进来的，同标签页；没有返回按钮就只能按浏览器后退，
    而浏览器后退在有锚点跳转时不一定回到原来那一条流程条。所以这条按 error 拦。
    """
    if 'id="scn-tabs"' not in text:
        return
    for m in re.finditer(r"<a\b[^>]*>", text):
        tag = m.group(0)
        if "scn-back" not in tag:
            continue
        hm = re.search(r'href="([^"]*)"', tag)
        href = (hm.group(1) if hm else "").strip()
        if not href or href.startswith(("#", "javascript:", "void")):
            rep.add("error", line_of(text, m.start()), "scene-back",
                    "回图集按钮的 href 是 %r：点了停在原地" % href)
            return
        if href.startswith(("http://", "https://")):
            return
        target = (path.parent / href.split("#")[0]).resolve()
        if not target.exists():
            rep.add("error", line_of(text, m.start()), "scene-back",
                    "回图集按钮指向 %s，但这个文件不存在：读者点进去是 404" % href)
        return
    rep.add("error", 0, "scene-back",
            "推演页没有回图集的按钮（.scn-back）：读者点进来只能靠浏览器后退")


def check_sx_cn(text: str, rep: Report) -> None:
    """源码卡里的注释一律中文。

    代码保留原文（标识符、关键字），注释是给人读的：读者能把 `while` 当符号跳过去，
    但跳到一段英文散文就得停下来翻译。源码里的英文注释要在切片时译成中文，
    行号仍然是原文行号，回查不受影响。每张卡报一条，不逐行刷屏。
    """
    for m in re.finditer(r'<pre class="sx"[^>]*>(.*?)</pre>', text, re.S):
        bad: list[str] = []
        for c in re.findall(r'<span class="c">(.*?)</span>', m.group(1), re.S):
            words = re.findall(r"[A-Za-z]{2,}", html.unescape(re.sub(r"<[^>]+>", "", c)))
            if words:
                bad.append(words[0])
        if bad:
            rep.add("error", line_of(text, m.start()), "sx-cn",
                    "源码卡的注释还是英文（%s）：读中文图集的人到这儿要切一次语言，"
                    "切片时把它译成中文，行号不动" % "、".join(list(dict.fromkeys(bad))[:3]))


def check_nav_scene(text: str, rep: Report) -> None:
    """推演页的入口必须常驻顶栏。

    正文里的 `.scene-cta` 是一张卡，滚过去就看不见了；读者读到一半想「把这一节走一遍」，
    得先往上翻回那一节。顶栏是 sticky 的，把入口放那里，任何位置都能一步跳过去。
    """
    cta = re.search(r'<a[^>]*class="scene-cta"[^>]*>', text)
    if not cta:
        return
    hm = re.search(r'href="([^"]+)"', cta.group(0))
    if not hm:
        return
    href = hm.group(1).split("#")[0]
    nav = re.search(r"<nav\b.*?</nav>", text, re.S)
    if not nav:
        return
    if href and href not in nav.group(0):
        rep.add("error", line_of(text, cta.start()), "nav-scene",
                "顶栏没有指向推演页（%s）的入口：它在正文深处，读者滚动后就找不到" % href)


def check_sxf_cn(text: str, rep: Report) -> None:
    """字段注释卡里的注释必须全是中文。

    源码是英文的，字段卡的注释就是把那几行译成中文。夹一个英文单词，
    读者就得在两种语言之间切一次；夹一串，这张卡就退化成「又看了一遍源码」。
    字段名不用抄——它就在注释的下一行。按卡聚合报一条，免得一个字段一条刷屏。
    """
    for m in re.finditer(r'<figure class="shot sxf">.*?</figure>', text, re.S):
        body = m.group(0)
        notes = [re.sub(r"<[^>]+>", "", x) for x in
                 re.findall(r'<span class="l[^"]*\bnt\b[^"]*">(.*?)</span>', body, re.S)]
        notes = [re.sub(r"^\s*//\s*", "", html.unescape(n)).strip() for n in notes]
        cap = re.search(r"<figcaption>(.*?)</figcaption>", body, re.S)
        if cap:
            notes.append(re.sub(r"<[^>]+>", "", html.unescape(cap.group(1))))
        words = list(dict.fromkeys(
            w for n in notes for w in re.findall(r"[A-Za-z]{2,}", n)
        ))
        if words:
            rep.add("warn", line_of(text, m.start()), "sxf-cn",
                    "字段卡注释夹带英文「%s」：注释一律中文直译，字段名不用抄（就在下一行），"
                    "术语也要译——读者是来跳过读源码的" % "、".join(words[:4]))


def check_tools_inventory(text: str, rep: Report) -> None:
    """工具章必须有「内置工具分类及其数目」清单卡（figure.tinv）。

    读者判断一个 harness 的工具面，第一个问题是「给了模型哪些工具、各几个、默认开几个」。
    只写「支持很多工具」或只讲审批，数字就悬空了。这条既查「有没有」，
    也重算一遍个数：行内个数必须等于该行列出的工具名个数，合计必须等于各行之和——
    手改列表忘了改数字，是这类卡片最常见的错。
    """
    m = re.search(r'<h3[^>]*\bid="a4"', text)
    if not m:
        # 锚点被改过名时，退回到「工具」二字的标题上，别把合规页面放过
        for cand in re.finditer(r"<h3[^>]*>.*?</h3>", text, re.S):
            if "工具" in re.sub(r"<[^>]+>", "", cand.group(0)):
                m = cand
                break
    if not m:
        return
    rest = text[m.start():]
    nxt = re.search(r'<h3[^>]*\bid="|</article>', rest[10:])
    seg = rest[:nxt.start() + 10] if nxt else rest
    line = line_of(text, m.start())

    fig = re.search(r'<figure class="tinv"[^>]*>.*?</figure>', seg, re.S)
    if not fig:
        rep.add("error", line, "tools-inventory",
                "工具章没有「内置工具分类及其数目」清单卡（figure.tinv）："
                "工具给了哪些、各几个、默认开几个都没数；用 render_tools.py 生成")
        return
    body = fig.group(0)

    total_attr = re.search(r'data-total="(\d+)"', body)
    if not total_attr:
        rep.add("error", line, "tools-inventory", "figure.tinv 缺 data-total：合计要能被脚本重算核对")
        return
    total = int(total_attr.group(1))

    tbl = re.search(r'<table[^>]*class="[^"]*\btinv-t\b[^"]*"[^>]*>(.*?)</table>', body, re.S)
    if not tbl:
        rep.add("error", line, "tools-inventory", "figure.tinv 里没有 table.tinv-t 明细表")
        return
    tb = re.search(r"<tbody>(.*?)</tbody>", tbl.group(1), re.S)
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tb.group(1) if tb else "", re.S)
    if not rows:
        rep.add("error", line, "tools-inventory", "工具清单 tbody 是空的")
        return

    # 新格式：每个工具一行，分类格用 rowspan 合并；首行 3 格（分类 / 工具 / 说明），其余行 2 格（工具 / 说明）。
    i = 0
    s_sum = 0
    cat_count = 0
    while i < len(rows):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", rows[i], re.S)
        if len(tds) != 3 or 'class="tinv-cat"' not in rows[i]:
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行应为分类首行（分类格 rowspan + 工具 + 说明）" % (i + 1))
            return
        cat_html = tds[0]
        cat = re.sub(r"<[^>]+>", "", cat_html).strip()
        if not re.search(r"[\u4e00-\u9fff]", cat):
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行分类名「%s」没有中文：分类名写中文，标识符放反引号里" % (i + 1, cat))
        m_n = re.search(r'rowspan="(\d+)"', rows[i])
        if not m_n:
            rep.add("error", line, "tools-inventory", "工具清单第 %d 行分类格缺 rowspan" % (i + 1))
            return
        n = int(m_n.group(1))
        cnt_m = re.search(r"(\d+)\s*个", re.sub(r"<[^>]+>", "", cat_html))
        if cnt_m and int(cnt_m.group(1)) != n:
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行分类格写 %s 个，但 rowspan 是 %d" % (i + 1, cnt_m.group(1), n))
        cat_count += 1
        if i + n > len(rows):
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行 rowspan=%d 超出表格行数" % (i + 1, n))
            return
        for j in range(n):
            row_tds = re.findall(r"<td[^>]*>(.*?)</td>", rows[i + j], re.S)
            need = 3 if j == 0 else 2
            if len(row_tds) != need:
                rep.add("error", line, "tools-inventory",
                        "工具清单第 %d 行应为 %d 格（工具 + 说明）" % (i + j + 1, need))
                continue
            tool_html, desc_html = row_tds[-2], row_tds[-1]
            codes = re.findall(r"<code>([^<]+)</code>", tool_html)
            if len(codes) != 1:
                rep.add("error", line, "tools-inventory",
                        "工具清单第 %d 行工具格应只有一个 <code> 工具名" % (i + j + 1))
            desc = re.sub(r"<[^>]+>", "", desc_html).strip()
            if not desc or not re.search(r"[\u4e00-\u9fff]", desc):
                rep.add("error", line, "tools-inventory",
                        "工具清单第 %d 行缺中文一句话说明" % (i + j + 1))
            s_sum += 1
        i += n

    if cat_count < 3:
        rep.add("error", line, "tools-inventory",
                "工具清单只分了 %d 类：至少 3 类，一类两三个工具不成其为「分类」" % cat_count)
    if s_sum != total:
        rep.add("error", line, "tools-inventory",
                "工具清单合计写 %d，实际列了 %d 个工具：改列表时忘了改总数" % (total, s_sum))

    foot = re.search(r"<tfoot>(.*?)</tfoot>", tbl.group(1), re.S)
    if not foot:
        rep.add("error", line, "tools-inventory", "工具清单缺合计行（tfoot）：读者要一眼看到总数")
    else:
        fn = re.sub(r"<[^>]+>", " ", foot.group(1))
        nums = [int(x) for x in re.findall(r"\b\d+\b", fn)]
        if total not in nums:
            rep.add("error", line, "tools-inventory", "工具清单合计行里没有总数 %d" % total)

    modes = re.search(r'<table[^>]*class="[^"]*\btinv-m\b[^"]*"[^>]*>(.*?)</table>', body, re.S)
    if modes:
        mhead = re.search(r"<thead>(.*?)</thead>", modes.group(1), re.S)
        head_cells = re.findall(r"<th[^>]*>", mhead.group(1) if mhead else "")
        ncols = len(head_cells)
        if ncols not in (3, 4):
            rep.add("error", line, "tools-inventory", "模式对照表头应为 3 或 4 列")
        mtb = re.search(r"<tbody>(.*?)</tbody>", modes.group(1), re.S)
        for i, row in enumerate(re.findall(r"<tr[^>]*>(.*?)</tr>", mtb.group(1) if mtb else "", re.S), 1):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(tds) != ncols:
                rep.add("error", line, "tools-inventory",
                        "模式对照第 %d 行有 %d 格，表头是 %d 列" % (i, len(tds), ncols))
                continue
            if ncols == 4:
                num_txt = re.sub(r"<[^>]+>", "", tds[2]).strip()
                if not num_txt.isdigit():
                    rep.add("error", line, "tools-inventory", "模式对照第 %d 行入口数「%s」不是数字" % (i, num_txt))


def check_spine(text: str, rep: Report) -> None:
    """div.spine（简化版主线 + 支线页签）。一页可以有多个 spine，各自用自己的 .spine-data 校验。

    只查「点一下就会坏」的四件事：静态「主要流程」页签与面板在不在；配套的样式 / 脚本在不在；
    每个 a.xref 的 data-fn 能不能被本 spine 的 .spine-data 里的支链接住；有没有残留的 {{id}} 标记。
    """
    positions = [m.start() for m in re.finditer(r'<div class="spine"', text)]
    if not positions:
        return
    has_style = '<style id="spine-style">' in text or '<style id="spine-css">' in text
    has_js = '<script id="spine-js">' in text or (
        'spine-data' in text and 'addEventListener("contextmenu"' in text)
    for idx, pos in enumerate(positions):
        end = positions[idx + 1] if idx + 1 < len(positions) else len(text)
        chunk = text[pos:end]
        line = line_of(text, pos)
        if not has_style or not has_js:
            rep.add("error", line, "spine-assets",
                    "div.spine 缺配套的样式块（#spine-style / #spine-css）或交互脚本（#spine-js）："
                    "页签点不开 / 没有样式。用 scripts/render_spine.py 生成完整片段，不要只手写 div")
        if 'class="spine-tab main' not in chunk or 'class="spine-pane active" data-pane="main"' not in chunk:
            rep.add("error", line, "spine-shape",
                    "div.spine 缺静态的「主要流程」页签或它的面板"
                    "（.spine-tab.main / .spine-pane.active[data-pane=main]）：点开门支线后切不回去")
        pane = re.search(
            r'<section class="spine-pane active" data-pane="main"[^>]*>(.*?)</section>', chunk, re.S)
        if pane:
            if "{{" in pane.group(1) or "}}" in pane.group(1):
                rep.add("error", line, "spine-xref",
                        "主线里还有没替换的 {{…}} 标记：xref 用了不存在的 id，或手写漏了替换")
            if not re.search(r'class="xref"[^>]*data-fn="', pane.group(1)):
                rep.add("warn", line, "spine-links",
                        "主线里一个跳转支线都没有：runStep / SessionStep.attempt / advanceToStep 这类大块"
                        "应该只写带下划线的名字，点开看支线")
        m = re.search(
            r'<script type="application/json" (?:class="spine-data"|id="spine-data")>(.*?)</script>',
            chunk, re.S)
        if not m:
            rep.add("error", line, "spine-data", "div.spine 缺 .spine-data 的 JSON：支线打不开")
            continue
        try:
            data = json.loads(m.group(1).replace("<\\/", "</"))
        except Exception as exc:  # noqa: BLE001
            rep.add("error", line_of(text, pos + m.start()), "spine-data", "spine-data 不是合法 JSON：%s" % exc)
            continue
        if not isinstance(data, dict) or not data:
            rep.add("error", line_of(text, pos + m.start()), "spine-data", "spine-data 里没有任何支线")
            continue
        for bid, b in data.items():
            miss = [f for f in ("title", "file", "range", "html") if not isinstance(b, dict) or not b.get(f)]
            if miss:
                rep.add("error", line_of(text, pos + m.start()), "spine-meta",
                        "支线 %s 缺字段 %s：每条支线都要有 title / file / range / rows" % (bid, "、".join(miss)))
                continue
            if 'class="fn-head"' not in b["html"]:
                rep.add("error", line_of(text, pos + m.start()), "spine-meta",
                        "支线 %s 缺 .fn-head（函数名 + 真实文件 · 行区间）" % bid)
            if "{{" in b["html"] or "}}" in b["html"]:
                rep.add("error", line_of(text, pos + m.start()), "spine-xref",
                        "支线 %s 里还有没替换的 {{…}} 标记" % bid)
        outside = re.sub(r"<script\b.*?</script>", "", chunk[:m.start()] + chunk[m.end():], flags=re.S)
        xrefs = set(re.findall(r'class="xref"[^>]*data-fn="([^"]+)"', outside))
        for b in data.values():
            if isinstance(b, dict):
                xrefs |= set(re.findall(r'class="xref"[^>]*data-fn="([^"]+)"', str(b.get("html", ""))))
        missing = sorted(x for x in xrefs if x not in data)
        if missing:
            rep.add("error", line, "spine-xref",
                    "有跳转指向不存在的支线：%s（data-fn 与 branches 的 id 对不上）" % "、".join(missing[:8]))


def _check_explorer_prompts(nid: str, html: str, add) -> None:
    """explorer 条目里的提示词块：槽位编号必须与紧随其后的 .ex-notes 编号一一对应。"""
    for m in re.finditer(r'<pre class="code ex-prompt">(.*?)</pre>', html, re.S):
        body = m.group(1)
        if "[[" in body or "]]" in body:
            add("error", "explorer-slot", "条目 %s 的提示词块残留 [[…]]：槽位没有替换" % nid)
        sups = sorted(set(re.findall(r'<span class="ex-slot">.*?<sup>(\d+)</sup></span>', body, re.S)), key=int)
        after = html[m.end():]
        notes = re.match(r'\s*<ol class="ex-notes">(.*?)</ol>', after, re.S)
        if sups:
            if not notes:
                add("error", "explorer-slot",
                    "条目 %s 的提示词块有 .ex-slot 槽位，却没有紧跟的 .ex-notes 编号说明" % nid)
                continue
            nums = sorted(re.findall(r'<li><b>(\d+)</b>', notes.group(1)), key=int)
            if sups != nums:
                add("error", "explorer-slot",
                    "条目 %s 槽位编号 [%s] 与说明编号 [%s] 不一致：每个黄色槽位都要有同编号的说明"
                    % (nid, ", ".join(sups), ", ".join(nums)))
        elif notes:
            add("error", "explorer-slot",
                "条目 %s 有 .ex-notes 却没有带编号的 .ex-slot 槽位（说明失去了标注对象）" % nid)


def check_explorer(text: str, rep: Report) -> None:
    """div.explorer（左选右看查看器：左目录 + 右详情 + 可选场景 / 提示词槽位标注）。

    查：配套样式与脚本在不在；左右骨架在不在；.ex-data JSON 合法且条目 / 场景 / default 自洽；
    左栏 data-node 与 nodes 双向对得上；提示词块槽位编号与 .ex-notes 一一对应；条目有没有出处。
    """
    mroot = re.search(r'<div\b[^>]*class="[^"]*\bexplorer\b[^"]*"[^>]*>', text)
    if not mroot:
        return
    line = line_of(text, mroot.start())
    if '<style id="explorer-style">' not in text or '<script id="explorer-js">' not in text:
        rep.add("error", line, "explorer-assets",
                "div.explorer 缺配套的样式块（#explorer-style）或交互脚本（#explorer-js）："
                "左栏点不动 / 没样式。用 scripts/render_explorer.py 生成完整片段，不要只手写 div")
    if 'class="ex-side"' not in text or 'class="ex-main"' not in text or 'class="ex-detail"' not in text:
        rep.add("error", line, "explorer-shape",
                "div.explorer 缺双栏骨架（.ex-side 左目录 / .ex-main 右栏 / .ex-detail 详情容器）："
                "左选右看排不出来")
    buttons = re.findall(r'<button\b[^>]*class="ex-item[^"]*"[^>]*data-node="([^"]+)"', text)
    if not buttons:
        rep.add("error", line, "explorer-shape",
                "div.explorer 左栏没有任何 .ex-item[data-node] 条目：左边没得选")
    datas = re.findall(r'<script type="application/json" class="ex-data">(.*?)</script>', text, re.S)
    if not datas:
        rep.add("error", line, "explorer-data", "div.explorer 缺 .ex-data JSON：条目详情与场景都没有")
        return

    all_nodes: dict[str, str] = {}
    all_scenes: dict[str, object] = {}

    def add(level: str, code: str, msg: str) -> None:
        rep.add(level, line, code, msg)

    for raw in datas:
        try:
            data = json.loads(raw.replace("<\\/", "</"))
        except Exception as exc:  # noqa: BLE001
            rep.add("error", line, "explorer-data", "ex-data 不是合法 JSON：%s" % exc)
            continue
        nodes = data.get("nodes") if isinstance(data, dict) else None
        if not isinstance(nodes, dict) or not nodes:
            add("error", "explorer-data", "ex-data.nodes 为空：没有任何条目详情")
            continue
        default = data.get("default")
        if default not in nodes:
            add("error", "explorer-data", "ex-data.default=%r 不在 nodes 里：初始选中落空" % default)
        for nid, node in nodes.items():
            html = node.get("html") if isinstance(node, dict) else None
            if not isinstance(html, str) or not html.strip():
                add("error", "explorer-node", "条目 %s 没有渲染好的 html" % nid)
                continue
            all_nodes[nid] = html
            if "<h4>" not in html or 'class="ex-sum"' not in html:
                add("error", "explorer-node", "条目 %s 缺 <h4> 标题或 .ex-sum 摘要：右栏头部不完整" % nid)
            _check_explorer_prompts(nid, html, add)
            if 'class="ex-srcs"' not in html:
                add("warn", "explorer-src",
                    "条目 %s 没有出处链接（.ex-srcs）：读者回查不到文件:行号" % nid)
        scenes = data.get("scenes") or {}
        if isinstance(scenes, dict):
            for sid, sc in scenes.items():
                tgt = sc.get("target") if isinstance(sc, dict) else None
                if tgt not in nodes:
                    add("error", "explorer-scene",
                        "场景 %s 的 target=%r 在 nodes 里没有对应条目" % (sid, tgt))
                all_scenes[sid] = tgt

    if all_nodes:
        missing = [b for b in buttons if b not in all_nodes]
        if missing:
            add("error", "explorer-node",
                "左栏条目 data-node 在 nodes 里没有详情：%s" % "、".join(missing[:8]))
        orphan = sorted(k for k in all_nodes if k not in buttons)
        if orphan:
            add("error", "explorer-node",
                "nodes 里有条目没出现在左栏（孤儿条目）：%s" % "、".join(orphan[:8]))
    scene_btns = re.findall(r'<button\b[^>]*class="ex-scene[^"]*"[^>]*data-scene="([^"]+)"', text)
    for sid in scene_btns:
        if sid not in all_scenes:
            add("error", "explorer-scene",
                "场景按钮 data-scene=%r 在 ex-data.scenes 里没有定义" % sid)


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
    check_topbar(text, rep)
    check_anchors(text, rep, dynamic)
    check_toc(text, rep, dynamic)
    check_numbering(text, rep)
    check_markdown(text, rep)
    check_sx(text, rep, sx_max)
    check_svg(text, rep)
    check_css_font(text, rep)
    check_scene_link(path, text, rep)
    check_scene_kinds(path, text, rep)
    check_scene_back(path, text, rep)
    check_sx_cn(text, rep)
    check_nav_scene(text, rep)
    check_sxf_cn(text, rep)
    check_src_refs(text, rep)
    check_spine(text, rep)
    check_explorer(text, rep)
    if harness:
        check_harness(text, rep)
        check_tools_inventory(text, rep)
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
