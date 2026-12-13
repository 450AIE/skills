#!/usr/bin/env python3
"""把一段已有的 pre.sx 裁成「只留几行 + gap 注释」，行号自动重算。

用法：
  python trim_sx.py page.html --rg "L2205–L2206" --keep 2205,2206,2241,2249 \
      --note 2241:"中间是 setup 回调与两个分支" --note 2249:"options / meta 见第 6 节"

  python trim_sx.py page.html --at-line 5567 --keep 117-120 --dry-run

--rg   用窗口条里的行号徽标文字定位（同一页里有重复时最好用 --at-line）
--at-line 用 pre.sx 在页面文件里的起始行号定位
--keep 要保留的行号，逗号分隔，支持 a-b 区间
--note 可重复，格式 行号:注释文字（注释里可以有中文与 HTML）
"""
import argparse
import re
import sys

ROW_OPEN = re.compile(r'<span class="l((?: \w+)*)?"( style="([^"]*)")?>')
INC = re.compile(r'counter-increment:\s*ln\s*(\d+)')
RESET = re.compile(r'counter-reset:ln (\d+)')


def split_rows(inner):
    rows, i, n = [], 0, len(inner)
    while True:
        m = ROW_OPEN.search(inner, i)
        if not m:
            break
        depth, j = 0, m.start()
        while j < n:
            if inner.startswith('<span', j):
                depth += 1
                j = inner.find('>', j) + 1
            elif inner.startswith('</span>', j):
                depth -= 1
                j += 7
                if depth == 0:
                    break
            else:
                j += 1
        rows.append((m.group(1), m.group(3) or '', inner[m.start():j]))
        i = j
    return rows


def numbering(rows, reset):
    out, cur = [], reset
    for cls, style, html in rows:
        if 'l gap' in html:
            m = INC.search(html)
            k = int(m.group(1)) if m else 0
            cur += k
            out.append((None, k, html))
        else:
            cur += 1
            out.append((cur, 1, html))
    return out


def parse_keep(spec):
    keep = []
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            keep.extend(range(int(a), int(b) + 1))
        else:
            keep.append(int(part))
    return keep


def rebuild(items, reset, keep, notes):
    keep = sorted(keep)
    by_line = {l: h for (l, _, h) in items if l is not None}
    missing = [k for k in keep if k not in by_line]
    if missing:
        raise SystemExit('这些行号在原块里不存在：%s（原块覆盖 %s–%s）' % (
            missing, min(by_line), max(by_line)))
    body, cur = [], reset
    for ln in keep:
        gap = ln - 1 - cur
        if gap > 0:
            note = notes.get(ln, '// …… 省略 %d 行' % gap)
            body.append('<span class="l gap" style="counter-increment:ln %d">%s</span>' % (gap, note))
            cur = ln - 1
        body.append(by_line[ln])
        cur = ln
    return ''.join(body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('page')
    ap.add_argument('--rg')
    ap.add_argument('--at-line', type=int)
    ap.add_argument('--keep', required=True)
    ap.add_argument('--note', action='append', default=[])
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--out')
    args = ap.parse_args()

    raw = open(args.page, 'rb').read().decode('utf-8')
    if args.at_line:
        lines = raw.split('\n')
        offset = sum(len(l) + 1 for l in lines[:args.at_line - 1])
        pos = offset
    elif args.rg:
        pos = raw.find(args.rg)
        if pos < 0:
            raise SystemExit('找不到徽标：%s' % args.rg)
    else:
        raise SystemExit('需要 --rg 或 --at-line')

    m = re.search(r'<pre class="sx([^"]*)" style="counter-reset:ln (\d+)"[^>]*>(.*?)</pre>',
                  raw[pos:pos + 30000], re.S)
    if not m:
        raise SystemExit('这个位置后面找不到 pre.sx（注意 counter-reset 必须在 style 里）')
    reset = int(m.group(2))
    items = numbering(split_rows(m.group(3)), reset)

    notes = {}
    for n in args.note:
        ln, text = n.split(':', 1)
        notes[int(ln)] = text

    new = rebuild(items, reset, parse_keep(args.keep), notes)
    out = raw[:pos + m.start(3)] + new + raw[pos + m.end(3):]

    if args.dry_run:
        print(new[:1200])
        print('\n[保留 %d 行，原块 %d 行]' % (len(parse_keep(args.keep)), len(items)))
        return
    target = args.out or args.page
    open(target, 'wb').write(out.encode('utf-8'))
    print('%s → %d 行（原 %d 行）' % (target, len(parse_keep(args.keep)), len(items)))


if __name__ == '__main__':
    main()
