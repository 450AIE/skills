#!/usr/bin/env python3
"""把「流程条的环号」和「每环的真实代码」渲染成一条源码链。

孤立的源码卡只能说明「这里有一段代码」。读者要的是链路：第 1 环的
返回值是第 2 环的入参，第 2 环的条件决定走不走第 3 环。所以这张图
必须是**一条线**，不是一叠卡。

输入 JSON：

    {
      "title": "一次输入怎么跑到收尾：四环各自的代码",
      "note": "环号与上文流程条一致，代码取自 agent-loop.ts@841f76d3",
      "steps": [
        {
          "n": 1,                       # 环号，必须与同节 .flw-num 一致
          "stage": "入口",               # 左侧小标签，可省
          "name": "Agent.prompt()",     # 这一环叫什么
          "what": "消息先追加进上下文",   # 一句话说明它做了什么
          "file": "packages/agent/src/agent-loop.ts",
          "line": "L172–L180",          # 行号区间，脚本据此算起始行
          "start": 172,                 # 代码第一行的真实行号
          "code": "....",              # 多行字符串，保留缩进
          "key": true                   # 可选：这一环是关键判据，环号描绿
        }
      ],
      "conds": ["只要还有工具调用或排队消息", "模型调完了，没有工具调用"]  # 可选
    }

`conds[i]` 是第 i 环到第 i+1 环之间的条件，长度应为 steps-1。

用法：
    python scripts/render_sxchain.py --in chain.json --out chain.html
    python scripts/render_sxchain.py --in chain.json            # 直接打到 stdout
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

# 只做「够读」的高亮：关键字、字符串、注释三类。
# 不做语法分析——这里的目的不是编辑器，是让人一眼看出哪行是判据。
KEYWORDS = set("""
const let var while if else for of in return await async function class new throw try
catch finally break continue true false null undefined this import from export default
type interface extends implements readonly public private static void typeof instanceof
delete switch case do yield
""".split())


def esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def hl_line(line: str) -> str:
    out: list[str] = []
    i, n = 0, len(line)
    while i < n:
        if line.startswith('//', i):
            out.append('<span class="c">%s</span>' % esc(line[i:]))
            return ''.join(out)
        ch = line[i]
        if ch in '"\'`':
            j = line.find(ch, i + 1)
            if j < 0:
                j = n - 1
            out.append('<span class="s">%s</span>' % esc(line[i:j + 1]))
            i = j + 1
            continue
        if ch.isalpha() or ch in '_$':
            j = i
            while j < n and (line[j].isalnum() or line[j] in '_$'):
                j += 1
            w = line[i:j]
            out.append('<span class="k">%s</span>' % w if w in KEYWORDS else esc(w))
            i = j
            continue
        out.append(esc(ch))
        i += 1
    return ''.join(out)


def start_line(step: dict) -> int:
    """代码第一行的真实行号，用于 counter-reset。"""
    if step.get('start'):
        return int(step['start'])
    m = re.search(r'L(\d+)', str(step.get('line', '')))
    return int(m.group(1)) if m else 1


def render_step(step: dict, idx: int) -> str:
    n = int(step.get('n', idx + 1))
    code = str(step.get('code', '')).strip('\n').split('\n')
    lines = []
    for ln in code:
        # 空行也必须输出一个 .l，否则 counter 会漏号
        lines.append('<span class="l">%s</span>' % (hl_line(ln) if ln.strip() else ''))
    head = ['<b>%s</b>' % esc(step.get('name', ''))]
    if step.get('what'):
        head.append('<span>%s</span>' % esc(step['what']))
    if step.get('file'):
        loc = esc(step['file'])
        if step.get('line'):
            loc += ' · ' + esc(step['line'])
        head.append('<code>%s</code>' % loc)

    cls = 'sxc-i key' if step.get('key') else 'sxc-i'
    return (
        '<div class="%s">\n'
        '  <div class="sxc-n">%d</div>\n'
        '  <div class="sxc-b">\n'
        '    <div class="sxc-h">%s</div>\n'
        '    <pre class="sx" style="counter-reset:ln %d">\n%s\n</pre>\n'
        '  </div>\n'
        '</div>'
        % (cls, n, ''.join(head), start_line(step) - 1, '\n'.join(lines))
    )


def render(data: dict) -> str:
    steps = data.get('steps') or []
    if not steps:
        raise SystemExit('steps 不能为空')
    nums = [int(s.get('n', i + 1)) for i, s in enumerate(steps)]
    if len(set(nums)) != len(nums):
        raise SystemExit('环号重复：%s' % nums)
    if nums != sorted(nums):
        raise SystemExit('环号必须递增：%s' % nums)
    # 不要求连续：有的环没有值得贴的代码（比如「回到 idle」），
    # 但跳号意味着「这里略过了一环」，所以必须在 conds 里写清为什么跳。

    conds = data.get('conds') or []
    body: list[str] = []
    for i, st in enumerate(steps):
        body.append(render_step(st, i))
        if i < len(steps) - 1:
            text = conds[i] if i < len(conds) else ''
            body.append('<div class="sxc-c"><span>%s</span></div>' % esc(text))

    title = esc(data.get('title', ''))
    note = esc(data.get('note', ''))
    cap = ('<div class="sxc-hd"><b>%s</b>%s</div>\n'
           % (title, ('<span>%s</span>' % note) if note else ''))
    return '%s<div class="sxchain">\n%s\n</div>\n' % (cap, '\n'.join(body))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', dest='dst')
    args = ap.parse_args(argv)

    data = json.loads(Path(args.src).read_text(encoding='utf-8'))
    out = render(data)
    if args.dst:
        Path(args.dst).write_text(out, encoding='utf-8', newline='\n')
        print('written: %s' % args.dst)
        print('steps: %d' % len(data.get('steps') or []))
    else:
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
