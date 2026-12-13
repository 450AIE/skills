"""执行链路源码图：主线函数顺着写，支线函数拉一个分支单独展开。

复用 gen_aspect_graphs.py 的深色代码卡 / 真实行号 / VS Code 着色 / 绿色 // 注释，
但换一套布局：左泳道 = 按调用顺序排下来的主线函数；右泳道 = 从主线某个函数
拉出来的支线，每张卡只讲一个被调用的函数（函数颗粒度）。

用法：python gen_exec_chain.py  →  g30.svg
"""
import os, json
import gen_aspect_graphs as ag

OUT = os.path.dirname(os.path.abspath(__file__))
FONT = ag.FONT

CARD_MAIN_W, CARD_BRANCH_W = 1060, 1120
MAIN_X, BRANCH_X, RAIL_X = 100, 1320, 1250
HEADER_H = 180
LINE_H, FS = 17, 11.4
PAD_X, PAD_Y, TITLE_H, SUB_H = 14, 12, 32, 24
MAIN_GAP, BRANCH_GAP = 116, 74
MAX_CODE_MAIN, MAX_CODE_BRANCH, MAX_NOTE = 116, 124, 112
W = 2520


def M(tag, title, sub, file, rows, mark=(), gap='异常分支、边界校验和注释'):
    return dict(tag=tag, title=title, sub=sub, file=file, rows=rows,
                mark=set(mark), gap=gap, anchor=None, frm=None)


def B(tag, title, sub, file, anchor, frm, rows, mark=(), gap='异常分支、边界校验和注释'):
    return dict(tag=tag, title=title, sub=sub, file=file, rows=rows,
                mark=set(mark), gap=gap, anchor=anchor, frm=frm)


