#!/usr/bin/env python3
"""日志选区窗口（`.lgw`）：场景切换 + 分段条 + 说明 + 规则卡。

用于 10 日志章节「重启后历史怎么选」的第一段：
先讲清按哪个压缩边界截取（无压缩 / 摘要压缩 / 原生压缩用不了回退），
再把选区规则拆成 4–6 张卡。样式与数据规范见 `references/log-chapter.md`。

用法
----
    python scripts/render_log_window.py --in ana/log_window.json --out ana/log_window.html

JSON 字段
---------
* ``aria_label``: 场景切换按钮组无障碍标签
* ``note_html``: 可选，选择场景之前的一段说明（可信 HTML，可包含 ``<code>`` / ``<b>``）
* ``scenarios``: ``[{"id":"summary","label":"有摘要压缩（completed）"}]``
* ``segments``: ``[{"scenarios":["summary"],"tone":"old","on":true,"title":"…","sub":"…"}]``
  - ``tone``: ``old`` / ``start`` / ``read`` / ``drop``
  - ``on`` 表示页面初始显示的段（需与默认场景一致）
* ``notes``: 可选，段下方的提示条 ``[{"scenarios":["summary"],"on":true,"html":"…"}]``
* ``captions``: 场景说明 ``[{"scenarios":["no"],"on":false,"text":"…"}]``
* ``rules``: ``[{"title":"1. 找压缩边界","text_html":"…"}]`` 规则卡片
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CSS = """  <style>
  .lgw-note{font-size:12.5px;line-height:1.7;color:#3d4650;background:#fbf7ee;border:1px solid #eadfc8;border-radius:8px;padding:7px 10px;margin:0 0 10px}
  .lgw-scen{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 10px}
  .lgw-btn{border:1px solid var(--line);background:#f7f8fa;color:#394049;border-radius:7px;padding:5px 10px;font-size:12.5px;cursor:pointer;font-family:inherit}
  .lgw-btn.is-on{background:#1f2937;color:#fff;border-color:#1f2937}
  .lgw-track{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin:8px 0 6px}
  .lgw-seg{display:none;flex:1 1 130px;min-width:120px;border:1px solid var(--line);border-radius:9px;padding:8px 10px;background:#f8fafc;font-size:12.5px;line-height:1.55}
  .lgw-seg.is-on{display:block}
  .lgw-seg b{display:block;font-size:12.5px}
  .lgw-seg small{display:block;color:var(--muted);font-size:11.5px;line-height:1.5;margin-top:2px}
  .lgw-seg.old{background:#f3f4f6;color:#6b7280}
  .lgw-seg.old b{text-decoration:line-through}
  .lgw-seg.start{border-color:#d4a24a;background:#fbf6ea}
  .lgw-seg.read{border-color:#8fb6d8;background:#eef6fc}
  .lgw-seg.drop{border-style:dashed;background:#f3f4f6;color:#6b7280}
  .lgw-seg.drop b{text-decoration:line-through}
  .lgw-keep{display:none;margin:4px 0 2px;font-size:12px;color:#1d5580;background:#eef6fc;border:1px dashed #9dc0de;border-radius:7px;padding:5px 9px}
  .lgw-keep.is-on{display:block}
  .lgw-cap{display:none;font-size:12.5px;line-height:1.65;color:#3d4650;margin-top:6px}
  .lgw-cap.is-on{display:block}
  .lgw-rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;margin-top:10px}
  .lgw-rules.six{grid-template-columns:repeat(3,minmax(0,1fr))}
  @media (max-width:900px){.lgw-rules.six{grid-template-columns:repeat(2,minmax(0,1fr))}}
  @media (max-width:560px){.lgw-rules.six{grid-template-columns:minmax(0,1fr)}}
  .lgw-rule{border:1px solid var(--line);border-radius:9px;padding:8px 10px;font-size:12.5px;line-height:1.65;background:#fbfcfd}
  .lgw-rule b{display:block;color:#1d5580;font-size:12.5px;margin-bottom:2px}
  </style>"""


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def render(doc: dict) -> str:
    scenarios = doc.get("scenarios") or []
    if not scenarios:
        raise ValueError("scenarios 不能为空")
    ids = [s.get("id") for s in scenarios]
    if len(set(ids)) != len(ids):
        raise ValueError("scenarios.id 不能重复")
    out: list[str] = [CSS]
    out.append('<div class="lgw" id="log-window">')
    if doc.get("note_html"):
        out.append(f'  <div class="lgw-note">{doc["note_html"]}</div>')
    aria = esc(doc.get("aria_label", "选区场景"))
    out.append(f'  <div class="lgw-scen" role="group" aria-label="{aria}">')
    for s in scenarios:
        cls = "lgw-btn is-on" if s.get("on") else "lgw-btn"
        out.append(f'    <button type="button" class="{cls}" data-scenario="{esc(s["id"])}">{esc(s.get("label", s["id"]))}</button>')
    out.append("  </div>")
    out.append('  <div class="lgw-track">')
    for seg in doc.get("segments") or []:
        sc = " ".join(seg.get("scenarios") or [])
        tone = seg.get("tone") or "read"
        cls = f'lgw-seg {esc(tone)}' + (" is-on" if seg.get("on") else "")
        out.append(f'    <div class="{cls}" data-s="{esc(sc)}"><b>{esc(seg.get("title", ""))}</b><small>{esc(seg.get("sub", ""))}</small></div>')
    out.append("  </div>")
    for note in doc.get("notes") or []:
        sc = " ".join(note.get("scenarios") or [])
        cls = "lgw-keep" + (" is-on" if note.get("on") else "")
        out.append(f'  <div class="{cls}" data-s="{esc(sc)}">{note.get("html", "")}</div>')
    for cap in doc.get("captions") or []:
        sc = " ".join(cap.get("scenarios") or [])
        cls = "lgw-cap" + (" is-on" if cap.get("on") else "")
        out.append(f'  <div class="{cls}" data-s="{esc(sc)}">{esc(cap.get("text", ""))}</div>')
    rules = doc.get("rules") or []
    if rules:
        grid = "lgw-rules six" if len(rules) == 6 else "lgw-rules"
        out.append(f'  <div class="{grid}">')
        for r in rules:
            out.append(f'    <div class="lgw-rule"><b>{esc(r.get("title", ""))}</b>{r.get("text_html", "")}</div>')
        out.append("  </div>")
    out.append("</div>")
    js = """<script>
(function () {
  var box = document.getElementById("log-window");
  if (!box) return;
  box.querySelectorAll(".lgw-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var sc = btn.getAttribute("data-scenario");
      box.querySelectorAll(".lgw-btn").forEach(function (x) { x.classList.toggle("is-on", x === btn); });
      box.querySelectorAll(".lgw-seg, .lgw-keep, .lgw-cap").forEach(function (el) {
        var list = (el.getAttribute("data-s") || "").split(" ");
        el.classList.toggle("is-on", list.indexOf(sc) !== -1);
      });
    });
  });
})();
</script>"""
    out.append(js)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="生成日志选区窗口（.lgw）")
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
