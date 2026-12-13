#!/usr/bin/env python3
"""把 atlas.css / atlas.js 注入到图集页，产出可离线打开的单文件 HTML。

模板里可以留两个占位（推荐）：
    <!-- @atlas:css -->
    <!-- @atlas:js  -->

没有占位时自动插到 </head> 前、</body> 前。重复运行是幂等的：先删掉旧的
<style id="atlas-css"> / <script id="atlas-js">，再写入新的。

用法：
    python scripts/build_page.py --in page.tpl.html --out page.html
    python scripts/build_page.py --in page.html --check      # 只检查是否已注入
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
DEFAULT_CSS = SKILL / 'assets' / 'atlas.css'
DEFAULT_JS = SKILL / 'assets' / 'atlas.js'

CSS_OPEN = '<style id="atlas-css">'
JS_OPEN = '<script id="atlas-js">'


def strip_old(html: str) -> str:
    html = re.sub(r'\n?<style id="atlas-css">.*?</style>\n?', '\n', html, flags=re.S)
    html = re.sub(r'\n?<script id="atlas-js">.*?</script>\n?', '\n', html, flags=re.S)
    return html


def inject(html: str, css: str, js: str) -> tuple[str, bool, bool]:
    css_block = CSS_OPEN + '\n' + css.rstrip() + '\n</style>'
    js_block = JS_OPEN + '\n' + js.rstrip() + '\n</script>'

    used_css_slot = '<!-- @atlas:css -->' in html
    used_js_slot = '<!-- @atlas:js -->' in html

    if used_css_slot:
        html = html.replace('<!-- @atlas:css -->', css_block, 1)
    else:
        assert '</head>' in html, '页面里没有 </head>，也没有 @atlas:css 占位'
        html = html.replace('</head>', css_block + '\n</head>', 1)

    if used_js_slot:
        html = html.replace('<!-- @atlas:js -->', js_block, 1)
    else:
        assert '</body>' in html, '页面里没有 </body>，也没有 @atlas:js 占位'
        html = html.replace('</body>', js_block + '\n</body>', 1)

    return html, used_css_slot, used_js_slot


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True, help='模板或页面')
    ap.add_argument('--out', dest='dst', help='输出文件；默认 <in 去后缀>.html')
    ap.add_argument('--css', default=str(DEFAULT_CSS))
    ap.add_argument('--js', default=str(DEFAULT_JS))
    ap.add_argument('--check', action='store_true', help='只检查，不写文件')
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        print('missing input:', src, file=sys.stderr)
        return 2
    html = src.read_text(encoding='utf-8')
    if args.check:
        ok = CSS_OPEN in html and JS_OPEN in html
        print('injected:', 'yes' if ok else 'no')
        return 0 if ok else 1

    css = Path(args.css).read_text(encoding='utf-8')
    js = Path(args.js).read_text(encoding='utf-8')
    if '</style>' in css or '</script>' in js:
        print('css/js 里出现了闭合标签，注入会截断', file=sys.stderr)
        return 2

    body = strip_old(html)
    out, s1, s2 = inject(body, css, js)
    dst = Path(args.dst) if args.dst else src.with_suffix('.html')
    dst.write_text(out, encoding='utf-8', newline='\n')

    print('written:', dst)
    print('size:', len(out.encode('utf-8')), 'bytes')
    print('slots: css=%s js=%s' % ('slot' if s1 else 'auto', 'slot' if s2 else 'auto'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
