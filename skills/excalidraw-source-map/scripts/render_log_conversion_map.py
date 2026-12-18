#!/usr/bin/env python3
"""日志转换总览图（`.lmap`）：2×2 目标消息卡片 + 竖排有序日志清单。

讲「每种日志最终落在哪类模型消息」时的图形化总览，替代密集多列表格。
点击任意日志条目，高亮它所属的目标卡片并在底部显示转换规则。
样式与数据规范见 `references/log-chapter.md`。

用法
----
    python scripts/render_log_conversion_map.py --in ana/log_conversion_map.json --out ana/log_conversion_map.html

JSON 字段
---------
* ``aria_label``: 区域无障碍标签
* ``guide_html``: 可选，卡片上方的读图说明（可信 HTML，解释 role / content 等）
* ``rule_placeholder``: 底部规则栏初始提示
* ``cards``: 数组，每张卡片：
  - ``tone``: ``user`` / ``asst`` / ``sys`` / ``none``（决定顶部色条与角色配色）
  - ``target``: 目标标识（同卡片内条目 ``data-target`` 与之对应）
  - ``role_html``: 卡片角色标签（可信 HTML，如 ``role:"user"``）
  - ``sub``: 一句角色说明
  - ``out_html``: 输出结构一行（可信 HTML，`<` 写成 `&lt;`）
  - ``items``: ``[{"name":"user","hint":"…","rule":"…"}]``，渲染为竖排有序列表
  - ``subbox``: 可选，卡片内嵌套的第二个角色分组，字段同 ``role_html / sub / out_html / items``
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CSS = """  <style>
  .lmap-guide{font-size:12.5px;line-height:1.7;color:#3d4650;background:#f7f9fb;border:1px solid var(--line);border-radius:8px;padding:7px 10px;margin:0 0 10px}
  .lmap-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}
  .lmap-card{border:1px solid var(--line);border-top:4px solid #9aa7b4;border-radius:10px;padding:11px 12px 12px;background:#fbfcfd;display:flex;flex-direction:column;gap:9px;min-width:0}
  .lmap-card.user{border-top-color:#4d86b5}
  .lmap-card.asst{border-top-color:#6c62b5}
  .lmap-card.sys{border-top-color:#5a6572}
  .lmap-card.none{border-top-color:#c89135}
  .lmap-card.is-on{box-shadow:0 0 0 2px #cfe0f2;border-color:#8fb6d8}
  .lmap-card.none.is-on{box-shadow:0 0 0 2px #f0dfc0;border-color:#d4a24a}
  .lmap-head{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap}
  .lmap-role{display:inline-block;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12.5px;font-weight:700;border-radius:5px;padding:2px 7px}
  .lmap-card.user .lmap-role{background:#eaf3fb;color:#1d5580}
  .lmap-card.asst .lmap-role{background:#efedfb;color:#473c8a}
  .lmap-card.sys .lmap-role{background:#edf0f3;color:#3f4a55}
  .lmap-card.none .lmap-role{background:#fbf3e4;color:#855713}
  .lmap-sub{font-size:11.8px;color:var(--muted)}
  .lmap-out{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11.5px;line-height:1.55;color:#394049;background:#fff;border:1px solid #e6ebf0;border-radius:6px;padding:6px 8px;overflow-wrap:anywhere;min-height:42px;display:flex;align-items:center}
  .lmap-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:4px}
  .lmap-item{display:grid;grid-template-columns:20px 148px minmax(0,1fr);gap:6px;align-items:baseline;width:100%;text-align:left;border:1px solid #e1e7ed;background:#fff;border-radius:6px;padding:4px 8px;cursor:pointer;font-family:inherit;font-size:12px;line-height:1.5;color:#3d4650}
  .lmap-item:hover{background:#f3f7fa}
  .lmap-item.is-on{border-color:#2f6f9f;background:#edf5fb}
  .lmap-item .num{font-size:11px;color:#6b7480;font-weight:700}
  .lmap-item .name{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11.5px;font-weight:700;color:#2d3640}
  .lmap-item .hint{font-size:11.5px;color:#69737e;min-width:0;overflow-wrap:anywhere}
  .lmap-subbox{border-top:1px dashed #dfe6ec;padding-top:9px;display:flex;flex-direction:column;gap:6px}
  .lmap-card .lmap-subbox .lmap-role{background:#e8f4ef;color:#1f614c}
  .lmap-rule-box{margin-top:10px;border:1px solid var(--line);border-radius:8px;padding:8px 11px;background:#f7f9fb;font-size:12.5px;line-height:1.65;color:#394049;min-height:42px}
  .lmap-rule-box b{color:#1d5580;margin-right:6px}
  @media (max-width:820px){.lmap-grid{grid-template-columns:1fr}.lmap-item{grid-template-columns:20px 120px minmax(0,1fr)}}
  </style>"""


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def render_items(items: list[dict], target: str) -> str:
    out = ['<ol class="lmap-list">']
    for i, it in enumerate(items, 1):
        out.append(
            f'  <li><button type="button" class="lmap-item" data-target="{esc(target)}" '
            f'data-rule="{esc(it.get("rule", ""))}">'
            f'<span class="num">{i}</span>'
            f'<span class="name">{esc(it.get("name", ""))}</span>'
            f'<span class="hint">{esc(it.get("hint", ""))}</span>'
            f"</button></li>"
        )
    out.append("</ol>")
    return "\n".join(out)


def render(doc: dict) -> str:
    cards = doc.get("cards") or []
    if not cards:
        raise ValueError("cards 不能为空")
    out: list[str] = [CSS, '<div class="lmap" id="log-conversion-map">']
    if doc.get("guide_html"):
        out.append(f'  <div class="lmap-guide">{doc["guide_html"]}</div>')
    out.append('  <div class="lmap-grid">')
    for card in cards:
        tone = esc(card.get("tone", "user"))
        target = esc(card.get("target", tone))
        out.append(f'    <div class="lmap-card {tone}" data-target="{target}">')
        out.append(f'      <div class="lmap-head"><span class="lmap-role">{card.get("role_html", "")}</span><span class="lmap-sub">{esc(card.get("sub", ""))}</span></div>')
        out.append(f'      <div class="lmap-out">{card.get("out_html", "")}</div>')
        items = card.get("items") or []
        if not items:
            raise ValueError(f"cards[{target}].items 不能为空")
        out.append(render_items(items, card.get("target", tone)))
        sub = card.get("subbox")
        if sub:
            out.append('      <div class="lmap-subbox">')
            out.append(f'        <div class="lmap-head"><span class="lmap-role">{sub.get("role_html", "")}</span><span class="lmap-sub">{esc(sub.get("sub", ""))}</span></div>')

            out.append(f'        <div class="lmap-out">{sub.get("out_html", "")}</div>')
            out.append(render_items(sub.get("items") or [], card.get("target", tone)))
            out.append("      </div>")
        out.append("    </div>")
    out.append("  </div>")
    placeholder = esc(doc.get("rule_placeholder", "点上面的任意一条日志，这里显示它落到哪类模型消息以及条件。"))
    out.append(f'  <div class="lmap-rule-box"><b>当前规则</b><span id="lmap-rule">{placeholder}</span></div>')
    out.append("</div>")
    js = """<script>
(function () {
  var box = document.getElementById("log-conversion-map");
  if (!box) return;
  var ruleBox = box.querySelector("#lmap-rule");
  box.querySelectorAll(".lmap-item").forEach(function (item) {
    item.addEventListener("click", function () {
      box.querySelectorAll(".lmap-item").forEach(function (x) { x.classList.toggle("is-on", x === item); });
      var target = item.getAttribute("data-target");
      box.querySelectorAll(".lmap-card").forEach(function (c) { c.classList.toggle("is-on", c.getAttribute("data-target") === target); });
      if (ruleBox) ruleBox.textContent = item.getAttribute("data-rule") || "";
    });
  });
})();
</script>"""
    out.append(js)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="生成日志转换总览图（.lmap）")
    ap.add_argument("--in", dest="inp", required=True, help="输入 JSON")
    ap.add_argument("--out", dest="out", help="输出 HTML 片段；省略则打印到标准输出")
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
