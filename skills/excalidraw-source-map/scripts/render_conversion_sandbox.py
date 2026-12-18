#!/usr/bin/env python3
"""转换沙盒：三栏交互展示「日志 → 处理策略 → 最新模型消息结构」。

用于 3.8 日志章节讲「重启后历史怎么恢复、日志怎么转成发给模型的上下文」。
样式与交互规范见 `references/conversion-sandbox.md`。

三栏固定：
* 左栏：当前阶段的日志列表（`logs`），或已经转换出来的模型消息列表（`messages`）；
* 中栏：当前这一步的处理策略（`strategy` 有序列表 + 标签 `kind`）；
* 右栏：当前这一步最新处理后的数据结构（`outCode` 深色代码块）。

用法
----
    python scripts/render_conversion_sandbox.py --in ana/conversion_sandbox.json --out ana/conversion_sandbox.html

输入 JSON
---------
    {
      "aria_label": "转换沙盒",
      "logs": [
        {"seq": "41", "type": "compaction", "brief": "…", "route": "→ #1 user", "routeCls": "done"}
      ],
      "messages": [
        {"n": "#1", "role": "user", "label": "…"}
      ],
      "steps": [
        {
          "phase": "log",           // log=日志→消息阶段，msg=消息后处理阶段
          "logIdx": 0,              // phase=log 时当前高亮的日志下标
          "logBadge": "…",          // 可选：当前日志行的状态标签，不写则用 route
          "msgTargets": [8],        // phase=msg 时高亮哪些模型消息下标
          "kind": "类型转换",        // 中栏策略标签
          "title": "…",             // 当前步标题
          "strategy": ["…", "…"],   // 策略要点，渲染为竖排有序列表
          "outLabel": "#1 · role:user",
          "outCode": "{ … }"        // 右栏数据结构（普通文本，等宽代码块展示）
        }
      ]
    }

注意：`outCode` 可以是带 `\\u003c` 转义的字符串（页面里会显示成 `<`），
生成器会把所有 `<` 转成 `\\u003c` 再嵌入 `<script>`，避免 HTML 校验误判标签。
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CSS = """  <style>
  .csb{border:1px solid var(--line);border-radius:12px;background:#fbfcfd;padding:12px 12px 14px;margin-top:8px}
  .csb-top{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin-bottom:6px}
  .csb-phase{font-size:12px;font-weight:700;color:#1d5580}
  .csb-nav{display:flex;align-items:center;gap:6px}
  .csb-nav button{border:1px solid var(--line);background:#fff;color:#394049;border-radius:6px;padding:4px 9px;font-size:12px;cursor:pointer;font-family:inherit}
  .csb-nav button:hover{background:#f2f6fa}
  .csb-nav button:disabled{opacity:.4;cursor:default}
  .csb-count{font-size:12px;color:var(--muted);min-width:96px;text-align:center}
  .csb-prog{display:flex;flex-wrap:wrap;gap:4px;margin:2px 0 8px}
  .csb-dot{width:18px;height:6px;border-radius:3px;border:0;padding:0;background:#dde4ea;cursor:pointer}
  .csb-dot.is-done{background:#a9c3d9}
  .csb-dot.is-on{background:#1d5580}
  .csb-title{font-size:13px;font-weight:700;color:var(--ink);margin:2px 0 10px;line-height:1.55}
  .csb-grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1.05fr) minmax(0,1.2fr);gap:10px;align-items:start}
  .csb-col{border:1px solid var(--line);border-radius:9px;background:#fff;overflow:hidden;min-width:0}
  .csb-ch{font-size:11.5px;font-weight:700;color:#4b5560;background:#f1f4f7;border-bottom:1px solid var(--line);padding:6px 8px;line-height:1.5}
  .csb-ch span{font-weight:400;color:var(--muted)}
  .csb-list{padding:6px;max-height:430px;overflow-y:auto}
  .csb-row{border:1px solid transparent;border-radius:6px;padding:5px 7px;font-size:11.8px;line-height:1.5;margin-bottom:4px;background:#fafbfc}
  .csb-row .r1{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
  .csb-row .seq{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:10.5px;color:#6b7480}
  .csb-row .ty{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:11.3px;font-weight:700;color:#2d3640}
  .csb-row .bg{font-size:10.5px;border-radius:4px;padding:0 5px;font-weight:700}
  .csb-row .bg.wait{background:#eef0f2;color:#6b7480}
  .csb-row .bg.done{background:#e8f4ec;color:#24633c}
  .csb-row .bg.none{background:#eef0f2;color:#5c6570}
  .csb-row .br{display:block;color:#69737e;font-size:11px;line-height:1.5;margin-top:1px}
  .csb-row.is-cur{border-color:#8fb6d8;background:#edf5fb}
  .csb-row.is-cur .bg{background:#d8e9f7;color:#1d5580}
  .csb-row.is-past{opacity:.86}
  .csb-row.is-future{opacity:.45}
  .csb-row .role{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:10.5px;border-radius:4px;padding:0 5px}
  .csb-row .role.user{background:#eaf3fb;color:#1d5580}
  .csb-row .role.system{background:#edf0f3;color:#3f4a55}
  .csb-row .role.assistant{background:#efedfb;color:#473c8a}
  .csb-row .role.tool{background:#e8f4ef;color:#1f614c}
  .csb-strat{padding:9px 10px;font-size:12.4px;line-height:1.7;color:#394049}
  .csb-strat .badge{display:inline-block;font-size:10.5px;font-weight:700;border-radius:4px;padding:1px 6px;margin-bottom:6px;background:#edf5fb;color:#1d5580}
  .csb-strat ol{margin:0;padding-left:20px}
  .csb-strat li{margin:0 0 5px}
  .csb-code{margin:0!important;border-radius:0!important;padding:10px 11px!important;font-size:11.7px!important;line-height:1.65!important;min-height:180px;max-height:430px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere}
  @media (max-width:900px){.csb-grid{grid-template-columns:1fr}.csb-list{max-height:240px}.csb-code{max-height:300px}}
  </style>"""


def esc_attr(s: str) -> str:
    return html.escape(s, quote=True)


def render(doc: dict) -> str:
    for key in ("logs", "messages", "steps"):
        if not isinstance(doc.get(key), list) or not doc[key]:
            raise ValueError(f"{key} 必须是非空数组")
    for i, step in enumerate(doc["steps"]):
        if step.get("phase") not in ("log", "msg"):
            raise ValueError(f"steps[{i}].phase 必须是 log 或 msg")
        if not step.get("outCode"):
            raise ValueError(f"steps[{i}].outCode 不能为空")
    # 把 < 转成 JS unicode 转义，防止内嵌 script 被 HTML 标签校验误判
    data = json.dumps(doc, ensure_ascii=False).replace("<", "\\u003c")
    aria = esc_attr(doc.get("aria_label", "转换沙盒"))
    markup = f"""<div class="csb" id="conv-sandbox" role="region" aria-label="{aria}">
  <div class="csb-top">
    <div class="csb-phase" id="csb-phase"></div>
    <div class="csb-nav">
      <button type="button" id="csb-prev">← 上一步</button>
      <span class="csb-count" id="csb-count"></span>
      <button type="button" id="csb-next">下一步 →</button>
    </div>
  </div>
  <div class="csb-prog" id="csb-prog"></div>
  <div class="csb-title" id="csb-title"></div>
  <div class="csb-grid">
    <div class="csb-col">
      <div class="csb-ch">① 当前日志流 / 模型消息 <span id="csb-left-label"></span></div>
      <div class="csb-list" id="csb-left"></div>
    </div>
    <div class="csb-col">
      <div class="csb-ch">② 当前处理策略</div>
      <div class="csb-strat" id="csb-mid"></div>
    </div>
    <div class="csb-col">
      <div class="csb-ch">③ 最新处理后的数据结构 <span id="csb-out-label"></span></div>
      <pre class="code csb-code" id="csb-right"></pre>
    </div>
  </div>
</div>"""
    js = """<script>
(function () {
  var box = document.getElementById("conv-sandbox");
  if (!box) return;
  var DATA = __DATA__;
  var LOGS = DATA.logs || [];
  var MSGS = DATA.messages || [];
  var STEPS = DATA.steps || [];
  var cur = 0;
  var elPhase = box.querySelector("#csb-phase");
  var elCount = box.querySelector("#csb-count");
  var elTitle = box.querySelector("#csb-title");
  var elLeft = box.querySelector("#csb-left");
  var elLeftLabel = box.querySelector("#csb-left-label");
  var elMid = box.querySelector("#csb-mid");
  var elRight = box.querySelector("#csb-right");
  var elOutLabel = box.querySelector("#csb-out-label");
  var elProg = box.querySelector("#csb-prog");
  var btnPrev = box.querySelector("#csb-prev");
  var btnNext = box.querySelector("#csb-next");

  function make(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  elProg.innerHTML = "";
  STEPS.forEach(function (_, i) {
    var dot = make("button", "csb-dot");
    dot.type = "button";
    dot.setAttribute("aria-label", "第 " + (i + 1) + " 步");
    dot.addEventListener("click", function () { cur = i; render(); });
    elProg.appendChild(dot);
  });

  function render() {
    var step = STEPS[cur];
    var isMsg = step.phase === "msg";
    elPhase.textContent = isMsg ? "阶段 2 / 2 · 消息后处理 → 最终请求" : "阶段 1 / 2 · 日志 → 模型消息";
    elCount.textContent = "第 " + (cur + 1) + " / " + STEPS.length + " 步";
    elTitle.textContent = step.title || "";
    elOutLabel.textContent = step.outLabel || "";
    btnPrev.disabled = cur === 0;
    btnNext.disabled = cur === STEPS.length - 1;

    elProg.querySelectorAll(".csb-dot").forEach(function (d, i) {
      d.classList.toggle("is-on", i === cur);
      d.classList.toggle("is-done", i >= cur ? false : true);
    });

    elLeft.innerHTML = "";
    if (!isMsg) {
      var idx = step.logIdx;
      elLeftLabel.textContent = "源日志（" + LOGS.length + " 条）";
      LOGS.forEach(function (log, j) {
        var row = make("div", "csb-row");
        var past = j <= idx - 1;
        var isCur = j === idx;
        if (isCur) row.classList.add("is-cur");
        else if (past) row.classList.add("is-past");
        else row.classList.add("is-future");
        var r1 = make("div", "r1");
        r1.appendChild(make("span", "seq", "seq " + log.seq));
        r1.appendChild(make("span", "ty", log.type));
        var badgeText = "待处理";
        var badgeCls = "bg wait";
        if (isCur) {
          badgeText = step.logBadge || log.route || "";
          badgeCls = "bg done";
        } else if (past) {
          badgeText = log.route || "";
          badgeCls = "bg " + (log.routeCls || "done");
        }
        r1.appendChild(make("span", badgeCls, badgeText));
        row.appendChild(r1);
        row.appendChild(make("span", "br", log.brief || ""));
        elLeft.appendChild(row);
      });
    } else {
      elLeftLabel.textContent = "已截取出的模型消息（" + MSGS.length + " 条）";
      var targets = step.msgTargets || [];
      MSGS.forEach(function (m, j) {
        var row = make("div", "csb-row");
        var isCur = targets.indexOf(j) !== -1;
        if (isCur) row.classList.add("is-cur");
        else row.classList.add("is-past");
        var r1 = make("div", "r1");
        r1.appendChild(make("span", "seq", m.n));
        r1.appendChild(make("span", "role " + m.role, m.role));
        r1.appendChild(make("span", "bg done", "已生成"));
        row.appendChild(r1);
        row.appendChild(make("span", "br", m.label || ""));
        elLeft.appendChild(row);
      });
    }

    elMid.innerHTML = "";
    if (step.kind) elMid.appendChild(make("span", "badge", step.kind));
    var ol = make("ol");
    (step.strategy || []).forEach(function (line) {
      ol.appendChild(make("li", "", line));
    });
    elMid.appendChild(ol);
    elRight.textContent = step.outCode || "";
  }

  btnPrev.addEventListener("click", function () { if (cur > 0) { cur -= 1; render(); } });
  btnNext.addEventListener("click", function () { if (cur <= STEPS.length - 2) { cur += 1; render(); } });
  render();
})();
</script>""".replace("__DATA__", data)
    return "\n".join([CSS, markup, js]) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="生成日志→模型消息转换沙盒（div.csb）")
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