MAIN = [
 M('①', 'wakeDriver()', '一条消息进队列后，闲着就起一台驱动；忙着只记一个「待唤醒」，不并发起第二条。',
   'packages/core/agent-loop/src/agent.ts', [
    (231, '入口：消息入队后由这里决定要不要叫醒驱动'),
    (232, '进程正在拆，直接不叫'),
    (233, '不是 idle，说明已经有一台驱动在跑'),
    (237, '看一眼上一台是不是被取消掉的'),
    (238, '只有这几种情况才把「待唤醒」记下来，等收敛时再起'),
    (243, '真要起：先造一个完成信号'),
    (244, '外面想知道「忙完了没」，等的就是它'),
    (245, '把状态从 idle 改成 running，这一步之后输入归这台驱动领'),
    (252, '记下是谁叫起来的，然后进 kick()'),
   ], mark=(245, 252), gap='取消原因的判断和注释'),
 M('②', 'kick()', '驱动的壳：一轮接一轮地跑 turn，直到队列里没有待办。错误在这里被收住。',
   'packages/core/agent-loop/src/agent.ts', [
    (270, '入口：整台驱动只有这一个 while'),
    (272, 'turn() 返回 false = 这一轮没收下新输入，驱动就结束'),
    (274, '报错不往外抛，agent/error 已经发过了'),
    (278, '收尾时把这一轮的编号留下来'),
    (279, 'running 退回 idle'),
    (280, '跑的过程中又被叫过、队列还有货，就再起一台'),
   ], mark=(272,), gap='注释'),
 M('③', 'turn()', '一轮对话：开 turn → 反复 preStep / step → 收 turn。工具循环就是这里的 while，不是递归。',
   'packages/core/agent-loop/src/agent.ts', [
    (314, '入口：一次调用就是一轮'),
    (323, '先落 turn/start，后面任何失败都能看出这轮开过'),
    (331, '这个 while 是「一步接一步」，不是新开一轮'),
    (334, '备料（④）：领输入、定模型、拼提示词'),
    (347, '备料过了才落 step/start'),
    (356, '执行一步（⑤）：调模型 + 跑工具'),
    (374, '不管怎么退出，step/end 都写'),
    (409, 'turn/end 放在 finally，任何退出路径都能落一条'),
    (414, '队列里没有待办，这一台驱动就收工'),
   ], mark=(331, 334, 356, 409), gap='step 号计算、异常归类、工具结果补齐'),
 M('④', 'preStep(target, position)', '一步的备料：领输入、定模型、冻结工具面、拼提示词，再让插件过一遍。',
   'packages/core/agent-loop/src/agent.ts', [
    (285, '入口：产出是这一步的「入场券」PreparedStep'),
    (289, '领输入：把队列里的待发消息变成这一步的输入'),
    (290, '拿这一步用哪个模型'),
    (294, '冻结工具面：中途注册的工具不算进来'),
    (295, '把系统段、工具面、运行时上下文拼成一份提示词'),
    (297, '给插件一次改主意的机会，挂点叫 agent/pre-step'),
    (298, '交出去的是「领到的消息 + 位置 + 模型」'),
    (301, '插件不插手时，环境快照在这里现算'),
    (304, '默认结论就是 enter，带着原消息往下走'),
    (310, '备料结果和提示词、模型、工具面一起交给 step'),
   ], mark=(289, 295, 297), gap='phase 检查、模型缺失报错、waterfall 的默认实现'),
 M('⑤', 'step(decision)', '一步的执行：备请求 → 写 user 消息 → 开流读 chunk → 落 assistant 消息 → 跑工具。',
   'packages/core/agent-loop/src/agent.ts', [
    (422, '入口：拿到的就是 ④ 备好的那份'),
    (428, '提示词成品从 decision 里取'),
    (429, '第一次才算「第一次」，重试不重新领输入'),
    (430, '这个 while 是同一步的重试，不是 ③ 的 step 循环'),
    (431, '备请求：定配置、绑定适配器（⑤-a）'),
    (460, '拼请求：日志投影成 messages（⑤-b）'),
    (473, '开流之前先标记「开始了」'),
    (477, '每个 chunk 过 live.push()（⑤-c）'),
    (547, '流读完，把累积的块组成一条 assistant 消息'),
    (555, 'live.settle()：先落盘，再发 end 帧（⑤-c）'),
    (567, '模型点名了哪些工具'),
    (568, '一个都没有，这一步就算完成'),
    (571, '有工具就交给 tools.execute() 跑批（⑥）'),
    (578, '工具没把这一轮收掉，就返回 null，让 turn 再转一圈'),
   ], mark=(430, 431, 460, 571), gap='重试、流异常、中断收尾、上下文回填'),
 M('⑥', 'tools.execute(input)', '一批工具调用的执行入口：按 agent 选 root、建管线，再跑批。',
   'packages/core/tools/src/index.ts', [
    (506, '入口：一次收下模型点名的全部工具调用'),
    (507, '按 agent 的 scope 选 root，不同 agent 看到的工具面不同'),
    (508, '建执行管线：查工具、找不到的处理都挂在这里'),
    (510, '按名字去这个 root 里查工具'),
    (525, '跑批：并发上限、权限、守卫都在里面'),
   ], mark=(507, 525), gap='找不到工具时的错误构造'),
]

