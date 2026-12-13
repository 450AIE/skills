#!/usr/bin/env python3
"""把图集页里的某一篇抽出来，生成一个能单独打开的「探针页」。

为什么需要它
------------
图集页动辄上万像素，`file://...#anchor` 在无头浏览器里经常截出白屏或错位；
整页截图的 review 成本也很高。抽出单篇 + 复用页面 `<style>`，就能只截这一篇，
视觉问题（文字压框、长行被裁、行号错位）一眼可见。

用法
----
    # 抽一篇
    python probe_page.py docs/atlas.html --id fork --out-dir /tmp/probe

    # 抽多篇
    python probe_page.py docs/atlas.html --id fork,sa

    # 全部抽（每篇一个文件）
    python probe_page.py docs/atlas.html --all --out-dir /tmp/probe

    # 顺带截图（等价于再调一次 shoot.py）
    python probe_page.py docs/atlas.html --id fork --shoot --height 2600

输出：`<out-dir>/probe_<id>.html`，无外部依赖、可直接 file:// 打开。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ARTICLE_RE = re.compile(r'<article\b[^>]*\bid="([^"]+)"[^>]*>')
STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S)

SHELL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>probe · {title}</title>
<style>
{style}
  /* 探针页专用：把正文限宽，避免截图里出现超长行 */
  body {{ background:#f7f8fa; padding:24px 40px; max-width:1180px; margin:0 auto; }}
  nav, footer {{ display:none !important; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def collect_styles(page: str) -> str:
    return "\n".join(m.group(1) for m in STYLE_RE.finditer(page))


def split_articles(page: str) -> dict[str, str]:
    """按 id 切出每篇 article 的完整 HTML。不处理嵌套（本格式里没有嵌套 article）。"""
    out: dict[str, str] = {}
    for m in ARTICLE_RE.finditer(page):
        aid = m.group(1)
        start = m.start()
        end = page.find("</article>", m.end())
        if end < 0:
            print(f"⚠ article#{aid} 没有闭合标签，跳过", file=sys.stderr)
            continue
        out[aid] = page[start:end + len("</article>")]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="抽出图集页的某一篇，生成独立探针页",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("page", help="图集页 HTML")
    ap.add_argument("--id", help="文章 id，逗号分隔")
    ap.add_argument("--all", action="store_true", help="抽全部")
    ap.add_argument("--out-dir", default="/tmp/probe", help="输出目录，默认 /tmp/probe")
    ap.add_argument("--shoot", action="store_true", help="生成后立刻截图")
    ap.add_argument("--width", type=int, default=1200, help="截图宽度")
    ap.add_argument("--height", type=int, default=2400, help="截图高度")
    args = ap.parse_args(argv)

    src = Path(args.page)
    if not src.exists():
        print(f"找不到页面：{src}", file=sys.stderr)
        return 1
    page = src.read_text(encoding="utf-8")
    style = collect_styles(page)
    if not style:
        print("⚠ 页面里没有 <style>，探针页会丢失全部样式", file=sys.stderr)

    arts = split_articles(page)
    if not arts:
        print("没有找到 <article id=…>，确认页面结构", file=sys.stderr)
        return 1

    if args.all:
        ids = list(arts)
    elif args.id:
        ids = [x.strip() for x in args.id.split(",") if x.strip()]
    else:
        print(f"请给 --id 或 --all；页面里有：{', '.join(arts)}", file=sys.stderr)
        return 1

    missing = [i for i in ids if i not in arts]
    if missing:
        print(f"找不到这些 id：{', '.join(missing)}；可用：{', '.join(arts)}", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    for aid in ids:
        title = re.search(r'<h3[^>]*id="[^"]*"><span class="n">\d+</span>([^<]*)', arts[aid])
        html = SHELL.format(
            title=aid,
            style=style,
            body=arts[aid],
        )
        dst = out_dir / f"probe_{aid}.html"
        dst.write_text(html, encoding="utf-8")
        print(f"{dst}  ({len(arts[aid])} 字符)")
        if re.search(r"<script", arts[aid]):
            print(f"  ⚠ 该篇含 <script>（交互演示），探针页里不会执行，只看静态排版", file=sys.stderr)

        if args.shoot:
            png = out_dir / f"probe_{aid}.png"
            cmd = [
                sys.executable, str(here / "shoot.py"),
                "--page", str(dst),
                "--out", str(png),
                "--width", str(args.width),
                "--height", str(args.height),
            ]
            subprocess.run(cmd, check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
