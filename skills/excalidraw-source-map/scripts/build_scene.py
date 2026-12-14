#!/usr/bin/env python3
"""把场景数据渲染成一页可步进的推演页。

场景推演解决的是另一类问题：读者看得懂每一步「做什么」，但不知道
「数据结构在那一刻长什么样」。所以每一帧都要给完整快照，不能只给 delta ——
delta 是给读者看的提示，快照才是他自己能核对的事实。

页面是三栏：左「界面」（读者/用户此刻看到什么）、中「源码与阐述」（这一步真跑的几行 + 为什么）、
右「数据结构」（同一棵树跨步只改字段）。顶栏在最上面，控制条紧随其后。

输入（JSON）：

{
  "title": "pi 运行时沙盘",
  "note": "三个场景：一条消息、一次工具调用、一次上下文压缩……",   // 页面副标题
  "back": {                                   // 必填：推演页是独立文件，必须给回图集的路
    "href": "../index.html#trace",            // 相对本页；可带锚点，回到正文里那一条流程条
    "label": "返回 pi 运行时图集"
  },
  "scenarios": [
    {
      "id": "turn",
      "kind": "turn",                         // turn / tool / compact 三种必须齐全
      "tab": "一条消息",                       // 控制条上的名字
      "name": "一条消息的旅程",                 // 顶栏标题
      "treeNote": "右树怎么读……",              // 可选，右栏底部说明
      "ui": {                                 // 左栏：窗口属性 + 完整消息集
        "title": "pi 窗口", "app": "pi", "sid": "sess_1",
        "note": "左栏怎么读……",
        "chat": [ {"r":"u","t":"你说的话"},
                  {"r":"a","t":"模型的话"},
                  {"r":"tool","name":"read","arg":"src/","out":"12 个文件"} ]
      },
      "steps": [
        {
          "t": "入队",                          // 阶段名，2–4 字
          "title": "消息先落盘，再进待办",       // 这一步的一句话
          "src": "session.ts:120–128",          // 中栏右上角：贴的是哪个文件的哪几行
          "body": "为什么……",                   // 阐述，可用 `code` 与 **加粗**
          "flow": ["send()", "session.append()"], // 调用链，3–5 环
          "code": ["session.append('user/message')", "// 注释行为灰色"],
          "delta": [["session.seq", 41, 42]],    // 路径, 旧值, 新值
          "watch": "看右树哪一支……",             // 可选，观察点
          "snap": { "agent": { "phase": "idle" } }, // 完整快照
          "ui": { "upTo": 1, "draft": "", "tool": "run", "typing": false }
        }
      ]
    }
  ]
}

delta 路径语法：`a.b[0].c`；数组长度写 `a.length`。
ui.upTo 是「左栏显示到第几条消息」，只增不减；ui.tool 给最后一个工具卡上状态。

用法：
    python build_scene.py --in scene.json --out scene.html
    python build_scene.py --in scene.json --check      # 只校验，不写文件
    python build_scene.py --in scene.json --out scene.html --title "pi 运行时沙盘"

校验项（--check 或写入时都跑）：
    1. 每步必须有 t / title / body / snap
    2. delta 路径必须能在同一帧的 snap 里找到（否则右树高亮不到，读者看不到变化）
    3. 同一场景内，后一帧的 snap 应包含前一帧出现过的顶层键（防止越写越少）
    4. 步数 ≥ 4：少于 4 步讲不清一个过程
    5. 根上必须有 back.href：独立页没有回图集的按钮，读者只能靠浏览器后退
    6. 场景 ≥ 3，且 kind 必须覆盖 turn / tool / compact：
       只讲「一条消息」是走马观花，工具调用与上下文压缩才是循环真正的分支
    7. ui.upTo 不能超过 chat 长度，也不能比上一帧少（消息不会凭空消失）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TPL = HERE.parent / "assets" / "scene-template.html"
SENTINEL = "/* @scene:data */"
RENDER_MARK = "/* ═══"

REQUIRED_KINDS = ("turn", "tool", "compact")
MIN_SCENARIOS = 3


def parse_path(p: str) -> list[str]:
    """`a.b[0].c` → ['a', 'b', '0', 'c']"""
    out: list[str] = []
    for part in re.split(r"\.", p):
        m = re.match(r"^([^\[\]]*)((?:\[\d+\])*)$", part)
        if not m:
            out.append(part)
            continue
        if m.group(1):
            out.append(m.group(1))
        for idx in re.findall(r"\[(\d+)\]", m.group(2)):
            out.append(idx)
    return out


def resolve(obj, tokens: list[str]) -> tuple[bool, object]:
    cur = obj
    for i, t in enumerate(tokens):
        if t == "length":
            return (isinstance(cur, list) or isinstance(cur, dict)), (len(cur) if isinstance(cur, (list, dict)) else None)
        if isinstance(cur, list):
            if not t.isdigit() or int(t) >= len(cur):
                return False, None
            cur = cur[int(t)]
            continue
        if isinstance(cur, dict):
            if t not in cur:
                return False, None
            cur = cur[t]
            continue
        return False, None
    return True, cur


def check(data: dict, base: Path | None = None) -> tuple[list[str], list[str]]:
    """base = 生成页所在目录（用来核对 back.href 是否真能打开）；只校验时可为 None。"""
    errs: list[str] = []
    warns: list[str] = []
    back = data.get("back")
    if not isinstance(back, dict) or not str(back.get("href") or "").strip():
        errs.append("缺 back.href：推演页是独立文件，没有回图集的按钮，读者只能用浏览器后退")
    else:
        href = str(back["href"]).strip()
        if href.startswith(("#", "javascript:")):
            errs.append(f"back.href 是 {href!r}：点了停在原地，要指向图集那一页")
        elif base is not None and not href.startswith(("http://", "https://")):
            target = (base / href.split("#")[0]).resolve()
            if not target.exists():
                errs.append(f"back.href 指向 {href}，但 {target} 不存在：读者点进去是 404")
    scen = data.get("scenarios") or []
    if not scen:
        errs.append("没有 scenarios")
        return errs, warns

    if len(scen) < MIN_SCENARIOS:
        errs.append(f"只有 {len(scen)} 个场景：少于 {MIN_SCENARIOS} 个，读者只看到主路径，"
                    f"看不到工具调用与上下文压缩这两个真正的分支")
    kinds = {str(s.get("kind") or "") for s in scen}
    missing_kinds = [k for k in REQUIRED_KINDS if k not in kinds]
    if missing_kinds:
        errs.append("缺场景 kind：" + " / ".join(missing_kinds)
                    + "（turn = 一条消息、tool = 一次工具调用、compact = 一次上下文压缩；三者缺一，循环就只有主干没有分岔）")

    for s in scen:
        sid = s.get("id") or s.get("name") or "?"
        for f in ("tab", "name"):
            if not str(s.get(f) or "").strip():
                errs.append(f"[{sid}] 缺 {f}（控制条与顶栏要显示它）")
        chat = ((s.get("ui") or {}).get("chat")) or []
        steps = s.get("steps") or []
        if len(steps) < 4:
            errs.append(f"[{sid}] 只有 {len(steps)} 步：少于 4 步讲不清一个过程")
        seen_top: set[str] = set()
        prev_upto = -1
        for k, st in enumerate(steps):
            tag = f"[{sid} #{k + 1}]"
            for f in ("t", "title", "body"):
                if not str(st.get(f) or "").strip():
                    errs.append(f"{tag} 缺 {f}")
            snap = st.get("snap")
            if not isinstance(snap, dict) or not snap:
                errs.append(f"{tag} 缺 snap（每帧都要给完整快照）")
                continue
            for d in st.get("delta") or []:
                if not isinstance(d, list) or len(d) != 3:
                    errs.append(f"{tag} delta 格式应为 [路径, 旧值, 新值]：{d!r}")
                    continue
                ok, _ = resolve(snap, parse_path(d[0]))
                if not ok:
                    errs.append(f"{tag} delta 路径 {d[0]!r} 在本帧 snap 里找不到，右树不会高亮")
            if k > 0 and seen_top:
                now = set(snap.keys())
                missing = seen_top - now
                if missing:
                    warns.append(f"{tag} 快照少了上一帧出现过的键：{', '.join(sorted(missing))}（确认是有意删除）")
            seen_top |= set(snap.keys())

            code = st.get("code") or []
            if len(code) > 8:
                warns.append(f"{tag} code 有 {len(code)} 行，场景里贴 3–6 行就够")

            ui = st.get("ui") or {}
            up = ui.get("upTo")
            if up is not None:
                if not isinstance(up, int) or up < 0:
                    errs.append(f"{tag} ui.upTo 应为非负整数：{up!r}")
                elif up > len(chat):
                    errs.append(f"{tag} ui.upTo={up} 超过场景 chat 的 {len(chat)} 条：左栏会显示空行")
                elif up < prev_upto:
                    errs.append(f"{tag} ui.upTo={up} 小于上一帧的 {prev_upto}：消息不会凭空消失，左栏在倒带")
                else:
                    prev_upto = up
            if not str(st.get("src") or "").strip():
                warns.append(f"{tag} 没写 src：中栏右上角缺「这段来自哪个文件哪几行」，读者对不回源码")

    return errs, warns


BACK_RE = re.compile(r'<a class="scn-back" id="scn-back"[^>]*>.*?</a>', re.S)
SD_RE = re.compile(r'<p class="sd" id="scn-sd">.*?</p>', re.S)


def esc_attr(s: str) -> str:
    return str(s).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def esc_text(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(tpl: str, data: dict, title: str | None) -> str:
    head = tpl.find(SENTINEL)
    if head < 0:
        raise SystemExit(f"模板里找不到占位 {SENTINEL}")
    tail = tpl.find(RENDER_MARK, head)
    if tail < 0:
        raise SystemExit("模板里找不到渲染器分界注释，无法定位替换范围")
    body = json.dumps(data.get("scenarios") or [], ensure_ascii=False, indent=2)
    # json.dumps 已经给出完整的 [...],这里只补语句结束的分号
    out = tpl[: head + len(SENTINEL)] + "\n" + body + ";\n\n" + tpl[tail:]

    back = data.get("back") or {}
    href = esc_attr(str(back.get("href") or "index.html").strip())
    label = esc_text(str(back.get("label") or "返回图集").strip())
    anchor = ('<a class="scn-back" id="scn-back" href="%s"><span class="ar">←</span>'
              '<span class="lbl">%s</span></a>' % (href, label))
    out, n = BACK_RE.subn(anchor.replace("\\", "\\\\"), out, count=1)
    if n != 1:
        raise SystemExit("模板里找不到 .scn-back 锚点，回图集按钮没法填 href")

    note = str(data.get("note") or "").strip()
    if note:
        # 副标题只接受纯文本与 **加粗**：图集里 `code` 的写法在这里不解析，先去掉反引号
        plain = esc_text(note.replace("`", ""))
        bold = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", plain)
        out, m = SD_RE.subn('<p class="sd" id="scn-sd">' + bold + "</p>", out, count=1)
        if m != 1:
            raise SystemExit("模板里找不到副标题锚点 #scn-sd")

    name = title or data.get("title") or "场景推演"
    out = re.sub(r"<title>.*?</title>", "<title>" + esc_text(name) + "</title>", out, count=1)
    out = out.replace('<h1 id="scn-h1">场景推演</h1>', '<h1 id="scn-h1">' + esc_text(name) + "</h1>", 1)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="场景推演页生成器")
    ap.add_argument("--in", dest="src", required=True, help="场景 JSON")
    ap.add_argument("--out", help="输出 HTML；与 --check 同时给就先校验再写")
    ap.add_argument("--tpl", default=str(DEFAULT_TPL), help="模板路径")
    ap.add_argument("--title", help="覆盖页面标题")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args(argv)

    src = Path(a.src)
    data = json.loads(src.read_text(encoding="utf-8"))
    errs, warns = check(data, Path(a.out).parent if a.out else None)
    for w in warns:
        print("warn  " + w)
    for e in errs:
        print("ERROR " + e)
    if errs:
        print(f"\n{len(errs)} 个错误，未生成")
        return 1

    if a.check and not a.out:
        n = sum(len(s.get("steps") or []) for s in data.get("scenarios") or [])
        kinds = "/".join(str(s.get("kind") or "?") for s in data.get("scenarios") or [])
        print(f"OK  {len(data.get('scenarios') or [])} 个场景（{kinds}）/ {n} 步")
        return 0

    tpl = Path(a.tpl).read_text(encoding="utf-8")
    html = render(tpl, data, a.title)
    dst = Path(a.out)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(html, encoding="utf-8", newline="\n")
    n = sum(len(s.get("steps") or []) for s in data.get("scenarios") or [])
    print(f"OK  {dst}  （{len(data.get('scenarios') or [])} 个场景 / {n} 步，{len(html)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
