#!/usr/bin/env python3
"""日志类型目录：左侧选日志类型，右侧看字段结构，变种用 Tab 切换。

3.8 日志章节必须包含这个交互区（`div.logcat`），用来展示所有落盘日志类型，
例如 `session_message` 的 11 种消息与 `session_part` 的 3 种分片。样式要求：
* 整体高度由右侧代码块决定；左侧类型列表独立滚动（`.lc-side-inner` 绝对定位填满并按需滚动）。
* 右侧每个字段独占一行；解释字段含义的注释写在该字段上一行（同缩进），
  同行右侧的 `//` 注释只能写「值展示」（枚举 / 范围 / 示例值），不能写用途解释。
* 同类型有多个字段变种时，在右侧代码上方给出 Tab（例如 compaction 的 running/completed/failed，
  tool 的 streaming/running/completed/error）。

用法
----
    python scripts/render_log_catalog.py --in ana/log_types.json --out ana/log_types.html

输入 JSON
---------
    {
      "aria_label": "日志类型目录",
      "groups": [
        {
          "label": "session_message（11 种）",
          "types": [
            {
              "id": "user",
              "label": "user",
              "desc": "用户输入与附件",
              "variants": [
                {"id": "default", "code": "{\\n  ...\\n}"}
              ]
            }
          ]
        }
      ]
    }

`variants` 多于 1 个时每项必须给 `label`（Tab 按钮文案）；只有 1 个变种时不需要 `label`、不显示 Tab。
`code` 是普通多行文本，`//` 之后到行尾会渲染成绿色注释；字段必须一行一个。
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CSS = """  <style>
  .logcat{display:grid;grid-template-columns:250px minmax(0,1fr);border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:14px 0 20px;background:#fff}
  .logcat .lc-side{border-right:1px solid var(--line);background:#fbfcfd;position:relative;padding:0;min-height:0}
  .logcat .lc-side-inner{position:absolute;inset:0;overflow-y:auto;padding:10px 8px}
  .logcat .lc-group{font-size:11px;color:var(--muted);letter-spacing:.3px;margin:10px 8px 4px;font-weight:700;line-height:1.5}
  .logcat .lc-group:first-child{margin-top:2px}
  .logcat .lc-item{display:block;width:100%;text-align:left;border:1px solid transparent;background:none;border-radius:7px;padding:6px 9px;cursor:pointer;color:var(--ink);font-family:inherit}
  .logcat .lc-item b{display:block;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12.5px;font-weight:700}
  .logcat .lc-item span{display:block;font-size:11.5px;color:var(--muted);line-height:1.5;margin-top:1px;white-space:normal}
  .logcat .lc-item:hover{background:#f2f3f5}
  .logcat .lc-item.is-on{background:#eef4fb;border-color:#cfe0f2}
  .logcat .lc-item.is-on b{color:#185FA5}
  .logcat .lc-main{min-width:0;padding:12px 14px 14px}
  .logcat .lc-explain{font-size:12.5px;line-height:1.7;color:#3d4650;background:#f8fafc;border:1px solid var(--line);border-left:3px solid #7aa7cc;border-radius:7px;padding:7px 10px;margin-bottom:10px}
  .logcat .lc-explain p{margin:0}
  .logcat .lc-explain ol{margin:4px 0 0;padding-left:20px}
  .logcat .lc-explain ol + p{margin-top:5px}
  .logcat .lc-note{font-size:12px;line-height:1.65;color:#4b5560;background:#fbf7ee;border:1px solid #eadfc8;border-radius:7px;padding:6px 9px;margin:0 0 8px}
  .logcat .lc-tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
  .logcat .lc-tab{border:1px solid var(--line);background:#f7f8fa;color:#3b4048;border-radius:6px;padding:4px 10px;font-size:12px;cursor:pointer;font-family:inherit}
  .logcat .lc-tab.is-on{background:var(--ink);color:#fff;border-color:var(--ink)}
  .logcat .lc-panel{display:none}
  .logcat .lc-panel.is-on{display:block}
  .logcat .lc-pane{display:none}
  .logcat .lc-pane.is-on{display:block}
  .logcat pre.code{margin:0;border-radius:8px;font-size:12.3px;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}
  @media (max-width:760px){.logcat{grid-template-columns:1fr}.logcat .lc-side{border-right:0;border-bottom:1px solid var(--line)}.logcat .lc-side-inner{position:static;max-height:220px}}
  </style>"""

JS = """  <script>
  (function(){
    document.querySelectorAll(".logcat").forEach(function(root){
      root.addEventListener("click", function(e){
        var item = e.target.closest && e.target.closest(".lc-item");
        if (item) {
          var t = item.getAttribute("data-type");
          root.querySelectorAll(".lc-item").forEach(function(x){ x.classList.toggle("is-on", x === item); });
          root.querySelectorAll(".lc-panel").forEach(function(p){ p.classList.toggle("is-on", p.getAttribute("data-type") === t); });
          return;
        }
        var tab = e.target.closest && e.target.closest(".lc-tab");
        if (tab) {
          var panel = tab.closest(".lc-panel");
          var v = tab.getAttribute("data-variant");
          panel.querySelectorAll(".lc-tab").forEach(function(x){ x.classList.toggle("is-on", x === tab); });
          panel.querySelectorAll(".lc-pane").forEach(function(p){ p.classList.toggle("is-on", p.getAttribute("data-variant") === v); });
        }
      });
    });
  })();
  </script>"""


def code_block(code: str) -> str:
    """按行转义；行内 `//` 后的注释用绿色 span。"""
    out = []
    for ln in code.strip("\n").split("\n"):
        if "//" in ln:
            i = ln.index("//")
            out.append(html.escape(ln[:i]) + '<span class="c">' + html.escape(ln[i:]) + "</span>")
        else:
            out.append(html.escape(ln))
    return "\n".join(out)


def render(doc: dict) -> str:
    groups = doc.get("groups") or []
    if not groups:
        raise ValueError("groups 不能为空")
    parts: list[str] = []
    parts.append(CSS)
    parts.append(
        f'  <div class="logcat" id="log-types" role="region" aria-label="{html.escape(doc.get("aria_label", "日志类型目录"), quote=True)}">'
    )
    parts.append('    <div class="lc-side"><div class="lc-side-inner">')
    first = True
    for group in groups:
        parts.append(f'      <div class="lc-group">{html.escape(group.get("label", ""))}</div>')
        for typ in group.get("types", []):
            on = " is-on" if first else ""
            first = False
            parts.append(
                f'      <button type="button" class="lc-item{on}" data-type="{html.escape(typ["id"], quote=True)}">'
                f'<b>{html.escape(typ.get("label", typ["id"]))}</b><span>{html.escape(typ.get("desc", ""))}</span></button>'
            )
    parts.append("    </div></div>")
    parts.append('    <div class="lc-main">')
    first_panel = True
    for group in groups:
        for typ in group.get("types", []):
            variants = typ.get("variants") or []
            if not variants:
                raise ValueError(f"{typ.get('id')} 没有 variants")
            pcls = " is-on" if first_panel else ""
            first_panel = False
            parts.append(f'      <div class="lc-panel{pcls}" data-type="{html.escape(typ["id"], quote=True)}">')
            exp = typ.get("explain")
            if isinstance(exp, dict):
                inner = [f'<p>{html.escape(exp.get("text", ""))}</p>']
                if exp.get("points"):
                    inner.append("<ol>" + "".join(f"<li>{html.escape(p)}</li>" for p in exp["points"]) + "</ol>")
                if exp.get("after"):
                    inner.append(f'<p>{html.escape(exp["after"])}</p>')
                parts.append('        <div class="lc-explain">' + "".join(inner) + "</div>")
            elif exp:
                parts.append(f'        <div class="lc-explain">{html.escape(exp)}</div>')
            if len(variants) > 1:
                parts.append('        <div class="lc-tabs">')
                for i, v in enumerate(variants):
                    tcls = " is-on" if i == 0 else ""
                    parts.append(
                        f'          <button type="button" class="lc-tab{tcls}" data-variant="{html.escape(v["id"], quote=True)}">'
                        f'{html.escape(v.get("label", v["id"]))}</button>'
                    )
                parts.append("        </div>")
            for i, v in enumerate(variants):
                kcls = " is-on" if i == 0 else ""
                parts.append(f'        <div class="lc-pane{kcls}" data-variant="{html.escape(v["id"], quote=True)}">')
                if v.get("note"):
                    parts.append(f'          <div class="lc-note">{html.escape(v["note"])}</div>')
                parts.append(
                    f'          <pre class="code">{code_block(v.get("code", ""))}</pre>'
                )
                parts.append("        </div>")
            parts.append("      </div>")
    parts.append("    </div>")
    parts.append("  </div>")
    parts.append(JS)
    return "\n".join(parts) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="生成 3.8 日志类型目录交互区（div.logcat）")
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
