#!/usr/bin/env python3
"""把 JSON 渲染成 .flw 表层流程条（HTML 片段）。

一个要点前面必须有这一层：读者先看「这一步做什么、下一跳是谁」，再往下看源码。

输入：
{
  "title": "插件怎么起作用",
  "tag": "装 → 挂 → 撤",
  "hint": "装载时登记，运行时按位置被叫到，卸载时还账",
  "rows": [
    {"stage": {"b": "装载", "s": "六步"},
     "box":   {"b": "清单里点名 → 建一条装载记录 → 查依赖 → 跑插件体", "s": "服务一构造就自己登记", "state": "on"},
     "note":  "依赖不到位时插件一直等着，连它的代码都不会跑。"},

    {"conn": "跑起来之后"},                       //  etap 之间的箭头 + 红字
    {"conn": {"text": "失败才走", "side": "l"}},

    {"box": {"b": "…", "s": "…", "state": "cond"}},   // 不写 stage 就左侧留空

    {"group": {"label": "turn 循环", "cls": "in", "rows": [ …同上… ]}},

    {"split": [ {"b": "只读", "s": "并发"}, {"b": "写入", "s": "串行", "state": "cond"} ], "cols": 2}
  ]
}

box.state: on（成功/重点）/ cond（条件才走）/ off（被跳过）/ ghost（已不存在）。
box.num:   不写则自动编号；写 false 关闭。

用法：
    python scripts/render_flow.py --in flow.json --out flow.html
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path


def inline(text: str) -> str:
    text = html.escape(str(text), quote=False)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    return text


class Ctx:
    def __init__(self) -> None:
        self.n = 0


def box_html(b: dict, ctx: Ctx, pad: str) -> str:
    state = b.get('state')
    cls = 'flw-box' + (' ' + state if state else '')
    num = b.get('num', True)
    badge = ''
    if num is not False:
        if num is True:
            ctx.n += 1
            num = ctx.n
        badge = '<span class="flw-num">%s</span>' % html.escape(str(num))
    out = '%s<div class="%s">' % (pad, cls)
    out += '<b>%s%s</b>' % (badge, inline(b.get('b', '')))
    if b.get('s'):
        out += '<span>%s</span>' % inline(b['s'])
    out += '</div>'
    return out


def rows_html(rows: list[dict], ctx: Ctx, pad: str) -> list[str]:
    out = []
    for r in rows:
        if 'conn' in r:
            c = r['conn']
            if isinstance(c, str):
                c = {'text': c}
            side = ' l' if c.get('side') == 'l' else ''
            out.append('%s<div class="flw-conn"><div class="cm">'
                       '<span class="cl%s">%s</span></div></div>' % (pad, side, inline(c.get('text', ''))))
            continue

        if 'group' in r:
            g = r['group']
            cls = 'flw-grp' + (' ' + g['cls'] if g.get('cls') else '')
            out.append('%s<div class="%s"><div class="gt">%s</div>' % (pad, cls, inline(g.get('label', ''))))
            out.extend(rows_html(g.get('rows') or [], ctx, pad + '  '))
            out.append('%s</div>' % pad)
            continue

        stage = r.get('stage') or {}
        if isinstance(stage, str):
            stage = {'b': stage}
        st = ''
        if stage.get('b'):
            st = '<b>%s</b>%s' % (inline(stage['b']), inline(stage.get('s', '')))

        mid = ''
        if 'split' in r:
            cols = int(r.get('cols', 2))
            cls = 'flw-split' + (' c%d' % cols if cols > 2 else '')
            inner = ''.join(box_html(b, ctx, '        ') for b in r['split'])
            mid = '<div class="%s">\n%s\n      </div>' % (cls, inner)
        elif 'box' in r:
            mid = box_html(r['box'], ctx, '      ').strip()
        else:
            mid = ''

        note = inline(r['note']) if r.get('note') else ''
        out.append('%s<div class="flw-row">' % pad)
        out.append('%s  <div class="flw-st">%s</div>' % (pad, st))
        out.append('%s  <div class="flw-mid">%s</div>' % (pad, mid))
        out.append('%s  <div class="flw-note">%s</div>' % (pad, note))
        out.append('%s</div>' % pad)
    return out


def render(data: dict) -> str:
    ctx = Ctx()
    head = ['<div class="flw">']
    hd = ['  <div class="flw-hd">']
    hd.append('<b>%s</b>' % inline(data.get('title', '')))
    if data.get('tag'):
        hd.append('<i class="tag">%s</i>' % inline(data['tag']))
    if data.get('hint'):
        hd.append('<span>%s</span>' % inline(data['hint']))
    hd.append('</div>')
    head.extend(hd)
    head.extend(rows_html(data.get('rows') or [], ctx, '  '))
    head.append('</div>')
    return '\n'.join(head) + '\n'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', dest='dst')
    args = ap.parse_args()
    data = json.loads(Path(args.src).read_text(encoding='utf-8'))
    out = render(data)
    if args.dst:
        Path(args.dst).write_text(out, encoding='utf-8', newline='\n')
        print('written:', args.dst)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
