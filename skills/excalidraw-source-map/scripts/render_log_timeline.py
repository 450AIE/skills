#!/usr/bin/env python3
"""日志写入时序图：把「动作 → 同步/异步写什么日志」画成竖向链路。

这是 3.8 日志章节「写入时机」可视化的唯一指定样式，输出 `figure.dia.logtl`：
中间一列圆角动作框自上而下排开，框间用向下箭头连接；箭头左侧用引线标注
该步之后发生的日志写入（暖色＝同步写库、蓝字＝异步广播且不落库），右侧不放说明栏。
开头必须先有一句话与短语说明「日志是同步、异步还是混合，以及分别出现在什么时候」。

用法
----
    python scripts/render_log_timeline.py --in ana/log_timeline.json --out ana/log_timeline.html

输入 JSON
---------
    {
      "title": "一轮对话里，日志什么时候同步写、什么时候异步发",
      "legend": "暖色字＝同步写库（等事务提交完才继续）　蓝字＝异步广播（易失事件，不写库）",
      "aria_label": "一轮对话里日志同步与异步写入的竖向链路图",
      "caption": "图注",
      "end": "空闲 · 等下一次消息",
      "steps": [
        {
          "title": "用户发消息（进消息队列）",
          "sub": "还没开始跑模型",
          "edge": [
            {"kind": "sync", "text": "同步写库：`session.inbox.enqueued`"},
            {"kind": "muted", "text": "写进消息队列 `session_inbox`，提交完才给回执"}
          ]
        }
      ]
    }

约定
----
* `steps` 每一项是一个动作框；`edge` 是该框下方箭头的标注行（可省略）。
* 反引号包住的事件名 / 表名 / 字段名自动转成等宽字体：正文 >= 13.5px 时字号小 1.4px。
* `kind`: `sync`（暖色 #9c4f3c，首行默认加粗）| `muted`（灰 #4b5563）| `async`（蓝 #2f6f9f，只广播不落库）。
* `size` 省略时：首行 14px、其余 13px；`strong` 省略时：首行 sync 为 600。
* 所有标注必须放左侧（x=440 右对齐），不要写在最右侧；事件同步写库与异步广播要分开写清。
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

# ── 固定视觉参数：改这里等于改全站日志时序图样式 ─────────────────────────
VB_W = 1120
FRAME_X, FRAME_Y, FRAME_W = 24, 16, 1072
FRAME_RX = 8
TITLE_Y, LEGEND_Y = 46, 72

FIRST_TOP = 100
BOX_X, BOX_W, BOX_H, BOX_RX = 480, 360, 66, 16
GAP = 96
BOX_FILL, BOX_STROKE, BOX_STROKE_W = "#f8fafc", "#c3cedb", 1.6
TITLE_FILL, NUM_FILL, SUB_FILL = "#1f2329", "#4a6d91", "#646a73"

AXIS_X = 660
ANNOT_X = 440
LEADER_START_X, LEADER_END_X = 452, 653
ARROW_COLOR, LEADER_COLOR = "#7d8a99", "#9aa5b1"
LINE_HEIGHT = 20

COLORS = {
    "sync": "#9c4f3c",
    "muted": "#4b5563",
    "async": "#2f6f9f",
}

END_W, END_H, END_RX = 160, 36, 18
END_FILL, END_STROKE, END_TEXT = "#f7f8fa", "#dfe3e8", "#646a73"


def fmt_size(v: float) -> str:
    return f"{v:g}"


def render_inline(text: str, size: float) -> str:
    """把 `反引号` 里的内容渲染成等宽 tspan，其余文本做 HTML 转义。"""
    parts = text.split("`")
    out: list[str] = []
    for idx, part in enumerate(parts):
        esc = html.escape(part, quote=False)
        if idx % 2 == 1:
            attrs = 'font-family="Consolas, monospace"'
            if size >= 13.5:
                attrs += f' font-size="{fmt_size(size - 1.4)}"'
            out.append(f"<tspan {attrs}>{esc}</tspan>")
        else:
            out.append(esc)
    return "".join(out)


def render(doc: dict) -> str:
    steps = doc.get("steps") or []
    if not steps:
        raise ValueError("steps 不能为空")
    end = doc.get("end", "空闲 · 等下一次消息")
    n = len(steps)

    # 先算纵向坐标：每个动作框 top/bottom 与后面那根箭头的起止、中点
    tops = [FIRST_TOP + i * (BOX_H + GAP) for i in range(n)]
    bottoms = [t + BOX_H for t in tops]
    last_bottom = bottoms[-1]
    last_arrow_end = last_bottom + 38
    pill_top = last_bottom + 44
    content_bottom = pill_top + END_H if end else last_arrow_end + 4
    frame_bottom = content_bottom + 24
    frame_h = frame_bottom - FRAME_Y
    vb_h = frame_bottom + 16

    out: list[str] = []
    out.append('  <figure class="dia logtl">')
    out.append(
        f'    <svg viewBox="0 0 {VB_W} {vb_h}" role="img" '
        f'aria-label="{html.escape(doc.get("aria_label", doc.get("title", "日志写入时序图")), quote=True)}">'
    )
    out.append("      <defs>")
    out.append(
        f'        <marker id="logtlR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    )
    out.append(f'          <path d="M0 0 L10 5 L0 10 z" fill="{ARROW_COLOR}"/>')
    out.append("        </marker>")
    out.append(
        f'        <marker id="logtlLead" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
    )
    out.append(f'          <path d="M0 0 L10 5 L0 10 z" fill="{LEADER_COLOR}"/>')
    out.append("        </marker>")
    out.append("      </defs>")
    out.append("")
    out.append(
        f'      <rect x="{FRAME_X}" y="{FRAME_Y}" width="{FRAME_W}" height="{frame_h}" rx="{FRAME_RX}" fill="#ffffff" stroke="#dfe3e8"/>'
    )
    out.append(
        f'      <text x="44" y="{TITLE_Y}" font-size="16" font-weight="700" fill="{TITLE_FILL}" dominant-baseline="central">'
        f'{html.escape(doc.get("title", "日志写入时序图"))}</text>'
    )
    if doc.get("legend"):
        out.append(
            f'      <text x="44" y="{LEGEND_Y}" font-size="13" fill="{SUB_FILL}" dominant-baseline="central">'
            f'{html.escape(doc["legend"])}</text>'
        )
    out.append("")

    for i, step in enumerate(steps):
        top = tops[i]
        bottom = bottoms[i]
        title = html.escape(step.get("title", ""))
        sub = html.escape(step.get("sub", ""))
        out.append(f"      <!-- {i + 1} {title} -->")
        out.append(
            f'      <rect x="{BOX_X}" y="{top}" width="{BOX_W}" height="{BOX_H}" rx="{BOX_RX}" fill="{BOX_FILL}" stroke="{BOX_STROKE}" stroke-width="{fmt_size(BOX_STROKE_W)}"/>'
        )
        out.append(
            f'      <text x="{AXIS_X}" y="{top + 25}" font-size="17" font-weight="700" fill="{TITLE_FILL}" text-anchor="middle" dominant-baseline="central">'
            f'<tspan fill="{NUM_FILL}">{i + 1}.</tspan> {title}</text>'
        )
        out.append(
            f'      <text x="{AXIS_X}" y="{top + 49}" font-size="13" fill="{SUB_FILL}" text-anchor="middle" dominant-baseline="central">{sub}</text>'
        )
        out.append("")

        if i < n - 1:
            arrow_end = tops[i + 1] - 6
            mid = (bottom + tops[i + 1]) // 2
        else:
            arrow_end = last_arrow_end
            mid = (bottom + arrow_end) // 2
        if end or i < n - 1:
            out.append(
                f'      <path d="M{AXIS_X} {bottom} V{arrow_end}" stroke="{ARROW_COLOR}" stroke-width="2" fill="none" marker-end="url(#logtlR)"/>'
            )

        lines = step.get("edge") or []
        if lines:
            ys: list[int] = []
            for j, line in enumerate(lines):
                kind = line.get("kind", "sync")
                if kind not in COLORS:
                    raise ValueError(f"第 {i + 1} 步的 edge kind 非法: {kind}")
                size = float(line["size"]) if "size" in line else (14 if j == 0 else 13)
                strong = line["strong"] if "strong" in line else (kind == "sync" and j == 0)
                y = int(round(mid + (j - (len(lines) - 1) / 2) * LINE_HEIGHT))
                ys.append(y)
                weight = ' font-weight="600"' if strong else ""
                out.append(
                    f'      <text x="{ANNOT_X}" y="{y}" font-size="{fmt_size(size)}"{weight} fill="{COLORS[kind]}" '
                    f'text-anchor="end" dominant-baseline="central">{render_inline(line.get("text", ""), size)}</text>'
                )
            lead_y = ys[1] if len(ys) >= 3 else mid
            out.append(
                f'      <path d="M {LEADER_START_X} {lead_y} C 510 {lead_y} 580 {lead_y} {LEADER_END_X} {lead_y}" '
                f'stroke="{LEADER_COLOR}" stroke-width="1.4" fill="none" marker-end="url(#logtlLead)"/>'
            )
            out.append("")

    if end:
        out.append(
            f'      <rect x="{AXIS_X - END_W // 2}" y="{pill_top}" width="{END_W}" height="{END_H}" rx="{END_RX}" fill="{END_FILL}" stroke="{END_STROKE}"/>'
        )
        out.append(
            f'      <text x="{AXIS_X}" y="{pill_top + END_H // 2}" font-size="13" fill="{END_TEXT}" text-anchor="middle" dominant-baseline="central">'
            f'{html.escape(end)}</text>'
        )

    out.append("    </svg>")
    if doc.get("caption"):
        out.append(f"    <figcaption>{html.escape(doc['caption'])}</figcaption>")
    out.append("  </figure>")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 3.8 日志写入时序图（figure.dia.logtl）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON 路径")
    ap.add_argument("--out", dest="out", help="输出 HTML 片段路径；省略则打印到标准输出")
    args = ap.parse_args()
    doc = json.loads(Path(args.inp).read_text(encoding="utf-8"))
    frag = render(doc)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(frag, encoding="utf-8", newline="\n")
        print(f"written: {out} ({len(frag)} chars)")
    else:
        print(frag, end="")


if __name__ == "__main__":
    main()
