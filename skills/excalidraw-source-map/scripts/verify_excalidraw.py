#!/usr/bin/env python3
"""验收 Excalidraw 源码链路图。

用法:
    python verify_excalidraw.py <file-or-dir> [选项]

选项:
    --variant {A,B,C}     变体，默认 A
    --no-numbering        该图用阅读顺序而非执行顺序，跳过编号连续检查
    --json                输出机器可读 JSON
    --strict              把 WARN 也当作失败
    --quiet               只输出汇总

退出码: 0 全部通过 / 1 存在失败 / 2 输入错误
"""

import argparse
import glob
import json
import os
import sys

RED = "#e03131"
BLUE = "#1971c2"
ORANGE = "#f08c00"
DARK_EDGE = "#3a4048"
INK = "#1e1e1e"
META = "#868e96"  # 卡片外部出处小字，非批注

# 各变体允许的描边色
ALLOWED_STROKE = {
    "A": {RED, ORANGE},
    "B": {RED, ORANGE, DARK_EDGE},
    "C": {RED, ORANGE, INK},
}


def norm(color):
    return (color or "").lower()


class Report:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.errors = []
        self.warns = []
        self.stats = {}

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warns.append(msg)

    @property
    def ok(self):
        return not self.errors


def check_file(path, variant="A", numbering=True, main_card=True):
    rep = Report(path)
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        rep.err("JSON 解析失败: %s" % exc)
        return rep

    # ---- 顶层结构 ----
    if doc.get("type") != "excalidraw":
        rep.err('顶层 type 应为 "excalidraw"，实际 %r' % doc.get("type"))
    if doc.get("version") != 2:
        rep.err("顶层 version 应为 2，实际 %r" % doc.get("version"))
    if "elements" not in doc or not isinstance(doc["elements"], list):
        rep.err("缺少 elements 数组")
        return rep

    els = doc["elements"]
    ids = [e.get("id") for e in els]
    if len(set(ids)) != len(ids):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        rep.err("元素 id 重复: %s" % ", ".join(dupes[:5]))

    idset = set(ids)
    cards = [e for e in els if e.get("type") == "image"]
    texts = [e for e in els if e.get("type") == "text"]
    arrows = [e for e in els if e.get("type") == "arrow"]
    ellipses = [e for e in els if e.get("type") == "ellipse"]
    rects = [e for e in els if e.get("type") == "rectangle"]

    rep.stats = {
        "cards": len(cards),
        "arrows": len(arrows),
        "texts": len(texts),
        "ellipses": len(ellipses),
        "rectangles": len(rects),
        "total": len(els),
    }

    # ---- 卡片数量 ----
    if variant == "C":
        if cards:
            rep.err("变体 C 不应包含代码卡，实际 %d 块" % len(cards))
    else:
        if not (5 <= len(cards) <= 20):
            rep.err("卡片数应在 5–20，实际 %d（超出请拆图）" % len(cards))

    # ---- 起点空心圆 ----
    if variant != "C":
        if len(ellipses) == 0:
            rep.err("缺少起点空心圆（要求恰好 1 个 ellipse）")
        elif len(ellipses) > 1:
            rep.err("起点空心圆有 %d 个，要求恰好 1 个" % len(ellipses))
        else:
            e = ellipses[0]
            if norm(e.get("backgroundColor")) not in ("transparent", ""):
                rep.err(
                    "起点圆应填充透明，实际 backgroundColor=%r" % e.get("backgroundColor")
                )
            if norm(e.get("strokeColor")) != RED:
                rep.err(
                    "起点圆描边应为 %s，实际 %r" % (RED, e.get("strokeColor"))
                )

    # ---- 锚点主卡 ----
    if len(cards) >= 2 and main_card:
        areas = sorted((c["width"] * c["height"] for c in cards), reverse=True)
        ratio = areas[0] / areas[1] if areas[1] else 0
        rep.stats["anchor_ratio"] = round(ratio, 2)
        if ratio <= 1.3:
            biggest = max(cards, key=lambda c: c["width"] * c["height"])
            rep.err(
                "缺少锚点主卡：最大卡仅次大卡的 %.2f 倍（要求 >1.3）。"
                "若链路为均质小函数、无天然主干，加 --no-main-card。"
                "当前最大卡 id=%s" % (ratio, biggest.get("id"))
            )

    # ---- 编号批注 ----
    free_texts = [t for t in texts if not t.get("containerId")]
    numbered = []
    for t in texts:
        body = (t.get("text") or "").strip()
        head = body.split(".")[0]
        if head.isdigit():
            numbered.append(int(head))
    if numbering and variant != "C":
        if not numbered:
            rep.err(
                "没有找到 N. 格式的编号批注；若该图按阅读顺序而非执行顺序组织，"
                "加 --no-numbering"
            )
        else:
            expected = list(range(1, len(numbered) + 1))
            if sorted(numbered) != expected:
                rep.err(
                    "编号不连续：期望 1..%d，实际 %s"
                    % (len(numbered), sorted(numbered)[:12])
                )

    # ---- 箭头属性 ----
    for a in arrows:
        aid = a.get("id")
        if norm(a.get("strokeColor")) != RED:
            rep.err("箭头 %s 颜色应为 %s，实际 %r" % (aid, RED, a.get("strokeColor")))
        if a.get("roughness") != 1:
            rep.err(
                "箭头 %s roughness 应为 1（保留手绘抖动），实际 %r"
                % (aid, a.get("roughness"))
            )
        if a.get("endArrowhead") != "arrow":
            rep.err(
                "箭头 %s endArrowhead 应为 'arrow'，实际 %r"
                % (aid, a.get("endArrowhead"))
            )
        w = a.get("strokeWidth")
        if not isinstance(w, (int, float)) or not (1 <= w <= 2):
            rep.err("箭头 %s 线宽应为 1–2，实际 %r" % (aid, w))

        for key in ("startBinding", "endBinding"):
            b = a.get(key) or {}
            eid = b.get("elementId")
            if not eid or eid not in idset:
                rep.err("箭头 %s 的 %s 悬空（elementId=%r）" % (aid, key, eid))

        # 双向登记
        for key in ("startBinding", "endBinding"):
            eid = (a.get(key) or {}).get("elementId")
            target = next((e for e in els if e.get("id") == eid), None)
            if target is not None:
                beh = target.get("boundElements") or []
                if not any(x.get("id") == aid for x in beh):
                    rep.err(
                        "箭头 %s 未在目标 %s 的 boundElements 中登记（拖动时不会跟随）"
                        % (aid, eid)
                    )

    # ---- 批注样式 ----
    for t in free_texts:
        tid = t.get("id")
        if norm(t.get("strokeColor")) == META:
            # 卡片外部出处小字，不算批注
            continue
        if norm(t.get("strokeColor")) != RED:
            if norm(t.get("strokeColor")) == BLUE:
                rep.warn("文本 %s 为强调蓝，确认它只用于跨区线索" % tid)
            else:
                rep.err(
                    "自由文本 %s 颜色应为批注红 %s，实际 %r"
                    % (tid, RED, t.get("strokeColor"))
                )
        if t.get("fontFamily") != 1:
            rep.warn("文本 %s fontFamily=%r，批注建议用手写体 1" % (tid, t.get("fontFamily")))
        lines = (t.get("text") or "").split("\n")
        if len(lines) > 5:
            rep.err("批注 %s 有 %d 行，超过 5 行已无法跟读" % (tid, len(lines)))
        elif len(lines) > 2:
            rep.warn("批注 %s 有 %d 行（风格上限 2 行，详细解释建议移到图外）" % (tid, len(lines)))
        longest = max((len(l) for l in lines), default=0)
        if longest > 18:
            rep.warn("批注 %s 单行 %d 字，建议 ≤18 字" % (tid, longest))

    # ---- 文本尺寸完整性（空图根因） ----
    for t in texts:
        tid = t.get("id")
        if not t.get("width") or not t.get("height"):
            rep.err("文本 %s 的 width/height 为 0 或缺失，会导致完全不渲染" % tid)
        if not t.get("originalText"):
            rep.warn("文本 %s 缺少 originalText" % tid)

    # ---- 疑似标题横幅 ----
    for t in texts:
        if (t.get("fontSize") or 0) > 24:
            rep.warn(
                "文本 %s 字号 %s，疑似标题横幅（本风格不使用标题/图例）"
                % (t.get("id"), t.get("fontSize"))
            )

    # ---- 描边色板 ----
    allowed = ALLOWED_STROKE.get(variant, ALLOWED_STROKE["A"])
    for e in els:
        if e.get("type") in ("image", "freedraw"):
            continue
        sc = norm(e.get("strokeColor"))
        if not sc or sc == "transparent":
            continue
        if sc == META:
            continue
        if sc not in allowed:
            rep.err(
                "元素 %s（%s）描边色 %r 不在变体 %s 允许的色板内"
                % (e.get("id"), e.get("type"), e.get("strokeColor"), variant)
            )

    # ---- 图片二进制 ----
    files = doc.get("files") or {}
    for c in cards:
        fid = c.get("fileId")
        blob = files.get(fid)
        if not blob:
            rep.err("卡片 %s 的 fileId 未在 files 中挂载" % c.get("id"))
            continue
        url = blob.get("dataURL") or ""
        if not url.startswith("data:image/"):
            rep.err("卡片 %s 的 dataURL 不是内嵌图片" % c.get("id"))
        elif len(url) < 1000:
            rep.err("卡片 %s 的 dataURL 过短（%d 字节），可能损坏" % (c.get("id"), len(url)))
        if c.get("roundness") is not None:
            rep.err(
                "卡片 %s 的 roundness 应为 null（圆角需在图片内部处理，≤2px）"
                % c.get("id")
            )

    # ---- 批注压卡 ----
    def overlap(a, b):
        return not (
            a["x"] + a["width"] <= b["x"]
            or b["x"] + b["width"] <= a["x"]
            or a["y"] + a["height"] <= b["y"]
            or b["y"] + b["height"] <= a["y"]
        )

    for t in free_texts:
        for c in cards:
            if overlap(t, c):
                rep.err("批注 %s 压在卡片 %s 上" % (t.get("id"), c.get("id")))

    # ---- 箭头穿卡 / 重叠 ----
    def seg_points(a):
        ax, ay = a["x"], a["y"]
        return [(ax + p[0], ay + p[1]) for p in a.get("points") or []]

    def seg_hits(p0, p1, box, pad=3):
        x0, y0, x1, y1 = box
        samples = 40
        for i in range(samples + 1):
            t = i / samples
            if t < 0.06 or t > 0.94:
                continue
            px = p0[0] + (p1[0] - p0[0]) * t
            py = p0[1] + (p1[1] - p0[1]) * t
            if x0 + pad < px < x1 - pad and y0 + pad < py < y1 - pad:
                return True
        return False

    boxes = [
        (c.get("id"), (c["x"], c["y"], c["x"] + c["width"], c["y"] + c["height"]))
        for c in cards
    ]
    for a in arrows:
        pts = seg_points(a)
        ends = {
            (a.get("startBinding") or {}).get("elementId"),
            (a.get("endBinding") or {}).get("elementId"),
        }
        for i in range(len(pts) - 1):
            for cid, box in boxes:
                if cid in ends:
                    continue
                if seg_hits(pts[i], pts[i + 1], box):
                    rep.err("箭头 %s 穿越卡片 %s" % (a.get("id"), cid))

    return rep