BRANCH = [
 B('③-a', 'Session.append()', '主线里每一句 append 都落到这里：先拍快照，再按顺序记进内存数组。',
   'packages/core/session/src/index.ts', '③', '从 ③ turn() 的 turn/start、step/end、turn/end 拉出来', [
    (557, '入口：一条事件 = 一个类型 + 一份数据'),
    (561, '返回刚落定的那条事件'),
    (563, '批量写法单独走，这里只看单条'),
    (564, '先把数据拍成不可改的快照'),
    (566, '拿一个发布位，防止中途有人插队'),
    (567, '编号就是当前数组长度，不会重号'),
    (568, '提交：写进内存数组并通知订阅者'),
    (569, '把这条事件交还调用方'),
   ], mark=(567, 568), gap='类型重载声明'),
 B('④-a', 'Inbox.claim()', '把「待发」正式变成「本步的输入」；两条队列取法不对称。',
   'packages/core/agent-loop/src/inbox.ts', '④', '从 ④ preStep() 的 inbox.claim 拉出来', [
    (201, '入口：领走一整批，交给某一轮的某一小步'),
    (202, '清掉上次的「领过又作废」标记'),
    (203, 'next-step 整批取空：插话下一小步就听到'),
    (204, '只有轮首才从 next-turn 取一条：普通消息等下一轮'),
    (205, '每领一条发一次通知'),
    (206, '返回这批输入'),
   ], mark=(203, 204), gap='注释'),
 B('④-b', 'SystemPrompt.assemble()', '把各层登记的提示词段按名字收齐，重名的由更靠内的层覆盖。',
   'packages/core/system-prompt/src/index.ts', '④', '从 ④ preStep() 的 systemPrompt.assemble 拉出来', [
    (693, '入口：产出一份提示词组装结果'),
    (697, '先认住是哪个 session 的'),
    (705, '按作用域把外层到内层排成一串'),
    (707, '同名的段最后只留一个定义'),
    (708, '每层的登记记录也按名字收好'),
    (711, '外层先来，后面的层往同一格上追加'),
    (717, '最后留下这一轮真正生效的登记'),
   ], mark=(705, 711), gap='已提交段的差异计算、逐层遍历细节'),
 B('④-c', 'ctx.waterfall()', '插件排着队改同一个结果：不插手就调用 next 交给下一个，全不插手才走默认值。',
   'vendor/cordis/src/events.ts', '④', '从 ④ preStep() 的 dispatch.waterfall 拉出来', [
    (250, '入口：挂点名 + 载荷 + 一个默认实现'),
    (251, '按名字把监听器取出来'),
    (252, '最后一个参数就是「没人插手时」的默认值'),
    (253, '从头开始一个个叫'),
    (254, '取队首'),
    (255, '取空了，就执行默认值'),
    (257, '插件主动调 next，等于把机会交给下一位'),
    (263, '把当前载荷连着 next 一起交给这个插件'),
    (266, '启动第一位'),
   ], mark=(255, 257, 263), gap='重复调用 next 的报错'),
 B('⑤-a', 'prepareRequest()', '定下这一步的请求配置，并把 provider 适配器绑好；配置不许和备料阶段定的模型打架。',
   'packages/core/agent-loop/src/agent.ts', '⑤', '从 ⑤ step() 的 prepareRequest 拉出来', [
    (594, '入口：拿位置、模型选择和取消信号'),
    (604, '输出上限从实例选项取'),
    (608, '没记过请求头时，输出上限就是配置的种子'),
    (611, '给插件一次改配置的机会，挂点叫 agent/request'),
    (617, '插件不能临时把 provider 换掉'),
    (627, '适配器没登记的错误单独接住'),
    (629, '真正去绑定适配器'),
    (633, '把配置和准备好的调用一起交回去'),
   ], mark=(611, 629), gap='逐项校验、错误分支'),
 B('⑤-b', 'buildRequest()', '日志先被投影成 messages，再冻住，最后和请求头、工具面拼成真正发给模型的请求。',
   'packages/core/agent-loop/src/agent.ts', '⑤', '从 ⑤ step() 的 buildRequest 拉出来', [
    (637, '入口：配置 + 适配器 + 工具面 + 位置'),
    (646, '记一下当前消息面是第几版'),
    (648, '请求头按固定规则拼'),
    (660, '第一次 / 重启后，落一条 request/header'),
    (667, '配置变了，也落一条 change 请求头'),
    (703, '上下文窗口等信息变了，补一条 request/context'),
    (709, '关键一句：把内存日志投影成模型要的 messages'),
    (712, '投影出来的消息逐个冻住，不许再改'),
    (716, '拼请求：配置 + 消息 + 工具 + 会话号'),
    (724, '返回这份冻好的请求'),
   ], mark=(709, 716), gap='工具增删的 developer/message、请求头系列标记'),
 B('⑤-c', 'AssistantStreamAttempt.push() / settle()', '一个 chunk 只快照一次；收尾时先落盘再发 end 帧，顺序不能反。',
   'packages/core/agent-loop/src/assistant-stream.ts', '⑤', '从 ⑤ step() 的 live.push / live.settle 拉出来', [
    (61, '入口：模型吐出一个 chunk'),
    (62, '先带时间戳存进累积器，只存这一次'),
    (63, '同一份再喂给块组装器'),
    (64, '然后广播给界面和订阅者'),
    (79, '收尾入口：事件类型 + 一个「落盘」回调'),
    (84, '先试着落盘'),
    (85, '落盘成功才拿到事件编号'),
    (91, '标记这次输出已经终结'),
    (92, '最后才发 end 帧，带上刚拿到的编号'),
   ], mark=(62, 85, 92), gap='chunk 帧字段、落盘失败时的 abandon'),
 B('⑥-a', 'Inbox.splice() / mutate()', '工具结果回填、用户消息入队，走的是同一个队列变更实现：算准位置 → 改队列 → 记一条日志。',
   'packages/core/agent-loop/src/inbox.ts', '⑥', '从 ⑥ 工具结果回填进 next-step 拉出来', [
    (260, '入口：往哪条队列、从哪开始、删几条、插哪些'),
    (266, '统一交给 mutate 处理'),
    (280, 'mutate 才是唯一改队列的地方'),
    (287, '拿出两条队列'),
    (299, '什么都没改就直接返回'),
    (301, '把这次变更记成一个不可改的事件'),
    (308, '真的改队列'),
    (309, '再往日志里落一条 agent/inbox/spliced'),
    (313, '新插进来的逐个发通知'),
   ], mark=(308, 309), gap='下标夹取、被顶掉消息的处理'),
]

