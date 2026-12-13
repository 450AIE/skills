#!/usr/bin/env python3
"""无头截图 + 裁切，用来检查图集页/探针页的真实渲染结果。

为什么要独立成脚本
------------------
「看起来没问题」是最容易漏的验收。图集页里三类问题是肉眼在编辑器里看不出来的：
文字压框（SVG 少写 dominant-baseline）、长行被右侧裁掉（`pre` 没换行）、
行号与代码错位（counter-reset 差 1）。这些只有真渲染出来才暴露。

用法
----
    # 整页首屏
    python shoot.py --page docs/atlas.html --out /tmp/top.png --width 1280 --height 1200

    # 整篇（探针页），一次截到 6000px 高
    python shoot.py --page /tmp/probe/probe_fork.html --out /tmp/fork.png --height 6000

    # 截完就裁一块看细节（x0,y0,x1,y1）
    python shoot.py --page /tmp/probe/probe_fork.html --out /tmp/fork.png \
        --height 6000 --crop 60,780,1160,1330 --scale 0.9

    # 打开本地服务再截（需要 fetch 才能工作的页面）
    python shoot.py --url http://127.0.0.1:8899/atlas.html --out /tmp/a.png

约定
----
* 输出路径必须是绝对路径或相对 CWD 的可写路径；脚本会把它解析成绝对路径再交给浏览器，
  因为 Windows 上 Git Bash 的 `/tmp/x.png` 会被 shell 改写，落点飘到 Temp 目录。
* 每个进程用独立 `--user-data-dir`，避免复用已有 Chrome 实例导致参数不生效。
* 裁切依赖 Pillow；没装就跳过裁切并提示，不报错。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATES = [
    # Windows
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    # macOS
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    # Linux
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
]


def find_browser(explicit: str | None) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() else None
    for c in CANDIDATES:
        if Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="无头浏览器截图 + 裁切",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--page", help="本地 HTML 路径")
    src.add_argument("--url", help="要打开的 URL")
    ap.add_argument("--out", required=True, help="输出 PNG 路径")
    ap.add_argument("--width", type=int, default=1200, help="视口宽，默认 1200")
    ap.add_argument("--height", type=int, default=1600, help="视口高（也就是截多长），默认 1600")
    ap.add_argument("--crop", help="裁切框 x0,y0,x1,y1（像素）")
    ap.add_argument("--scale", type=float, help="裁切后缩放比例，如 0.9")
    ap.add_argument("--wait", type=int, default=3000, help="虚拟时间预算 ms，默认 3000")
    ap.add_argument("--browser", help="浏览器可执行文件路径，默认自动探测")
    ap.add_argument("--background", action="store_true", help="截完不删除临时 profile")
    args = ap.parse_args(argv)

    browser = find_browser(args.browser)
    if not browser:
        print("找不到 Chrome/Edge/Chromium，用 --browser 指定路径", file=sys.stderr)
        return 1

    if args.page:
        page = Path(args.page).resolve()
        if not page.exists():
            print(f"找不到页面：{page}", file=sys.stderr)
            return 1
        target = page.as_uri()
    else:
        target = args.url

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="shot-profile-"))

    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={profile}",
        f"--window-size={args.width},{args.height}",
        f"--virtual-time-budget={args.wait}",
        f"--screenshot={out}",
        target,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

    if not out.exists():
        print("截图失败，浏览器输出：", file=sys.stderr)
        print((proc.stderr or proc.stdout)[-2000:], file=sys.stderr)
        return 1

    try:
        from PIL import Image
    except ImportError:
        Image = None  # type: ignore

    if Image is not None:
        with Image.open(out) as im:
            size = im.size
        print(f"{out}  {size[0]}×{size[1]}")

        if args.crop:
            try:
                x0, y0, x1, y1 = (int(v) for v in args.crop.split(","))
            except ValueError:
                print("--crop 要写成 x0,y0,x1,y1", file=sys.stderr)
                return 1
            with Image.open(out) as im:
                box = (max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1))
                piece = im.crop(box)
                if args.scale:
                    piece = piece.resize(
                        (int(piece.width * args.scale), int(piece.height * args.scale))
                    )
                piece.save(out)
            print(f"  已裁切到 {piece.size[0]}×{piece.size[1]}")
    else:
        print(f"{out}  （没装 Pillow，跳过裁切）")

    if not args.background:
        shutil.rmtree(profile, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