def collect(target):
    if os.path.isdir(target):
        found = sorted(glob.glob(os.path.join(target, "**", "*.excalidraw"), recursive=True))
        found = [f for f in found if "_archive" not in f and not os.path.basename(f).startswith(".")]
        return found
    return [target] if os.path.isfile(target) else []


def main():
    ap = argparse.ArgumentParser(description="验收 Excalidraw 源码链路图")
    ap.add_argument("target", help=".excalidraw 文件或包含它们的目录")
    ap.add_argument("--variant", default="A", choices=["A", "B", "C"])
    ap.add_argument("--no-numbering", action="store_true", help="跳过编号连续检查")
    ap.add_argument(
        "--no-main-card",
        action="store_true",
        help="均质链路：跳过锚点主卡面积比检查（见 layout-patterns.md 例外条款）",
    )
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="WARN 也算失败")
    ap.add_argument("--quiet", action="store_true", help="只输出汇总")
    args = ap.parse_args()

    files = collect(args.target)
    if not files:
        print("未找到 .excalidraw 文件: %s" % args.target, file=sys.stderr)
        return 2

    reports = [
        check_file(
            f,
            variant=args.variant,
            numbering=not args.no_numbering,
            main_card=not args.no_main_card,
        )
        for f in files
    ]

    failed = [r for r in reports if not r.ok or (args.strict and r.warns)]

    if args.json:
        payload = [
            {
                "file": r.path,
                "ok": r.ok and not (args.strict and r.warns),
                "stats": r.stats,
                "errors": r.errors,
                "warnings": r.warns,
            }
            for r in reports
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for r in reports:
            if args.quiet and r.ok and not r.warns:
                continue
            mark = "PASS" if r.ok else "FAIL"
            s = r.stats
            print(
                "%-40s %s  cards=%s arrows=%s texts=%s%s"
                % (
                    r.name,
                    mark,
                    s.get("cards", "?"),
                    s.get("arrows", "?"),
                    s.get("texts", "?"),
                    ("  anchor=%s" % s["anchor_ratio"]) if "anchor_ratio" in s else "",
                )
            )
            for e in r.errors:
                print("    x %s" % e)
            for w in r.warns:
                print("    ! %s" % w)
        print()
        print(
            "%d 个文件，%d 通过，%d 失败%s"
            % (
                len(reports),
                len(reports) - len(failed),
                len(failed),
                "（--strict，WARN 计入失败）" if args.strict else "",
            )
        )

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