EDGES = [
 ('①', '②', '起一台驱动，进去第一件事就是调 kick()'),
 ('②', '③', '驱动里反复调 turn()，一轮一轮往外跑'),
 ('③', '④', '每轮先开 turn/start，再让 preStep 备料'),
 ('④', '⑤', '备料没被插件拒掉，才把结果交给 step'),
 ('⑤', '⑥', '模型点名了工具，就交给 tools.execute 跑批'),
]


def card_lines(c):
    full = ag.REPO + '/' + c['file']
    src = open(full, encoding='utf-8').read().split('\n')
    out, prev = [], None
    for n, note in c['rows']:
        if prev is not None and n - prev > 1:
            out.append((None, '⋮ 省略 %d 行 · %s' % (n - prev - 1, c['gap']), 'gap'))
        line = (src[n - 1] if n - 1 < len(src) else '').replace('\t', '  ').rstrip()
        indent = len(line) - len(line.lstrip(' '))
        out.append((None, '// ' + note, 'note', indent))
        out.append((n, line.lstrip(' '), 'code', n in c['mark'], indent))
        prev = n
    return out


def measure(c, w):
    lines = card_lines(c)
    return dict(c=c, w=w, lines=lines,
                h=TITLE_H + SUB_H + PAD_Y * 2 + len(lines) * LINE_H,
                start=min(n for n, _ in c['rows']), end=max(n for n, _ in c['rows']))


def draw_card(o, card, x, y, maxcode, branch=False):
    c, w, h = card['c'], card['w'], card['h']
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#282c34" stroke="#1f2329"/>')
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{TITLE_H + SUB_H}" rx="9" fill="#333944"/>')
    tag = c['tag']
    tagw = 54 if branch else 34
    o.append(f'<rect x="{x+PAD_X}" y="{y+7}" width="{tagw}" height="18" rx="5" '
             f'fill="{"#8a4b2a" if branch else "#a13434"}"/>')
    o.append(f'<text x="{x+PAD_X+tagw/2}" y="{y+20}" font-family={FONT!r} font-size="11" '
             f'font-weight="700" fill="#fff" text-anchor="middle">{tag}</text>')
    o.append(f'<text x="{x+PAD_X+tagw+10}" y="{y+21}" font-family={FONT!r} font-size="12.8" '
             f'font-weight="700" fill="#ff8787">{ag.esc(c["title"])}</text>')
    disp = os.path.basename(c['file'])
    o.append(f'<text x="{x+w-PAD_X}" y="{y+21}" font-family={FONT!r} font-size="10" '
             f'fill="#8c949f" text-anchor="end">{ag.esc(disp)}:{card["start"]}–{card["end"]}</text>')
    sub = c['sub'] if len(c['sub']) <= 96 else c['sub'][:95] + '…'
    o.append(f'<text x="{x+PAD_X}" y="{y+TITLE_H+16}" font-family={FONT!r} font-size="11.2" '
             f'fill="#b9c2ce">{ag.esc(sub)}</text>')
    o.append(f'<path d="M{x+PAD_X+38} {y+TITLE_H+SUB_H} V{y+h-6}" stroke="#3b414b" stroke-width="1"/>')
    yy = y + TITLE_H + SUB_H + PAD_Y
    for item in card['lines']:
        n, line, kind = item[0], item[1], item[2]
        mark = item[3] if len(item) > 3 else False
        if kind == 'gap':
            t = line if len(line) <= MAX_NOTE else line[:MAX_NOTE - 1] + '…'
            o.append(f'<text x="{x+PAD_X+46}" y="{yy+12}" font-family={FONT!r} font-size="10" '
                     f'fill="#6f7885">{ag.esc(t)}</text>')
        elif kind == 'note':
            off = (item[3] if len(item) > 3 else 0) * FS * 0.6
            lim = MAX_NOTE - (item[3] if len(item) > 3 else 0)
            t = line if len(line) <= lim else line[:lim - 1] + '…'
            o.append(f'<text x="{x+PAD_X+46+off:.1f}" y="{yy+12}" font-family={FONT!r} font-size="10.9" '
                     f'fill="#7ec699">{ag.esc(t)}</text>')
        else:
            ind = item[4] if len(item) > 4 else 0
            off = ind * FS * 0.6
            lim = maxcode - ind
            t = line if len(line) <= lim else line[:lim - 1] + '…'
            if mark:
                o.append(f'<rect x="{x+PAD_X+40+off:.1f}" y="{yy+1}" width="{w-PAD_X*2-40-off:.1f}" '
                         f'height="{LINE_H-1}" rx="3" fill="none" stroke="#e03131" stroke-width="1.2"/>')
            o.append(f'<text x="{x+PAD_X+26}" y="{yy+12}" font-family={FONT!r} font-size="10.6" '
                     f'fill="#5c6370" text-anchor="end">{n}</text>')
            o.append(f'<text x="{x+PAD_X+46+off:.1f}" y="{yy+12}" font-family={FONT!r} font-size="{FS}" '
                     f'fill="#d4d4d4">{ag.colorize(t)}</text>')
        yy += LINE_H


