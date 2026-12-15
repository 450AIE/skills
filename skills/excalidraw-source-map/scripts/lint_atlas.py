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
    dims = ["3.1", "3.2", "3.3", "3.4", "3.5", "3.6", "3.7", "3.8", "3.9", "3.10", "3.11"]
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

    # 执行链路：全文要有流程条，且第 1 维那一节里要有。
    # 按维度锚点（a31）定位，不按章节名（trace）：同一条链路在不同页面里
    # 可能被放成「总览」「链路」「专题」，写死锚点就会把合规页面判成缺图。
    def has_flw(seg: str) -> bool:
        return 'class="flw' in seg

    if not has_flw(text):
        rep.add("error", 0, "harness-flow", "全文没有一条 .flw 流程条：读者只能先啃源码")
    else:
        first = section("a31") or section("trace")
        if first and not has_flw(first):
            rep.add("error", line_of(text, text.find('id="a31"') if 'id="a31"' in text else 0),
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

    # 3.1–3.10 每一维：至少有一条流程条或一张时序图
    for i in range(31, 312):
        sid = "a%d" % i
        seg = section(sid)
        if not seg:
            continue
        # 这一项的目的是「不许某维纯文字」。所以流程条、时序图、时间线、
        # 以及任何内联 SVG / 图卡都算数；只查类名会把自绘的图判成没有图。
        if not re.search(r'class="(flw|seq|tl)|<svg\b|<figure\b', seg):
            line = line_of(text, text.find('id="%s"' % sid))
            rep.add("error", line, "harness-visual",
                    "%s 这一维没有任何图：纯文字读者只能先啃源码，补一条流程条或一张时序图" % sid)

    # 源码入口：每一维（1、2、3.1–3.10）开头都要有 .src-entry 块，列 1–5 条「符号 — 路径:行号」。
    # 光有源码切片不够：切片说明「这段怎么跑」，入口回答「这一维从哪个函数读起」。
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
    for i in range(31, 312):
        sid = "a%d" % i
        seg = section(sid)
        if seg and not _has_src_entry(seg):
            rep.add("error", line_of(text, text.find('id="%s"' % sid)), "src-entry",
                    "%s 这一维没有「源码入口」（.src-entry）：节首列 1–5 条「符号 — 路径:行号」；"
                    "日志这类分散的维度要分开列写日志的函数与日志记录类 / 结构" % sid)

    # 3.11 事件时机：必须有一张事件名录表（table.evt-table），逐条列 事件名 / 触发时机 / 核心代码 / 作用
    seg311 = section("a311")
    if seg311 and 'evt-table' not in seg311:
        rep.add("error", line_of(text, text.find('id="a311"')), "event-catalog",
                "3.11 事件时机没有事件名录表（table.evt-table）：逐条列 事件名 / 触发时机（loop 哪一步）/ 核心代码 / 作用（能改 / 能拦 / 只通知）")

    # 3.8 日志：必须贴出日志格式的一条真实记录（<pre> 里含 "type" 与 "timestamp"）。
    # 只说「JSONL / append-only」不够：读者要知道每行到底存的是消息、事件还是带父指针的树节点。
    seg38 = section("a38")
    if seg38:
        if not re.search(r'<pre[^>]*>(?:(?!</pre>).)*"type"\s*:(?:(?!</pre>).)*"timestamp"\s*:', seg38, re.S):
            rep.add("error", line_of(text, text.find('id="a38"')), "log-format",
                    "3.8 日志没有贴出日志样例：<pre> 里要有一条含 \"type\" 与 \"timestamp\" 的真实记录"
                    "（header 一行、entry 一行），并写清字段含义与 entry 的 type 取值")
        # 写入时机：必须用拼合的源码代码块（// 1. // 2. …）+ 写出 entry 的 JSON 对象代码块，不能只给文字表
        if "写入时机" in seg38:
            if "// 1." not in seg38:
                rep.add("warn", line_of(text, text.find('id="a38"')), "log-timing-code",
                        "3.8 的写入时机没有拼合代码块（// 1. … // 2. …）：贴核心几行真实源码，多段函数拼在同一张代码卡里，不要用文字表格")
            if not re.search(r'<pre class="code[^"]*">\s*\{', seg38, re.S):
                rep.add("warn", line_of(text, text.find('id="a38"')), "log-timing-code",
                        "3.8 没把写出的 entry 贴成 JSON 对象代码块（<pre class=\"code\"> 里以 { 开头）：不要写成 type:\"message\" 这种散文")

    # 3.1 插件：介入点必须落到 loop 源码行（文件:行号），只写「工具执行前」不算
    seg31 = section("a31")
    if seg31 and not re.search(r'[\w./-]+\.(?:ts|tsx|js|mjs|py|go|rs):\d+', seg31):
        rep.add("warn", line_of(text, text.find('id="a31"')), "plugin-loop",
                "3.1 插件没有给出 loop 的 `文件:行号`：每个介入点要写出 loop 跑到哪几行时插件被调用、此阶段能改什么")

    # 3.4 提示词：必须写「插件能控制哪些 section」（至少出现插件/extension 字样）
    seg34 = section("a34")
    if seg34 and not re.search(r'插件|extension|plugin', seg34, re.I):
        rep.add("warn", line_of(text, text.find('id="a34"')), "prompt-plugin",
                "3.4 提示词没写「插件能控制哪些 section」：至少列出 promptSnippet → <tools>、promptGuidelines → <rules> 等入口并配示例代码")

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

    if flw_nums and not chains:
        rep.add("error", 0, "sx-chain",
                "流程条有环号，但页面没有一条源码链：%d 个环号对应的代码散在各处，"
                "读者只能自己猜「第 3 环是哪张卡」。用 render_sxchain.py 做一条，环号对齐" % len(flw_nums))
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
    m = re.search(r'<h3[^>]*\bid="a32"', text)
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
    if len(rows) < 3:
        rep.add("error", line, "tools-inventory",
                "工具清单只分了 %d 类：至少 3 类，一类两三个工具不成其为「分类」" % len(rows))
        return

    s_sum = 0
    for i, row in enumerate(rows, 1):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(tds) < 4:
            rep.add("error", line, "tools-inventory", "工具清单第 %d 行少于 4 格（分类 / 工具 / 个数 / 来源）" % i)
            continue
        cat = re.sub(r"<[^>]+>", "", tds[0]).strip()
        if not re.search(r"[\u4e00-\u9fff]", cat):
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行分类名「%s」没有中文：分类名写中文，标识符放反引号里" % (i, cat))
        codes = len(re.findall(r"<code>", tds[1]))
        num_txt = re.sub(r"<[^>]+>", "", tds[2]).strip()
        if not num_txt.isdigit():
            rep.add("error", line, "tools-inventory", "工具清单第 %d 行个数「%s」不是数字" % (i, num_txt))
            continue
        n = int(num_txt)
        if n != codes:
            rep.add("error", line, "tools-inventory",
                    "工具清单第 %d 行写 %d 个，但列了 %d 个工具名：数字与列表对不上" % (i, n, codes))
        s_sum += n

    if s_sum != total:
        rep.add("error", line, "tools-inventory",
                "工具清单合计写 %d，各行相加是 %d：改列表时忘了改总数" % (total, s_sum))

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
        mtb = re.search(r"<tbody>(.*?)</tbody>", modes.group(1), re.S)
        for i, row in enumerate(re.findall(r"<tr[^>]*>(.*?)</tr>", mtb.group(1) if mtb else "", re.S), 1):
            tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            if len(tds) < 4:
                rep.add("error", line, "tools-inventory", "模式对照第 %d 行少于 4 格" % i)
                continue
            num_txt = re.sub(r"<[^>]+>", "", tds[2]).strip()
            if not num_txt.isdigit():
                rep.add("error", line, "tools-inventory", "模式对照第 %d 行入口数「%s」不是数字" % (i, num_txt))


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
