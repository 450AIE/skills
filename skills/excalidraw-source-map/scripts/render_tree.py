#!/usr/bin/env python3
"""把一棵 JSON 树渲染成 .ns 嵌套结构视图（HTML 片段）。

输入：
{
  "top": "从外到内：一个服务、它持有的表、表里的一条记录",   // 可选
  "root": {
    "title": "Context",              // 类名 / 结构名，等宽字体
    "kind": "root",                  // 可选，标题后的浅色小字
    "tail": "代码看世界的唯一窗口",    // 可选，标题右侧的一句话
    "why": "插件之间不能互相 import…", // 可选，这层为什么存在
    "fields": [
      {"k": "reflect.store", "v": "服务名 → 实现，`agents` / `llm`"}   // v 里的反引号变 <code>
    ],
    "note": "…",                     // 可选，这一层末尾的一条补充
    "children": [ { …同结构… } ]     // 最多画 3 层；第 4 层折成字段表
  }
}

用法：
    python scripts/render_tree.py --in tree.json --out tree.html
    python scripts/render_tree.py --in tree.json            # 打到 stdout
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

MAX_DEPTH = 3


def inline(text: str) -> str:
    """转义后把 `code` 变成 <code>，把 **bold** 变成 <b>。"""
    text = html.escape(str(text), quote=False)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    return text


def field_rows(fields: list[dict], pad: str) -> list[str]:
    out = []
    for f in fields:
        k = inline(f.get('k', ''))
        v = inline(f.get('v', ''))
        out.append('%s<div class="ns-r"><span class="k">%s</span><span class="t">%s</span></div>' % (pad, k, v))
    return out


def node(n: dict, depth: int, pad: str) -> list[str]:
    lines = []
    lines.append('%s<div class="ns-b d%d">' % (pad, min(depth, MAX_DEPTH)))
    head = '%s  <div class="ns-h"><b>%s</b>' % (pad, inline(n.get('title', '')))
    if n.get('kind'):
        head += '<em class="k">%s</em>' % inline(n['kind'])
    if n.get('tail'):
        head += '<s>%s</s>' % inline(n['tail'])
    head += '</div>'
    lines.append(head)
    if n.get('why'):
        lines.append('%s  <div class="ns-why"><b>为什么这层要画出来</b>：%s</div>' % (pad, inline(n['why'])))

    children = n.get('children') or []
    has_body = bool(n.get('fields')) or bool(n.get('note')) or bool(children) or bool(n.get('more'))
    if has_body:
        lines.append('%s  <div class="ns-c">' % pad)
        lines.extend(field_rows(n.get('fields') or [], pad + '    '))
        for c in children:
            if depth >= MAX_DEPTH:
                # 第 4 层：不再画框，折成一行提示
                lines.append('%s    <div class="ns-more"><i>↳</i>%s 的子结构见本节字段表</div>'
                             % (pad, inline(c.get('title', ''))))
            else:
                lines.extend(node(c, depth + 1, pad + '    '))
        if n.get('note'):
            lines.append('%s    <div class="ns-note">%s</div>' % (pad, inline(n['note'])))
        lines.append('%s  </div>' % pad)
    lines.append('%s</div>' % pad)
    return lines


def render(data: dict) -> str:
    root = data.get('root') or data
    lines = ['<div class="ns">']
    if data.get('top'):
        lines.append('  <div class="ns-top">%s</div>' % inline(data['top']))
    lines.extend(node(root, 1, '  '))
    lines.append('</div>')
    return '\n'.join(lines) + '\n'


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