def label(o, x, y, text, size=11.5, anchor='middle'):
    o.append(f'<text x="{x}" y="{y}" font-family={FONT!r} font-size="{size}" fill="#e03131" '
             f'text-anchor="{anchor}" stroke="#ffffff" stroke-width="4" paint-order="stroke" '
             f'stroke-linejoin="round">{ag.esc(text)}</text>')


def render():
    mains = [measure(c, CARD_MAIN_W) for c in MAIN]
    branches = [measure(c, CARD_BRANCH_W) for c in BRANCH]
    # 分组布局：一组 = 一张主线卡 + 挂在它右边的若干支线卡。
    # 支线只在自己的组里排，箭头就是同组内的短折线，不再跨整幅图。
    y = HEADER_H + 20
    for m in mains:
        gb = [b for b in branches if b['c']['anchor'] == m['c']['tag']]
        m['y'] = y
        m['group_y'] = y
        byy = y + 20
        for b in gb:
            b['y'] = byy
            byy += b['h'] + BRANCH_GAP
        branch_h = byy - (y + 20) - (BRANCH_GAP if gb else 0)
        m['group_h'] = max(m['h'], branch_h)
        m['has_branch'] = bool(gb)
        y += m['group_h'] + MAIN_GAP
    H = y + 76
    bytag = {m['c']['tag']: m for m in mains}

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         '<defs><marker id="ar" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
         '<path d="M0,0 L10,4 L0,8 z" fill="#e03131"/></marker></defs>']

    # 分组底色：一组一条横带，主线卡与它拉出的支线卡落在同一条带里
    for i, m in enumerate(mains):
        gy, gh = m['group_y'], m['group_h']
        o.append(f'<rect x="{MAIN_X-24}" y="{gy-10}" width="{W-MAIN_X}" height="{gh+20}" rx="10" '
                 f'fill="{"#f7f9fb" if i % 2 == 0 else "#fcfaf8"}" '
                 f'stroke="{"#e9edf2" if i % 2 == 0 else "#f2ede7"}" stroke-width="1"/>')
        o.append(f'<path d="M{RAIL_X} {gy+8} V{gy+gh-8}" stroke="#e6c9b8" stroke-width="2" '
                 f'stroke-dasharray="7 7"/>')
    o.append(f'<text x="{MAIN_X}" y="100" font-family={FONT!r} font-size="17" font-weight="700" '
             f'fill="#1f2329">主线 · 顺着读：一组一格，函数按调用顺序往下走</text>')
    o.append(f'<text x="{MAIN_X}" y="124" font-family={FONT!r} font-size="12" fill="#6b7280">'
             f'① → ⑥ 每个框就是一个函数，框里是它的真实源码行；红实线写清下一步为什么走过去</text>')
    o.append(f'<text x="{BRANCH_X}" y="100" font-family={FONT!r} font-size="17" font-weight="700" '
             f'fill="#8a4b2a">支线 · 挂在本组主线卡右边：一处一个函数</text>')
    o.append(f'<text x="{BRANCH_X}" y="124" font-family={FONT!r} font-size="12" fill="#6b7280">'
             f'红虚线 = 从本组主线函数拉出的分支；看完回到主线继续往下</text>')
    o.append(f'<path d="M{MAIN_X-24} {HEADER_H-6} H{W-24}" stroke="#e5e7eb" stroke-width="1"/>')

    # 主线红箭头
    for a, b, text in EDGES:
        ma, mb = bytag[a], bytag[b]
        x = MAIN_X + CARD_MAIN_W // 2
        y1, y2 = ma['y'] + ma['h'], mb['y']
        o.append(f'<path d="M{x} {y1} L{x} {y2}" stroke="#e03131" stroke-width="1.9" '
                 f'fill="none" marker-end="url(#ar)"/>')
        label(o, x + 12, (y1 + y2) // 2 + 4, text, 12, 'start')

    # 回到 turn 的回路（工具结果进 next-step，turn 再转一圈）
    last, m3 = mains[-1], bytag['③']
    lx = MAIN_X - 44
    ey = m3['y'] + TITLE_H + 16
    o.append(f'<path d="M{MAIN_X} {last["y"]+last["h"]-40} H{lx} V{ey} H{MAIN_X-2}" '
             f'stroke="#e03131" stroke-width="1.8" fill="none" stroke-dasharray="8 6" '
             f'marker-end="url(#ar)"/>')
    o.append(f'<text x="{lx-12}" y="{(ey+last["y"])//2}" transform="rotate(-90 {lx-12} {(ey+last["y"])//2})" '
             f'font-family={FONT!r} font-size="11.5" fill="#e03131" text-anchor="middle" '
             f'stroke="#ffffff" stroke-width="4" paint-order="stroke">'
             f'工具结果进 next-step 队列 → 回到 ③ 再转一圈；没工具就写 turn/end 收尾</text>')

    # 支线：从主线某个函数的右边缘折到支线轨道，再进入对应的分支卡
    fan = {}
    for b in branches:
        anchor = b['c']['anchor']
        k = fan.get(anchor, 0)
        fan[anchor] = k + 1
        m = bytag[anchor]
        sy = m['y'] + TITLE_H + 40 + k * 30
        if sy > m['y'] + m['h'] - 14:
            sy = m['y'] + m['h'] - 14
        ty = b['y'] + TITLE_H + 16
        d = (f'M{MAIN_X+CARD_MAIN_W} {sy} H{RAIL_X} V{ty} H{BRANCH_X}')
        o.append(f'<path d="{d}" stroke="#e03131" stroke-width="1.7" fill="none" '
                 f'stroke-dasharray="7 5" marker-end="url(#ar)"/>')
        o.append(f'<circle cx="{MAIN_X+CARD_MAIN_W}" cy="{sy}" r="4" fill="#e03131"/>')
        label(o, BRANCH_X + 12, b['y'] - 12, b['c']['frm'], 11.5, 'start')

    for m in mains:
        draw_card(o, m, MAIN_X, m['y'], MAX_CODE_MAIN)
    for b in branches:
        draw_card(o, b, BRANCH_X, b['y'], MAX_CODE_BRANCH, True)

    foot = H - 34
    o.append(f'<text x="{MAIN_X}" y="{foot}" font-family={FONT!r} font-size="11.5" fill="#6b7280">'
             f'每行上方绿色 // 是这一行在干什么 · 红框是重点行 · ⋮ 写明省掉的是什么'
             f'　|　红实线 = 主线往下走 · 红虚线 = 从主线拉出的支线</text>')
    o.append('</svg>')
    open(OUT + '/g30.svg', 'w', encoding='utf-8').write('\n'.join(o))
    print('g30.svg', W, 'x', H, len(mains), 'main', len(branches), 'branch', len(EDGES), 'arrows')
    return dict(id='g30', title='执行链路：主线函数顺着走，支线从这里拉出来',
                w=W, h=H, blocks=len(mains) + len(branches), edges=len(EDGES) + len(branches))


if __name__ == '__main__':
    meta = json.load(open(OUT + '/aspect-graphs.json', encoding='utf-8'))
    info = render()
    meta = [info] + [m for m in meta if m['id'] != 'g30']
    open(OUT + '/aspect-graphs.json', 'w', encoding='utf-8').write(
        json.dumps(meta, ensure_ascii=False, indent=2))
