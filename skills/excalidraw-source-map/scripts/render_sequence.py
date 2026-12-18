#!/usr/bin/env python3
"""把 JSON 渲染成内联 SVG 时序图，外面套好可缩放 / 全屏的查看器。

角色名用源码里的类名、函数名、变量名；中文作用写在名字下面的小字里。
消息按数组顺序自上而下；中间可以插 note（跨角色的一段说明）。

输入：
{
  "title": "fork：在父的历史上切一刀，造一个全新会话",
  "subtitle": "发起方 → 查日志 → 取前缀 → 补收尾 → 新会话接手",
  "participants": [
    {"id": "caller",  "name": "fork(boundary?)", "role": "发起方 · 派活"},
    {"id": "store",   "name": "SessionStore.fork()", "role": "切点在它手里"},
    {"id": "log",     "name": "Session.log", "role": "只往右加，编号就是位置"}
  ],
  "messages": [
    {"from": "caller", "to": "store", "label": "01 · ① 说明从哪条记录开始"},
    {"from": "caller", "to": "caller", "label": "递归调用", "kind": "self"},
    {"from": "log", "to": "store", "label": "返回前缀", "kind": "return"},
    {"note": "扫一遍前缀，看有没有没写完的轮次", "span": ["store", "log"], "tone": "warn"}
  ]
}

kind: call（默认，实线）/ return（虚线）/ self（自调用）
tone: info（默认浅蓝）/ warn（浅黄）/ ok（浅绿）

用法：
    python scripts/render_sequence.py --in seq.json --out seq.html
    python scripts/render_sequence.py --in seq.json --no-viewer   # 不套查看器
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import sys
from pathlib import Path

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif"
C = {
    'bg': '#fdfcf9',
    'head_fill': '#fbf4ea',
    'head_line': '#d9c6b2',
    'name': '#3d3327',
    'role': '#8b7355',
    'lifeline': '#ded2c3',
    'arrow': '#8a6a4f',
    'label': '#4a3d2f',
    'note_info': '#f4f8fd',
    'note_info_line': '#c8dcf0',
    'note_warn': '#fdf6e7',
    'note_warn_line': '#e6d3ae',
    'note_ok': '#f3faf6',
    'note_ok_line': '#bfe0cd',
}

HEAD_W = 172
HEAD_H = 66
PAD_X = 44
TOP = 24
# 字号下限由 references/visual-system.md 规定：正文 >= 11px，角色名 >= 13px。
# 这里的常量就是下限本身，不写更小的值，否则生成的图必须放大才读得清。
NAME_SIZE = 13.2
ROLE_SIZE = 11.2
LABEL_SIZE = 12.8
NOTE_SIZE = 12.6


def esc(s: str) -> str:
    return html.escape(str(s), quote=False)


def width_of(text: str, size: float) -> float:
    """粗略估宽：中文按 1em，ASCII 按 0.55em。"""
    w = 0.0
    for ch in str(text):
        w += size * (1.0 if ord(ch) >= 128 else 0.55)
    return w


# 换行时不能把英文标识符拆开（如 Tool.Failed、permission.assert(action=subagent)），
# 也不能让中文标点单独出现在行首（如「，模型下轮能看到」）。
CLOSERS = set("，。；：、）】》」』！？…")
CLOSERS_ASCII = set(",.;:!?)")
OPENERS = set("（【《「『")


def tokenize(text: str) -> list[str]:
    """按「连续 ASCII 视为一个整词 / 单个汉字 / 中文标点」切词。

    ASCII 里的 . ( , ) : 等只要和单词连在一起就属于同一个整词（如 permission.assert(...)），
    只有作为纯标点片段出现时才粘到前一个词上，避免标点落单在行首。
    """
    units: list[str] = []
    buf = ''

    def flush() -> None:
        nonlocal buf
        if not buf:
            return
        if all(ch in CLOSERS_ASCII for ch in buf) and units and units[-1] != ' ' and units[-1] not in OPENERS:
            units[-1] += buf
        else:
            units.append(buf)
        buf = ''

    for ch in str(text):
        if ch == ' ':
            flush()
            units.append(' ')
        elif ch in OPENERS:
            flush()
            units.append(ch)
        elif ch in CLOSERS:
            flush()
            if units and units[-1] != ' ' and units[-1] not in OPENERS:
                units[-1] += ch
            else:
                units.append(ch)
        elif ord(ch) >= 128:
            flush()
            units.append(ch)
        else:
            buf += ch
    flush()

    # 开括号粘到下一个词前面，避免行尾只剩一个「（」
    merged: list[str] = []
    pending = ''
    for u in units:
        if u in OPENERS:
            pending += u
            continue
        if u == ' ':
            if pending:
                continue
            merged.append(u)
            continue
        if pending:
            u = pending + u
            pending = ''
        merged.append(u)
    if pending:
        merged.append(pending)
    return merged


def wrap(text: str, size: float, max_w: float, max_lines: int = 3) -> list[str]:
    text = str(text)
    if width_of(text, size) <= max_w:
        return [text]
    units = tokenize(text)
    lines: list[str] = []
    cur = ''
    cur_w = 0.0
    idx = 0
    while idx < len(units) and len(lines) < max_lines:
        u = units[idx]
        if u == ' ':
            if cur and not cur.endswith(' '):
                cur += ' '
                cur_w += width_of(' ', size)
            idx += 1
            continue
        uw = width_of(u, size)
        if cur and cur_w + uw > max_w:
            lines.append(cur.rstrip())
            cur = ''
            cur_w = 0.0
            continue
        cur += u
        cur_w += uw
        idx += 1
    if cur and len(lines) < max_lines:
        lines.append(cur.rstrip())
    more = any(u != ' ' for u in units[idx:])
    if more and lines:
        last = lines[-1]
        while last and width_of(last + '…', size) > max_w:
            last = last[:-1]
        lines[-1] = last + '…'
    return lines or ['']


def render(data: dict) -> str:
    ps = data.get('participants') or []
    if not ps:
        raise SystemExit('participants 不能为空')
    ids = [p['id'] for p in ps]
    if len(set(ids)) != len(ids):
        raise SystemExit('participant id 重复')

    # 列宽自适应：优先落在一屏（约 1040px）内，最多 208、最少 148
    col_w = 208.0
    if len(ids) > 1:
        col_w = (1040 - PAD_X * 2 - HEAD_W) / (len(ids) - 1)
    col_w = max(148.0, min(208.0, col_w))

    x = {pid: PAD_X + i * col_w + HEAD_W / 2 for i, pid in enumerate(ids)}
    width = max(960, int(PAD_X * 2 + (len(ids) - 1) * col_w + HEAD_W))

    mid = 'arw-' + hashlib.md5(json.dumps(ids, ensure_ascii=False).encode()).hexdigest()[:8]

    head_y = TOP + 4
    y = head_y + HEAD_H + 16
    body: list[str] = []

    for item in (data.get('messages') or []):
        if 'note' in item:
            span = item.get('span') or [ids[0], ids[-1]]
            x1, x2 = sorted([x[span[0]], x[span[-1]]])
            tone = item.get('tone', 'info')
            fill = C.get('note_%s' % tone, C['note_info'])
            line = C.get('note_%s_line' % tone, C['note_info_line'])
            # 单角色备注按中心向外扩到最小宽度，保证文字落在框里，不会溢出压到别的文本
            min_w = 300.0
            box_w = min(max(x2 - x1 + 24.0, min_w), width - 20.0)
            left = max(10.0, min((x1 + x2) / 2 - box_w / 2, width - 10.0 - box_w))
            lines = wrap(item['note'], NOTE_SIZE, box_w - 20.0, 4)
            h = 16 * 2 + len(lines) * 17
            body.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="6" fill="%s" stroke="%s" stroke-width="1"/>'
                        % (left, y, box_w, h, fill, line))
            for i, ln in enumerate(lines):
                body.append('<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" dominant-baseline="central">%s</text>'
                            % (left + 10.0, y + 16 + i * 17, NOTE_SIZE, C['label'], esc(ln)))
            y += h + 36
            continue

        f, t = item.get('from'), item.get('to')
        if f not in x or t not in x:
            raise SystemExit('message 引用了不存在的参与者: %s -> %s' % (f, t))
        kind = item.get('kind', 'call')
        label = str(item.get('label', ''))
        x1, x2 = x[f], x[t]

        if kind == 'self':
            # 自调用的说明留在本列右侧，不越过下一列生命线，也不超出画布
            self_w = max(110.0, min(210.0, col_w - 30.0, width - x1 - 20.0))
            lines = wrap(label, LABEL_SIZE, self_w, 3)
            body.append('<path d="M%.1f %.1f H%.1f V%.1f H%.1f" fill="none" stroke="%s" stroke-width="1.2" '
                        'marker-end="url(#%s)"/>' % (x1 + 6, y, x1 + 44, y + 24, x1 + 6, C['arrow'], mid))
            for i, ln in enumerate(lines):
                body.append('<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" dominant-baseline="central" '
                            'paint-order="stroke" stroke="%s" stroke-width="4" stroke-linejoin="round">%s</text>'
                            % (x1 + 10, y + 36 + i * 17, LABEL_SIZE, C['label'], C['bg'], esc(ln)))
            y += 36 + (len(lines) - 1) * 17 + 26
            continue

        # 标签可以比两列距离再宽一点，避免长句被截
        max_w = max(150.0, abs(x2 - x1) + 60)
        lines = wrap(label, LABEL_SIZE, max_w, 3)
        # 先按标签行数预留上方空间，再画箭头：下一条消息的标签不会压到上一条
        arrow_y = y + (len(lines) - 1) * 17 + 24

        dash = ' stroke-dasharray="5 4"' if kind == 'return' else ''
        body.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.2"%s marker-end="url(#%s)"/>'
                    % (x1, arrow_y, x2, arrow_y, C['arrow'], dash, mid))
        for i, ln in enumerate(lines):
            body.append('<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" dominant-baseline="central" '
                        'paint-order="stroke" stroke="%s" stroke-width="4" stroke-linejoin="round">%s</text>'
                        % (min(x1, x2) + 6, arrow_y - 12 - (len(lines) - 1 - i) * 17,
                           LABEL_SIZE, C['label'], C['bg'], esc(ln)))
        y = arrow_y + 22

    # 底部多留一段空白：查看器底部会浮一行操作提示，不留白会压住最后一条消息的标签
    total_h = int(y + 64)
    guide_end = total_h - 26

    parts: list[str] = []
    parts.append('<svg viewBox="0 0 %d %d" width="100%%" role="img" font-family="%s" '
                 'xmlns="http://www.w3.org/2000/svg">' % (width, total_h, FONT))
    parts.append('<title>%s</title>' % esc(data.get('title', '时序图')))
    parts.append('<desc>%s</desc>' % esc(data.get('subtitle', '')))
    parts.append('<defs><marker id="%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 'orient="auto-start-reverse"><path d="M1 1L8 5L1 9" fill="none" stroke="%s" stroke-width="1.4" '
                 'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>' % (mid, C['arrow']))
    parts.append('<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (width, total_h, C['bg']))

    for x0 in x.values():
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%d" stroke="%s" stroke-width="1.1" '
                     'stroke-dasharray="3 4"/>' % (x0, head_y + HEAD_H + 4, x0, guide_end, C['lifeline']))

    for pid in ids:
        p = next(q for q in ps if q['id'] == pid)
        x0 = x[pid]
        parts.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="6" fill="%s" stroke="%s" stroke-width="1"/>'
                     % (x0 - HEAD_W / 2, head_y, HEAD_W, HEAD_H, C['head_fill'], C['head_line']))
        name = wrap(p.get('name', pid), NAME_SIZE, HEAD_W - 18, 1)[0]
        parts.append('<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="600" fill="%s" text-anchor="middle" '
                     'dominant-baseline="central">%s</text>'
                     % (x0, head_y + 20, NAME_SIZE, C['name'], esc(name)))
        if p.get('role'):
            roles = wrap(p['role'], ROLE_SIZE, HEAD_W - 22, 2)
            for i, rl in enumerate(roles):
                parts.append('<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" text-anchor="middle" '
                             'dominant-baseline="central">%s</text>'
                             % (x0, head_y + 39 + i * 14, ROLE_SIZE, C['role'], esc(rl)))

    parts.extend(body)
    parts.append('</svg>')

    svg = '\n'.join(parts)
    title = data.get('title', '时序图')
    if data.get('subtitle'):
        head = '<div class="seq-hd"><b>%s</b><span>%s</span></div>' % (esc(title), esc(data['subtitle']))
    else:
        head = '<div class="seq-hd"><b>%s</b></div>' % esc(title)

    return ('<figure class="seq">\n  %s\n  <div class="viewer" data-zoom><div class="vp">\n%s\n'
            '  </div></div>\n</figure>\n' % (head, svg))


def render_no_viewer(data: dict) -> str:
    out = render(data)
    out = out.replace('<div class="viewer" data-zoom><div class="vp">', '<div class="vp">')
    out = out.replace('</div></div>\n</figure>', '</div>\n</figure>')
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', dest='dst')
    ap.add_argument('--no-viewer', action='store_true')
    args = ap.parse_args()
    data = json.loads(Path(args.src).read_text(encoding='utf-8'))
    out = render_no_viewer(data) if args.no_viewer else render(data)
    if args.dst:
        Path(args.dst).write_text(out, encoding='utf-8', newline='\n')
        print('written:', args.dst)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
