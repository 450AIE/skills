"""把 3.1-3.8 八个方面渲染成可缩放的源码截图图集。

和旧 01-07 图同一套视觉：深色代码卡、真实行号、VS Code Dark+ 着色、
中文 // 注释插在对应源码行上方、红箭头带链路说明、重点行画红框。

只挑核心行：错误处理、边界校验、JSDoc、日志行一律不进卡；
行号不连续的地方显式写一行「⋮ 省略 N 行」，说明省掉的是什么。
"""
import os, re, html, json

REPO = r'C:/Users/11048/WorkBuddy/2026-12-02-14-40-54/deepseek-harness'
PKGS = r'C:/Users/11048/AppData/Local/Temp/fk2'
OUT = REPO + '/docs/excalidraw'
FONT = '"Consolas","Microsoft YaHei",monospace'
KW = set('const let var function return if else for while await async new class extends implements import export from try catch finally throw typeof instanceof static readonly private public protected this super as of in break continue null undefined true false type interface get set delete void yield do switch case default'.split())


def C(title, file, rows, mark=(), gap='与结论无关的配置、校验和分支', path=None):
    """一张代码卡。rows = [(真实行号, '这句在干什么 / 为什么'), ...]"""
    return dict(title=title, file=file, rows=rows, mark=set(mark), gap=gap, path=path)


def S(id, title, cards, edges):
    return dict(id=id, title=title, cards=cards, edges=edges)


SA = PKGS + '/sa/package/lib/index.js'
SESSRC = PKGS + '/deepseek-ai-dsh-session-0.3.0-rc.1/src'
CMPJS = r'C:/Users/11048/AppData/Local/Temp/cmppkgs/deepseek-ai-dsh-compaction-basic-0.0.1-rc.3/package/lib/index.js'

SHEETS = [
 S('g31', '插件：一句配置装一个零件，跑起来只在固定位置被叫到', [
  C('① 配置清单：一行 = 一个零件', 'packages/bundle/base/cordis.patch.yml', [
    (533, '这里写的是「装谁」，不是逻辑：换实现只改这一行'),
    (534, '名字对应一个 npm 包，启动时按名字去装'),
    (545, '提示词也是插件，不是框架里写死的一段'),
    (546, '所以人设、工具、模型全都能替换'),
    (548, '人设默认是空的，由部署方填'),
  ], mark=(533,)),
  C('② 装之前先说清「我依赖谁」', 'packages/core/agent-loop/src/index.ts', [
    (289, '循环本身也只是个普通服务，没有内核特权'),
    (290, '六个名字写在这儿：缺一个，整个插件就不启动'),
  ], mark=(290,)),
  C('③ 服务一构造，就把自己登记进去', 'vendor/cordis/src/service.ts', [
    (45, '每个服务拿到的 ctx，就是它看世界的窗口'),
    (56, '先把 ctx 存下来，子类也能读'),
    (60, '这一行才真正登记：别人按名字就能查到它'),
  ], mark=(60,)),
  C('④ 一句 ctx.plugin() 造出一条装载记录', 'vendor/cordis/src/registry.ts', [
    (318, '函数、类、{apply} 三种写法统一成同一个入口'),
    (330, 'new Fiber 只是建对象，插件体这时候还没跑'),
    (331, 'await 它 = 等这条装载真正就绪'),
  ], mark=(330,)),
  C('⑤ 依赖到齐了，插件体才开始跑', 'vendor/cordis/src/fiber.ts', [
    (642, '按名字去服务表里查实现'),
    (644, '只要缺一个，就整体停在「未激活」'),
    (649, '算出来的状态交给下面这段'),
    (660, '从「缺」变「齐」，才真正开始加载'),
    (661, '这就是热重载能成立的原因'),
  ], mark=(660,)),
  C('⑥ ctx 是代理：属性是现查的', 'vendor/cordis/src/context.ts', [
    (76, '每个 ctx 都是 Proxy 包出来的，读属性才去查'),
    (80, '内置服务和插件服务走同一条查找路径'),
  ], mark=(76,)),
  C('⑦ 循环里第一处固定挂点', 'packages/core/agent-loop/src/agent.ts', [
    (297, 'waterfall：插件排着队，能改上一个的结果'),
    (298, '把「这一步领到的消息、模型」交给插件看'),
    (301, '环境消息只是候选，还没进日志'),
    (304, '插件不插手时，就用原来那批消息继续'),
  ], mark=(297,)),
  C('⑧ 工具调用也有固定挂点', 'packages/core/tools/src/pipeline.ts', [
    (271, '准不准跑，由插件排队决定，默认放行'),
    (272, '没插件插手就是 allow'),
    (274, '只有判成 ask 才去问人'),
    (275, '被拒的调用根本不会进执行包装'),
    (284, '放行之后还有工具自带的最后一道检查'),
  ], mark=(271,)),
  C('⑨ 依赖齐了才真正执行插件体', 'vendor/cordis/src/fiber.ts', [
    (703, '装载入口：epoch 从「缺」变「齐」时进来'),
    (704, '把这一刻查到的服务整份记成 committed'),
    (713, 'epoch 没再变，才执行插件体'),
    (394, '这一行才真正跑 apply 里的代码'),
    (396, '插件返回的撤销函数，当场收进账本'),
  ], mark=(713, 394), gap='并发装载与错误收敛'),
  C('⑩ 挂上去的能力都记在 fiber 的账上', 'vendor/cordis/src/fiber.ts', [
    (446, 'ctx.effect 的落点：所有登记都过这里'),
    (452, '这一个 effect 自己收着一批撤销函数'),
    (477, '插件 yield 一个，就收一个'),
    (548, '整包 wrapper 挂到 fiber 的账上'),
  ], mark=(548,), gap='运行时栈与标签信息'),
  C('⑪ 卸载按账倒序撤干净', 'vendor/cordis/src/fiber.ts', [
    (734, '卸载入口'),
    (738, '还有依赖方没走，就先等着'),
    (742, '把账清空，逐个执行撤销函数'),
    (459, '同一个 effect 内部是倒着冲的'),
  ], mark=(742, 459), gap='错误汇总与状态收尾'),
 ], [
  ('① 配置清单：一行 = 一个零件', '② 装之前先说清「我依赖谁」', '清单决定装谁，依赖表决定它何时能跑'),
  ('② 装之前先说清「我依赖谁」', '③ 服务一构造，就把自己登记进去', '服务构造时自己登记，不靠别人注册'),
  ('③ 服务一构造，就把自己登记进去', '④ 一句 ctx.plugin() 造出一条装载记录', '登记完，装载记录才能查到服务'),
  ('④ 一句 ctx.plugin() 造出一条装载记录', '⑤ 依赖到齐了，插件体才开始跑', 'Fiber 盯住服务表，齐了才执行'),
  ('⑤ 依赖到齐了，插件体才开始跑', '⑥ ctx 是代理：属性是现查的', '服务换了，ctx 读到的是新实现'),
  ('⑥ ctx 是代理：属性是现查的', '⑦ 循环里第一处固定挂点', '循环按名字要服务，走到挂点'),
  ('⑦ 循环里第一处固定挂点', '⑧ 工具调用也有固定挂点', '一步里出现工具调用，就进工具挂点'),
  ('⑧ 工具调用也有固定挂点', '⑨ 依赖齐了才真正执行插件体', '回到装载期：挂点能存在，是因为插件体已经跑过'),
  ('⑨ 依赖齐了才真正执行插件体', '⑩ 挂上去的能力都记在 fiber 的账上', '插件体里的每句登记，都落到同一本账'),
  ('⑩ 挂上去的能力都记在 fiber 的账上', '⑪ 卸载按账倒序撤干净', '有账才能按相反顺序撤干净'),
 ]),

 S('g32', '工具与权限：一次调用过六道关，审批的是人不是模型', [
  C('① 三档预设就是两件事的组合', 'packages/bundle/base/cordis.patch.yml', [
    (277, '预设表：三档，默认走中间那档'),
    (278, '只读档'),
    (280, '只读也要问人'),
    (281, '默认档：能改工作区'),
    (283, '默认档也要问人'),
    (284, '全放开档'),
    (286, '只有这一档不问人'),
  ], mark=(281, 283)),
  C('② 审批是个可选服务，应答者是人', 'packages/bundle/base/cordis.patch.yml', [
    (269, '审批服务单独装，没装就没有这一环'),
    (270, '名字里就写着 user：按钮由人来点'),
    (272, '不是全放开档，策略就是 ask'),
  ], mark=(270,)),
  C('③ 第一道闸：谁说了算', 'packages/core/tools/src/pipeline.ts', [
    (270, '开一个 waterfall，让插件依次改判'),
    (271, '挂点名叫「执行前」，结果有四种'),
    (272, '默认放行'),
    (274, '判成 ask 才往下走'),
    (275, '问完人，把答复并回决策里'),
  ], mark=(271,)),
  C('④ 最后一道检查由工具自己带', 'packages/core/tools/src/index.ts', [
    (542, '全局守卫 + 这个 Agent 链路上的守卫，逐个过'),
    (543, '一层里每个守卫都看一遍'),
    (544, '给个理由就当场拒绝'),
    (545, '全过才算真的放行'),
  ], mark=(544,)),
  C('⑤ 真要执行时，钩子能整个替换调用体', 'packages/core/tools/src/pipeline.ts', [
    (379, '又一个 waterfall，这次包住的是执行'),
    (380, '插件可以在这里加超时、加日志'),
    (381, '不插手才落到真正的工具体'),
    (383, '拿到的结果统一成一种格式'),
  ], mark=(380,)),
  C('⑥ 结果还能被改，最后冻结', 'packages/core/tools/src/pipeline.ts', [
    (577, '后置 waterfall：插件可以改内容'),
    (578, '默认接受原结果'),
    (582, '也可以整条判失败，把纠正意见写给模型'),
    (584, '定稿：冻结后谁都不能再改'),
  ], mark=(584,)),
  C('⑦ Code Mode 就是 PTC：模型写一段程序', 'packages/bundle/base/cordis.patch.yml', [
    (419, 'PTC 运行时也是插件，按需装'),
    (420, '用 Node 跑模型写的那段程序'),
    (422, '工作流把多个工具调用收进一次脚本'),
    (423, '脚本跑在全新进程里，环境变量是空的'),
  ], mark=(420,)),
  C('⑧ 一次调用先拷参数、编号、冻住', 'packages/core/tools/src/pipeline.ts', [
    (181, '建执行体的入口'),
    (185, '编号从根调用继承，不另起一套'),
    (195, '参数当场拍成快照，不让原对象再变'),
    (230, '参数必须能原样往返 JSON，否则当场拒绝'),
    (225, '工具自带的结果定型函数也在这时抄下来'),
  ], mark=(195, 230), gap='找不到工具时的拒绝分支'),
  C('⑨ 三阶段：prepare → dispatch → complete', 'packages/core/tools/src/pipeline.ts', [
    (261, 'prepare：权限、问人、守卫都在这一段'),
    (333, 'dispatchToolBody：真正跑到工具体'),
    (350, '跑完先归一成标准结果'),
    (375, 'dispatch：执行挂点在这里包住调用'),
    (425, 'complete：收尾阶段的入口'),
    (463, 'finish：定稿、投影、通知都在这里过一遍'),
  ], mark=(261, 375, 425), gap='取消与异常分支'),
  C('⑩ 结果归一后才算数', 'packages/core/tools/src/pipeline.ts', [
    (625, '工具体返回什么，都先转成同一种结果形状'),
    (630, '内容块在这里定下来'),
    (658, '挂点替换过的返回值也要归一'),
    (677, '定稿时把结果深冻，之后谁都不能改'),
    (619, '最后盖一个「权威结果」标记'),
  ], mark=(625, 677), gap='错误文案与投影器失败'),
 ], [
  ('① 三档预设就是两件事的组合', '② 审批是个可选服务，应答者是人', '预设里的审批策略落到审批服务'),
  ('② 审批是个可选服务，应答者是人', '③ 第一道闸：谁说了算', '插件判成 ask，才去问人'),
  ('③ 第一道闸：谁说了算', '④ 最后一道检查由工具自己带', '放行了也要过工具自带的检查'),
  ('④ 最后一道检查由工具自己带', '⑤ 真要执行时，钩子能整个替换调用体', '检查过了才允许执行'),
  ('⑤ 真要执行时，钩子能整个替换调用体', '⑥ 结果还能被改，最后冻结', '结果回到管线收束'),
  ('⑥ 结果还能被改，最后冻结', '⑦ Code Mode 就是 PTC：模型写一段程序', 'PTC 脚本也走同一条管线'),
  ('⑦ Code Mode 就是 PTC：模型写一段程序', '⑧ 一次调用先拷参数、编号、冻住', '退回管线开头：每个调用先变成一份冻好的输入'),
  ('⑧ 一次调用先拷参数、编号、冻住', '⑨ 三阶段：prepare → dispatch → complete', '冻好的输入依次过三个阶段'),
  ('⑨ 三阶段：prepare → dispatch → complete', '⑩ 结果归一后才算数', '不管哪个阶段给的结果，都要归一再定稿'),
 ]),

 S('g33', '沙箱：真正被管住的只有「往工作区外写文件」', [
  C('① 沙箱也是一排插件', 'packages/bundle/base/cordis.patch.yml', [
    (250, '沙箱能力由插件提供'),
    (251, '本地实现：靠操作系统自带的隔离手段'),
    (253, '策略插件决定当前是哪一档'),
    (254, '策略与能力分开，换档不用重装'),
    (259, '跑命令时套隔离的那个插件'),
    (260, '名字里带 bash-sandbox'),
  ], mark=(259,)),
  C('② 三档：能写哪儿 + 要不要问人', 'packages/bundle/base/cordis.patch.yml', [
    (277, '一档一行，配置就是边界'),
    (279, '只读档：哪儿都不许写'),
    (280, '只读档仍要问人'),
    (282, '默认档：只许写工作区'),
    (283, '默认档也要问人'),
    (285, '全放开档'),
    (286, '这一档不问人'),
  ], mark=(282,)),
  C('③ 越界是系统直接挡，不是程序自己判', 'packages/bundle/base/cordis.patch.yml', [
    (261, 'Windows 上换成 PowerShell 版本，隔离手段随系统变'),
    (263, '唯一的运行约束是超时：60 秒'),
    (267, '另一个平台才启用它'),
  ], mark=(263,)),
  C('④ 只有「另起进程」的那一族会被套上', 'packages/bundle/base/cordis.patch.yml', [
    (419, '模型写脚本用的运行时'),
    (420, '脚本是全新进程，正好能套隔离'),
    (422, '多工具一次跑完的工作流'),
    (423, '也落在进程里，跟着一起被管'),
  ], mark=(420,)),
  C('⑤ 读写文件的工具不走这套隔离', 'packages/bundle/base/cordis.patch.yml', [
    (559, '文件系统自己有一份带边界的实现'),
    (560, '名字里带 fs-sandbox：读写工具走这里'),
  ], mark=(560,)),
 ], [
  ('① 沙箱也是一排插件', '② 三档：能写哪儿 + 要不要问人', '插件装好，策略决定当前档位'),
  ('② 三档：能写哪儿 + 要不要问人', '③ 越界是系统直接挡，不是程序自己判', '档位落到具体的隔离手段'),
  ('③ 越界是系统直接挡，不是程序自己判', '④ 只有「另起进程」的那一族会被套上', '隔离只在启动新进程那一刻套上'),
  ('④ 只有「另起进程」的那一族会被套上', '⑤ 读写文件的工具不走这套隔离', '不另起进程的，靠工具自己的边界'),
 ]),

 S('g34', '提示词：从段注册到拼出成品，再只发增量', [
  C('① 人设是系统提示词里的两个段', 'packages/core/system-prompt/src/index.ts', [
    (248, '开头那段的名字'),
    (251, '结尾那段的名字'),
    (325, '开头模板，部署方填'),
    (330, '结尾模板，也由部署方填'),
    (493, '不填就默认空串'),
    (494, '结尾同样默认空串'),
  ], mark=(325, 330), gap='配置校验与模板说明'),
  C('② 35 个段各有固定编号', 'packages/core/system-prompt/src/index.ts', [
    (191, '位置表：段名 → 数字，顺序是集中分配的'),
    (192, '机器身份排在最前'),
    (193, '人设开头紧随其后'),
    (195, '团队规则排在更后面'),
    (227, '人设结尾落在最后'),
    (574, '插件从这张表里取自己那格的编号'),
  ], mark=(191, 574), gap='中间的工具与上下文位置'),
  C('③ 段由 section() 登记进所在层', 'packages/core/system-prompt/src/index.ts', [
    (547, '注册入口：一个段 = 名字 + order + 文本'),
    (556, '登记动作挂在 fiber 的账上，卸载自动撤'),
    (557, '同名段在这一层排成一列'),
    (558, '写回这一层的登记表'),
    (559, '新登记追加到末尾'),
    (560, '撤销时记下顺序，后面能看出它退休了'),
  ], mark=(547, 559), gap='order 合法性与退休文案的校验'),
  C('④ 变量和工具清单也走登记', 'packages/core/system-prompt/src/index.ts', [
    (624, '工具清单由提供者登记'),
    (628, '同样是 fiber 账上的一条 effect'),
    (640, '变量由「名字 + 求值函数」登记'),
    (646, '写进当前层的变量表'),
  ], mark=(624, 640), gap='变量名合法性校验'),
  C('⑤ 排序规则：编号小的在前，同号按名字', 'packages/core/system-prompt/src/index.ts', [
    (306, '段的比较器'),
    (307, '先减 order，相等再按名字比，跟机器语言环境无关'),
    (284, '工具清单另有一套顺序：名字表指定或按字母排'),
  ], mark=(307,), gap='比较器的内部辅助'),
  C('⑥ assemble()：从外层到内层收齐登记', 'packages/core/system-prompt/src/index.ts', [
    (693, '装配入口：每次请求前重算一遍'),
    (697, '先认住是哪个 session 的'),
    (705, '把作用域从外到内排成一串'),
    (706, '全局层排在最前'),
    (711, '同名段把外层登记接在前面'),
    (712, '同名段的生效定义由更靠内的层覆盖'),
    (717, '最后留下这一轮真正生效的登记'),
  ], mark=(705, 712), gap='已提交段的差异与退休处理'),
  C('⑦ 变量现算一次，工具清单收一份', 'packages/core/system-prompt/src/index.ts', [
    (751, '变量结果先清空，不复用上一次的'),
    (753, '逐层取登记的求值函数'),
    (754, '现在就算出值，写进变量表'),
    (760, '把各层的工具提供者拉平'),
    (764, '每个提供者现算一次'),
    (768, '参数深拷一份，防止之后被改'),
    (771, '收进这一步的工具清单'),
    (793, '按配置顺序或名字排好；顺序变了，缓存前缀就废'),
  ], mark=(754, 793), gap='已知名字收集与顺序校验'),
  C('⑧ 段排好队，逐个求值成 sections', 'packages/core/system-prompt/src/index.ts', [
    (776, '按 ⑤ 的比较器把所有段排一遍'),
    (781, '排完的结果放这里'),
    (783, '逐个处理'),
    (784, '文本是函数就现算，不是就直接拿'),
    (785, '一段 = 名字 + 编号 + 文本'),
    (791, '收进 sections 数组'),
    (798, '段、上下文、变量合起来就是一份成品'),
  ], mark=(776, 784), gap='complete 段的唯一性检查'),
  C('⑨ renderPrompt()：把段文本拼成一个字符串', 'packages/core/system-prompt/src/index.ts', [
    (350, '真正把段拼成提示词字符串的函数'),
    (351, '退休段不进正文'),
    (352, '允许插值的段过一遍 {{变量}} 替换'),
    (353, '每段去掉首尾空白'),
    (354, '空段丢掉，不留空行'),
    (355, '段与段之间用空行隔开'),
    (409, '插值就是扫 {{}} 引用'),
  ], mark=(350, 355), gap='插值引用不合法时的报错'),
  C('⑩ 整份成品最后还能被插件改写', 'packages/core/system-prompt/src/index.ts', [
    (798, '先合成一份 PromptPresentation'),
    (799, '挂点叫 system-prompt/assemble，插件在这里拿整份'),
    (800, '交出去的是成品加装配上下文'),
    (801, '没人插手就原样返回'),
    (805, '改写结果摊开'),
    (806, '段再按比较器排一次，防止插件打乱顺序'),
  ], mark=(799, 806), gap='complete 段与上下文抑制的特殊处理'),
  C('⑪ 成品段再插值、去空格、查重名', 'packages/core/system-prompt/src/index.ts', [
    (820, '把展示用的段转成落盘用的段'),
    (821, '这里才做插值，结果与 ⑨ 的口径一致'),
    (826, '普通段保留名字、编号、去空格后的文本'),
    (830, '同名段不许出现两次'),
    (831, '成品连同工具清单、增量函数一起返回'),
  ], mark=(821, 830), gap='退休段分支'),
  C('⑫ systemUpdates()：只补差异，不重发整份', 'packages/core/system-prompt/src/index.ts', [
    (835, '入口：把日志里已提交的段对齐到这次装配的段'),
    (836, '先读日志里现在认了哪些段'),
    (838, '重试时若不需要重建，一条都不发'),
    (839, '算出这次该做 append 还是 replace'),
    (845, '首次提交：把新增的段作为 system 消息追加'),
    (850, '后续：逐条找出要被替换的旧节点'),
    (855, '替换写成 surfaceOp: replace，不动旧事件'),
    (858, '头部那一条最后写'),
    (860, '头部用 replace 覆盖，不是删日志'),
  ], mark=(839, 845, 860), gap='空消息占位与 compose 注释'),
  C('⑬ 请求头带上成品，消息从同一份日志折出', 'packages/core/agent-loop/src/agent.ts', [
    (647, '按固定规则拼请求信封'),
    (648, '配置（含系统提示词相关项）装进去'),
    (650, '工具清单也在信封里，有才带'),
    (709, '消息从内存日志投影，不是从磁盘读'),
    (716, '拼请求'),
    (718, '折好的消息放进来'),
    (724, '返回这份冻好的请求'),
  ], mark=(647, 709), gap='请求头差异比较与系列标记'),
  C('⑭ 环境信息走另一条管道：一条 user 消息', 'packages/core/agent-loop/src/runtime-context.ts', [
    (76, '拿当前环境快照，跟上一份比'),
    (79, '一模一样就不发，省得白占一轮'),
    (80, '第一次发的开场白'),
    (87, '包成 <system-reminder>，不是 system 角色'),
    (88, '造出来的其实是一条 user 消息'),
  ], mark=(87,), gap='快照结构拼装'),
  C('⑮ developer 消息只有一个用途：报工具增删', 'packages/core/agent-loop/src/agent.ts', [
    (675, '比一比这次和上次的工具有什么不同'),
    (681, '有增删才发这一条'),
    (682, '内容就是「加了谁 / 删了谁」'),
    (687, '走 developer 角色，模型据此更新工具认知'),
  ], mark=(681,), gap='新增/删除列表的构造'),
 ], [
  ('① 人设是系统提示词里的两个段', '② 35 个段各有固定编号', '人设只是位置表里的两个固定格'),
  ('② 35 个段各有固定编号', '③ 段由 section() 登记进所在层', '插件按位置登记自己的段'),
  ('③ 段由 section() 登记进所在层', '④ 变量和工具清单也走登记', '段、变量、工具三样都登记在同一套层里'),
  ('④ 变量和工具清单也走登记', '⑤ 排序规则：编号小的在前，同号按名字', '登记齐了，先定怎么排队'),
  ('⑤ 排序规则：编号小的在前，同号按名字', '⑥ assemble()：从外层到内层收齐登记', '按规则把各层登记收进来'),
  ('⑥ assemble()：从外层到内层收齐登记', '⑦ 变量现算一次，工具清单收一份', '登记是静态的，值要每次现算'),
  ('⑦ 变量现算一次，工具清单收一份', '⑧ 段排好队，逐个求值成 sections', '材料齐了，段按编号排好再逐个求值'),
  ('⑧ 段排好队，逐个求值成 sections', '⑨ renderPrompt()：把段文本拼成一个字符串', '段文本在这里真正拼成提示词'),
  ('⑨ renderPrompt()：把段文本拼成一个字符串', '⑩ 整份成品最后还能被插件改写', '拼好的成品留一处整体改写挂点'),
  ('⑩ 整份成品最后还能被插件改写', '⑪ 成品段再插值、去空格、查重名', '改写后的段再定稿成可落盘的形状'),
  ('⑪ 成品段再插值、去空格、查重名', '⑫ systemUpdates()：只补差异，不重发整份', '定稿段与日志已有段对比，只发差异'),
  ('⑫ systemUpdates()：只补差异，不重发整份', '⑬ 请求头带上成品，消息从同一份日志折出', '差异落进日志，请求头与消息一起发出'),
  ('⑬ 请求头带上成品，消息从同一份日志折出', '⑭ 环境信息走另一条管道：一条 user 消息', '系统段之外，环境快照另走一条管道'),
  ('⑭ 环境信息走另一条管道：一条 user 消息', '⑮ developer 消息只有一个用途：报工具增删', '工具清单变化时补一条通知'),
 ]),

 S('g35', '压缩：不是删历史，是给模型换一份更短的视图', [
  C('① 摘要一到，系统提示词头部重建', 'packages/core/system-prompt/src/projection.ts', [
    (41, '看到「压缩摘要」这个事件'),
    (42, '就打上需要重建的标记'),
    (44, '其余事件不影响这份状态'),
  ], mark=(42,)),
  C('② 三种动作都只改视图，不动日志', 'packages/core/session/src/surface.ts', [
    (582, 'append：往视图末尾加一个节点'),
    (583, '加的是事件序号，不是内容副本'),
    (584, 'replace：用新节点盖住一段旧节点'),
    (585, '压缩走的就是这一条，旧事件一条不少'),
    (588, 'project：只换某条消息长什么样'),
    (589, '换好的消息按原序号存起来'),
  ], mark=(584, 585)),
  C('③ 只有五种事件会变成消息', 'packages/core/session/src/surface.ts', [
    (129, '按事件类型分情况'),
    (132, '用户消息：直接就是要发的那条'),
    (133, '原样返回'),
    (140, '系统 / developer / 助手消息归一类'),
    (142, '空内容的直接丢掉，不留空位'),
    (144, '工具结果单独一类'),
    (145, '返回那条结果消息'),
    (150, '其余全折成 null：边界、尝试、调用记录都不给模型'),
  ], mark=(150,)),
  C('④ 序号必须连续，所以不能靠删事件压缩', 'packages/core/session/src/surface.ts', [
    (525, '折的时候先验序号'),
    (526, '对不上就报错，日志不允许有洞'),
    (528, '再看这条事件带的是哪种视图动作'),
  ], mark=(526,)),
  C('⑤ 环境快照被压掉后会重发完整版', 'packages/core/agent-loop/src/runtime-context.ts', [
    (57, '盯着日志里每条新事件'),
    (59, '是自己发的环境消息，就记下位置和内容'),
    (60, '记成「上一份快照」'),
    (63, '如果压缩恰好盖掉了它'),
    (64, '就清空记录：下一轮会重发完整快照'),
  ], mark=(64,)),
  C('⑥ 触发靠的是窗口大小', 'packages/core/agent-loop/src/agent.ts', [
    (690, '从这次请求里读出模型的窗口大小'),
    (695, '窗口和上下文一起存进请求上下文'),
    (701, '窗口变了就重算要不要压'),
  ], mark=(690,)),
  C('⑦ 阈值和保留量都是窗口的比值', CMPJS, [
    (106, '把策略换算成这次模型的实际 token 预算'),
    (109, '触发阈值 = 窗口 × 阈值比'),
    (110, '保留下限 = 窗口 × 保留比（也可直接给数）'),
    (881, '自动压缩时按这个窗口算预算'),
    (882, '没到阈值就什么都不做'),
  ], mark=(109, 110), gap='配置校验', path=CMPJS),
  C('⑧ 选段：从尾巴往前攒，攒够就停', CMPJS, [
    (379, '选段入口：只返回一段序号区间，不动日志'),
    (386, '从最后一条消息往回走'),
    (387, '把这一条的 token 数累加'),
    (389, '攒够保留量就停下：尾巴原样留着'),
    (393, '边界上不能劈开工具调用对，不行就继续往前退'),
    (397, '返回要被压掉的那段起点和终点'),
  ], mark=(386, 393), gap='序号对齐校验', path=CMPJS),
  C('⑨ 摘要的输入 = 原样回放被压那段', CMPJS, [
    (536, '先给选中的段拍一份快照'),
    (545, '输入由同一份日志里的这段现折出来'),
    (648, '造摘要输入：不是新开一个聊天'),
    (649, '系统提示词照抄请求头'),
    (651, '被压的每条事件按老规则折成消息'),
    (655, '折好的消息就是摘要模型要看的内容'),
  ], mark=(648, 651), gap='窗口变化检测', path=CMPJS),
  C('⑩ 摘要写回：一条事件 + 一次 replace', CMPJS, [
    (549, '调摘要模型，拿回摘要文本'),
    (556, '摘要必须比被压那段短，否则不换'),
    (583, '写回入口：一次提交完成'),
    (589, '落一条 compaction/summary 事件'),
    (598, '事件里记着被盖住的是哪几条节点'),
    (605, '紧接着追加一条带摘要的消息'),
    (607, '视图动作是 replace，覆盖选中那段'),
    (614, '被盖住的原事件序号也记上，日志一条不少'),
  ], mark=(589, 607), gap='来源标记与用量记录', path=CMPJS),
 ], [
  ('① 摘要一到，系统提示词头部重建', '② 三种动作都只改视图，不动日志', '摘要自己也是一条事件，走同一套视图'),
  ('② 三种动作都只改视图，不动日志', '③ 只有五种事件会变成消息', '视图节点再折成模型消息'),
  ('③ 只有五种事件会变成消息', '④ 序号必须连续，所以不能靠删事件压缩', '折的时候顺手验序号'),
  ('④ 序号必须连续，所以不能靠删事件压缩', '⑤ 环境快照被压掉后会重发完整版', '被盖掉的快照要补回来'),
  ('⑤ 环境快照被压掉后会重发完整版', '⑥ 触发靠的是窗口大小', '窗口大小决定什么时候做这件事'),
  ('⑥ 触发靠的是窗口大小', '⑦ 阈值和保留量都是窗口的比值', '窗口换算成阈值与保留下限'),
  ('⑦ 阈值和保留量都是窗口的比值', '⑧ 选段：从尾巴往前攒，攒够就停', '过了阈值才按保留量挑要压的那段'),
  ('⑧ 选段：从尾巴往前攒，攒够就停', '⑨ 摘要的输入 = 原样回放被压那段', '选出的段折成摘要模型的输入'),
  ('⑨ 摘要的输入 = 原样回放被压那段', '⑩ 摘要写回：一条事件 + 一次 replace', '摘要写回成一条事件，视图换成短版'),
 ]),

 S('g36', 'fork：在父日志的某条事件上切一刀，造一个全新会话', [
  C('① 入口：切点由调用方给', 'packages/core/session/src/index.ts', [
    (1149, 'boundary 是「切到第几条事件」，含这一条'),
    (1155, '先拿父日志的一份不可变快照'),
    (1156, '把切点解析成一个确定的序号'),
    (1157, '按这个序号造种子：新会话的开头'),
    (1158, '造一个新会话，把种子交给它'),
    (1160, '记下「继承了多少条」，后面才是它自己的'),
  ], mark=(1149, 1157)),
  C('② 不给切点，就取父的最后一条', 'packages/core/session/src/index.ts', [
    (1173, '调用方给了就用给的'),
    (1174, '直接采用'),
    (1177, '没给就取最后一条事件的序号'),
    (1200, '返回这个切点，种子按它来切'),
  ], gap='越界、序号对不上等校验', mark=(1177,)),
  C('③ 种子 = 前缀 + 继承标记 + 补齐收尾', SESSRC + '/fork.ts', [
    (21, '造种子的唯一入口'),
    (22, '复制前缀：切点及之前的事件，一条不改'),
    (23, '再压一条标记进去'),
    (24, '标记名叫「继承到此」，序号接在后面'),
    (27, '内容写明：这些是继承来的'),
    (29, '最后接上「这轮没关完」的补齐事件'),
  ], mark=(22, 29), path=SESSRC + '/fork.ts'),
  C('④ 切在一轮末尾就不用补齐', SESSRC + '/repair.ts', [
    (53, '扫一遍前缀，看有没有没关的轮次'),
    (54, '记录当前开着的轮次'),
    (57, '从头扫事件'),
    (60, '看到轮次开始就记下'),
    (64, '看到轮次结束就清空'),
    (65, '步骤也一起清空'),
  ], mark=(64,), path=SESSRC + '/repair.ts'),
  C('⑤ 孩子是「造」出来的，不是恢复出来的', 'packages/core/session/src/index.ts', [
    (366, 'create：新会话走这里'),
    (373, 'mode 是 snapshot：借来的种子要多拷一次、整体冻结'),
    (417, '构造时把种子交给检查器'),
    (418, '检查信封、连续序号、视图转移'),
    (419, '新事件从种子末尾开始写'),
  ], mark=(373,)),
  C('⑥ 每条事件都是冻结的', 'packages/core/session/src/index.ts', [
    (289, '造一条新事件'),
    (291, '序号 = 数组长度，整条深冻，谁都不能改'),
  ], mark=(291,)),
  C('⑦ 所以不能直接复制父的收尾事件', 'packages/core/session/src/surface.ts', [
    (525, '序号必须等于期望值'),
    (526, '不连续直接报错'),
    (528, '再看这条带的是哪种视图动作'),
  ], mark=(526,)),
  C('⑧ 种子逐条验收后才进孩子的 log', 'C:/Users/11048/AppData/Local/Temp/fk2/deepseek-ai-dsh-session-0.3.0-rc.1/src/validation.ts', [
    (399, '种子检查入口：一条条过，不是整份接过来'),
    (404, '按序号逐条走'),
    (405, '每条都验一遍格式与序号'),
    (406, 'snapshot 模式再深冻一次，然后 push 进新数组'),
    (514, '构造会话时就是在这里接住种子'),
    (518, '顺带核对「继承到第几条」的切点'),
  ], mark=(405, 406), gap='校验细节与切点一致性检查', path='C:/Users/11048/AppData/Local/Temp/fk2/deepseek-ai-dsh-session-0.3.0-rc.1/src/validation.ts'),
  C('⑨ 补齐事件由闭幕扫描器产出', 'C:/Users/11048/AppData/Local/Temp/fk2/deepseek-ai-dsh-session-0.3.0-rc.1/src/repair.ts', [
    (209, '入口：给一段盘上读回来的日志补收尾'),
    (210, '按 interrupted 这个原因去算缺哪些事件'),
    (83, '日志本来是闭合的，就一条都不补'),
    (89, '新事件序号接在最后一条真实事件之后'),
    (90, '时间也沿用最后一条，不编造未来时间'),
    (93, '还开着 step，就先补 step/end'),
    (94, '补的那条仍然带原来的 turn / step 号'),
    (96, '最后补 turn/end，原因写明是中断'),
    (97, '补齐的事件整份交回去'),
  ], mark=(209, 94, 96), gap='扫描过程中的状态机', path='C:/Users/11048/AppData/Local/Temp/fk2/deepseek-ai-dsh-session-0.3.0-rc.1/src/repair.ts'),
 ], [
  ('① 入口：切点由调用方给', '② 不给切点，就取父的最后一条', '先解析切点，才知道复制多长'),
  ('② 不给切点，就取父的最后一条', '③ 种子 = 前缀 + 继承标记 + 补齐收尾', '切点定下来才造种子'),
  ('③ 种子 = 前缀 + 继承标记 + 补齐收尾', '④ 切在一轮末尾就不用补齐', '种子的最后一段交给扫描器决定'),
  ('④ 切在一轮末尾就不用补齐', '⑤ 孩子是「造」出来的，不是恢复出来的', '种子齐了，才交给新会话'),
  ('⑤ 孩子是「造」出来的，不是恢复出来的', '⑥ 每条事件都是冻结的', '构造时逐条冻结，父子互不污染'),
  ('⑥ 每条事件都是冻结的', '⑦ 所以不能直接复制父的收尾事件', '序号连续是硬约束'),
  ('⑦ 所以不能直接复制父的收尾事件', '⑧ 种子逐条验收后才进孩子的 log', '正因为有硬约束，种子要逐条验过'),
  ('⑧ 种子逐条验收后才进孩子的 log', '⑨ 补齐事件由闭幕扫描器产出', '恢复路径上同样要补收尾事件'),
 ]),

 S('g37', 'subagent：同进程再开一个完整 Agent，有配额、有边界、会回话', [
  C('① 深度默认 1：孩子不能再往下派', SA, [
    (265, '算出孩子的深度 = 父 + 1'),
    (268, '超过上限直接抛错'),
    (1611, '真正接入一个孩子时，就按这个上限算'),
  ], mark=(268,), path=SA),
  C('② 默认最多 8 个，满了直接拒绝', SA, [
    (1167, '名额满了立刻抛错，不会排队等'),
    (3320, 'maxDepth 默认 1'),
    (3321, 'maxActiveSubagents 默认 8'),
  ], mark=(1167,), path=SA),
  C('③ 模型默认跟父一样', SA, [
    (279, '先把父的创建期选项摊开'),
    (282, '再盖上父此刻正在用的模型与提供方'),
    (328, '工具组合来自 Agent Preset，不是随手传参'),
    (333, '工作目录、父会话、来源、深度一起写进孩子档案'),
  ], gap='注释与中间变量', mark=(282,), path=SA),
  C('④ 沙箱继承一份快照，审批固定关掉', SA, [
    (391, '把父当前的权限状态拍下来'),
    (395, '当前是哪一档预设'),
    (397, '只有全放开档才原样继承'),
    (398, '沙箱覆盖值也要抄过去'),
    (399, '审批一律固定为 never：孩子不能弹窗问人'),
  ], mark=(399,), path=SA),
  C('⑤ 孩子知道自己是孩子', SA, [
    (342, '一段专门的说明文字，写进运行环境上下文'),
    (371, '作为一条上下文段交给系统提示词'),
  ], mark=(342,), path=SA),
  C('⑥ 结束时只把结论送回父', SA, [
    (2472, '结算：找到父，把结果交出去'),
    (2476, '先找到直接父 Agent'),
    (2478, '把结论、收尾句、结构化结果拼成一条消息'),
    (2483, '父闲着就排队，忙着就插话；父拿不到孩子全文'),
  ], mark=(2483,), path=SA),
   C('⑦ 委派入口：留名字、算深度、抓策略', SA, [
    (1595, '先查父到根的整条链'),
    (1596, '名字在任何 await 之前先占住'),
    (1611, '按父的深度算孩子的，再卡上限'),
    (1612, '把父的选项解析成孩子的选项'),
    (1619, '抓一份父当前的权限覆盖'),
    (1637, '真正把孩子装出来'),
    (1660, '把任务包成一条发给孩子的消息'),
  ], mark=(1596, 1637), gap='重名、重复 id 与取消检查', path=SA),
  C('⑧ 孩子起来时，日志里固定写几条', SA, [
    (2205, '要不要继承父的上下文，取决于 provider'),
    (2206, '继承的话，切点退到最近一个 turn/end'),
    (2213, '孩子的描述先记一条'),
    (2214, '模型选择再记一条'),
    (2215, '父的权限覆盖整份抄进孩子日志'),
    (2218, '工作目录当场设好'),
  ], mark=(2206, 2215), gap='结构化输出与恢复分支', path=SA),
 ], [
  ('① 深度默认 1：孩子不能再往下派', '② 默认最多 8 个，满了直接拒绝', '先过深度，再抢名额'),
  ('② 默认最多 8 个，满了直接拒绝', '③ 模型默认跟父一样', '名额到手才准备孩子配置'),
  ('③ 模型默认跟父一样', '④ 沙箱继承一份快照，审批固定关掉', '配置备好后抓权限快照'),
  ('④ 沙箱继承一份快照，审批固定关掉', '⑤ 孩子知道自己是孩子', '固定边界写进孩子的提示词'),
  ('⑤ 孩子知道自己是孩子', '⑥ 结束时只把结论送回父', '跑完按这条边界决定怎么回话'),
  ('⑥ 结束时只把结论送回父', '⑦ 委派入口：留名字、算深度、抓策略', '回到委派那一刻：这些边界在这里定下来'),
  ('⑦ 委派入口：留名字、算深度、抓策略', '⑧ 孩子起来时，日志里固定写几条', '装出来之后，把定好的东西写进孩子日志'),
 ]),

 S('g38', '日志：先记进内存，再从同一份内存折给模型，写盘在旁边', [
  C('① 记一条：三个动作，没有磁盘 I/O', 'packages/core/session/src/index.ts', [
    (564, '先把入参深拷一份：之后改原对象不影响日志'),
    (567, '序号 = 数组长度，造出一条冻结事件'),
    (568, '提交：这一步才真的写进内存数组'),
  ], mark=(568,)),
  C('② 新事件长什么样', 'packages/core/session/src/index.ts', [
    (289, '从快照造一条事件'),
    (291, '类型、序号、时间、内容，整条 deepFreeze'),
  ], mark=(291,)),
  C('③ 提交之后才广播', 'packages/core/session/src/index.ts', [
    (671, '提交 = 写数组 + 通知订阅者'),
    (679, '先把要通知的人收好'),
    (680, '整个提交里唯一的一次写：push'),
    (683, '提交之后才广播；订阅者挂了不影响这次记入'),
  ], mark=(680, 683)),
  C('④ 消息先记进日志，再发请求', 'packages/core/agent-loop/src/agent.ts', [
    (448, '环境消息先追加，才进得了历史'),
    (452, '普通用户消息也一样先追加'),
    (460, '记完才去拼请求'),
  ], mark=(460,)),
  C('⑤ 请求里的消息从同一个数组折出来', 'packages/core/agent-loop/src/agent.ts', [
    (709, '折消息：读的是内存 log，不是磁盘文件'),
    (715, '折好的数组冻结'),
    (716, '装进请求信封'),
    (717, '系统提示词与工具清单也在里面'),
    (718, '消息放进来'),
    (719, '工具历史单独带'),
  ], mark=(709,)),
  C('⑥ 崩了以后：读盘、补闭幕、再交给会话', 'packages/core/agent-loop/src/index.ts', [
    (808, '读出盘上还完整的那部分'),
    (810, '这就是已保存的前缀'),
    (811, '算出还缺哪些收尾事件'),
    (812, '补齐的事件也写回文件'),
    (813, '把「前缀 + 补齐」交给会话准备器'),
    (814, '种子就是这两段拼起来'),
  ], mark=(811, 814)),
  C('⑦ 恢复时事件原样填回，不做格式转换', 'packages/core/session/src/index.ts', [
    (930, '恢复走 fromRestore，不是普通创建'),
    (931, '会话 id'),
    (932, '种子：从盘上读回来的事件'),
    (936, '沿用已有的视图插件'),
    (938, '登记好，返回这个会话'),
  ], mark=(930,)),
   C('⑧ deriveMessages()：按视图节点从 log 折', 'packages/core/session/src/index.ts', [
    (778, '投影入口：每次请求现折一份'),
    (780, '拿当前视图认了哪些节点'),
    (782, '视图换版就清空缓存，重新折'),
    (787, '只折新增的那几个节点'),
    (791, '按序号直接读 this.log 里那一条'),
    (795, '折出消息才收进来'),
    (798, '返回一份新数组，外部改不到日志'),
  ], mark=(787, 791), gap='代际与缓存注释'),
  C('⑨ 一条事件折成什么消息', 'packages/core/session/src/surface.ts', [
    (120, '单条事件的投影规则'),
    (124, '插件改过的消息优先用改过的'),
    (129, '按事件类型分情况'),
    (132, '用户消息：直接就是要发的那条'),
    (140, '系统 / developer / 助手消息归一类'),
    (144, '工具结果单独一类'),
    (150, '其余全折成 null：边界、尝试、调用记录都不给模型'),
  ], mark=(129, 150), gap='空内容分支'),
 ], [
  ('① 记一条：三个动作，没有磁盘 I/O', '② 新事件长什么样', '先深拷，再造事件'),
  ('② 新事件长什么样', '③ 提交之后才广播', '造好的事件交给提交'),
  ('③ 提交之后才广播', '④ 消息先记进日志，再发请求', '广播给订阅者去写盘，主流程继续'),
  ('④ 消息先记进日志，再发请求', '⑤ 请求里的消息从同一个数组折出来', '记完才去拼请求'),
  ('⑤ 请求里的消息从同一个数组折出来', '⑥ 崩了以后：读盘、补闭幕、再交给会话', '运行中只有内存一个读源；盘只在恢复时读'),
  ('⑥ 崩了以后：读盘、补闭幕、再交给会话', '⑦ 恢复时事件原样填回，不做格式转换', '种子交给恢复路径'),
  ('⑦ 恢复时事件原样填回，不做格式转换', '⑧ deriveMessages()：按视图节点从 log 折', '回到正常路径：投影读的就是这份 log'),
  ('⑧ deriveMessages()：按视图节点从 log 折', '⑨ 一条事件折成什么消息', '每个节点按事件类型决定给不给模型'),
 ]),
]

# ── SVG 渲染 ────────────────────────────────────────────────────────────────
def esc(s):
    return html.escape(s, quote=False).replace('"', '&quot;')


def colorize(line):
    """VS Code Dark+：普通标识符不染色，函数黄、类型青、字符串橙、关键字蓝、数字浅绿、注释绿。"""
    cut, i, n = None, 0, len(line)
    while i < n - 1:
        if line[i] in "'\"`":
            q = line[i]; i += 1
            while i < n and line[i] != q:
                i += 2 if line[i] == '\\' else 1
            i += 1
            continue
        if line[i:i+2] == '//':
            cut = i
            break
        i += 1
    code, comment = (line[:cut], line[cut:]) if cut is not None else (line, '')
    toks = re.compile(r"('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`[^`]*`|\b\d+(?:\.\d+)?\b|[A-Za-z_$][\w$]*)")
    out, idx = [], 0
    for m in toks.finditer(code):
        if m.start() > idx: out.append(esc(code[idx:m.start()]))
        t = m.group(0)
        if t[0] in "'\"`": out.append('<tspan fill="#ce9178">%s</tspan>' % esc(t))
        elif t[0].isdigit(): out.append('<tspan fill="#b5cea8">%s</tspan>' % esc(t))
        elif t in KW: out.append('<tspan fill="#569cd6">%s</tspan>' % esc(t))
        elif re.match(r'^[A-Za-z_$][\w$]*$', t):
            after = code[m.end():m.end()+1]
            if after == '(': out.append('<tspan fill="#dcdcaa">%s</tspan>' % esc(t))
            elif t[:1].isupper(): out.append('<tspan fill="#4ec9b0">%s</tspan>' % esc(t))
            else: out.append(esc(t))
        else: out.append(esc(t))
        idx = m.end()
    if idx < len(code): out.append(esc(code[idx:]))
    if comment: out.append('<tspan fill="#6a9955">%s</tspan>' % esc(comment))
    return ''.join(out)


def card_lines(c):
    raw = c['path'] or c['file']
    full = raw if os.path.isabs(raw) else REPO + '/' + raw
    all_lines = open(full, encoding='utf-8').read().split('\n')
    out, prev = [], None
    for n, note in c['rows']:
        if prev is not None and n - prev > 1:
            out.append((None, '⋮ 省略 %d 行 · %s' % (n - prev - 1, c['gap']), 'gap'))
        src = all_lines[n - 1] if n - 1 < len(all_lines) else ''
        src = src.replace('\t', '  ').rstrip()
        # 缩进不能靠行首空格：SVG <text> 会吞掉前导空白。
        # 注释和代码都改用 x 偏移，并把缩进级数一起带进渲染。
        indent = len(src) - len(src.lstrip(' '))
        out.append((None, '// ' + note, 'note', indent))
        out.append((n, src.lstrip(' '), 'code', n in c['mark'], indent))
        prev = n
    return out


CARD_W, LINE_H, FS = 700, 17, 11.4
PAD_X, PAD_Y, TITLE_H = 14, 12, 32
COLS, GAP_X, GAP_Y = 3, 96, 150
MAX_CODE, MAX_NOTE = 92, 100


def render(sheet):
    cards = []
    for i, c in enumerate(sheet['cards']):
        lines = card_lines(c)
        h = TITLE_H + PAD_Y * 2 + len(lines) * LINE_H
        rows = [n for n, _ in c['rows']]
        disp = os.path.basename(c['file'])
        if c['path'] and os.path.isabs(c['path']):
            disp = os.path.basename(os.path.dirname(c['path'])) + '/' + disp
        cards.append(dict(id='c%d' % i, title=c['title'], file=c['file'], disp=disp,
                          start=min(rows), end=max(rows), lines=lines, h=h))
    nrows = (len(cards) + COLS - 1) // COLS
    row_h = []
    for r in range(nrows):
        row_h.append(max(c['h'] for c in cards[r*COLS:(r+1)*COLS]) + GAP_Y)
    pos = {}
    for i, c in enumerate(cards):
        r, k = divmod(i, COLS)
        col = k if r % 2 == 0 else COLS - 1 - k
        pos[c['id']] = (col * (CARD_W + GAP_X), sum(row_h[:r]))
    W = COLS * CARD_W + (COLS - 1) * GAP_X + 80
    H = sum(row_h) + 60
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         '<defs><marker id="ar" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#e03131"/></marker></defs>']
    # 红箭头（在卡片下方）
    bytitle = {c['title']: c for c in cards}
    for a, b, label in sheet['edges']:
        if a not in bytitle or b not in bytitle: continue
        ca, cb = bytitle[a], bytitle[b]
        ia, ib = cards.index(ca), cards.index(cb)
        xa, ya = pos[ca['id']]; xb, yb = pos[cb['id']]
        if ia // COLS == ib // COLS:
            x1, y1 = xa + CARD_W, ya + TITLE_H + 24
            x2, y2 = xb, yb + TITLE_H + 24
            if x2 < x1: x1, x2 = xa, xb + CARD_W
            path = f'M{x1} {y1} L{x2} {y2}'
            lx, ly = (x1+x2)//2, min(y1,y2) - 12
        else:
            x1, y1 = xa + CARD_W//2, ya + ca['h']
            x2, y2 = xb + CARD_W//2, yb
            path = f'M{x1} {y1} C{x1} {y1+GAP_Y//2} {x2} {y2-GAP_Y//2} {x2} {y2}'
            lx, ly = (x1+x2)//2, (y1+y2)//2
        o.append(f'<path d="{path}" stroke="#e03131" stroke-width="1.8" fill="none" marker-end="url(#ar)"/>')
        o.append(f'<text x="{lx}" y="{ly}" font-family={FONT!r} font-size="11.5" fill="#e03131" text-anchor="middle" stroke="#ffffff" stroke-width="4" paint-order="stroke" stroke-linejoin="round">{esc(label)}</text>')
    # 代码卡
    for c in cards:
        x, y = pos[c['id']]
        o.append(f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{c["h"]}" rx="9" fill="#282c34" stroke="#1f2329"/>')
        o.append(f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{TITLE_H}" rx="9" fill="#333944"/>')
        o.append(f'<text x="{x+PAD_X}" y="{y+21}" font-family={FONT!r} font-size="12.6" font-weight="700" fill="#ff8787">{esc(c["title"])}</text>')
        o.append(f'<text x="{x+CARD_W-PAD_X}" y="{y+21}" font-family={FONT!r} font-size="10" fill="#8c949f" text-anchor="end">{esc(c["disp"])}:{c["start"]}–{c["end"]}</text>')
        o.append(f'<path d="M{x+PAD_X+38} {y+TITLE_H} V{y+c["h"]-6}" stroke="#3b414b" stroke-width="1"/>')
        yy = y + TITLE_H + PAD_Y
        for item in c['lines']:
            n, line, kind = item[0], item[1], item[2]
            mark = item[3] if len(item) > 3 else False
            if kind == 'gap':
                t = line if len(line) <= MAX_NOTE else line[:MAX_NOTE-1] + '…'
                o.append(f'<text x="{x+PAD_X+46}" y="{yy+12}" font-family={FONT!r} font-size="10" fill="#6f7885">{esc(t)}</text>')
            elif kind == 'note':
                off = (item[3] if len(item) > 3 else 0) * FS * 0.6
                lim = MAX_NOTE - (item[3] if len(item) > 3 else 0)
                t = line if len(line) <= lim else line[:lim-1] + '…'
                o.append(f'<text x="{x+PAD_X+46+off:.1f}" y="{yy+12}" font-family={FONT!r} font-size="10.9" fill="#7ec699">{esc(t)}</text>')
            else:
                ind = item[4] if len(item) > 4 else 0
                off = ind * FS * 0.6
                lim = MAX_CODE - ind
                t = line if len(line) <= lim else line[:lim-1] + '…'
                if mark:
                    o.append(f'<rect x="{x+PAD_X+40+off:.1f}" y="{yy+1}" width="{CARD_W-PAD_X*2-40-off:.1f}" height="{LINE_H-1}" rx="3" fill="none" stroke="#e03131" stroke-width="1.2"/>')
                o.append(f'<text x="{x+PAD_X+26}" y="{yy+12}" font-family={FONT!r} font-size="10.6" fill="#5c6370" text-anchor="end">{n}</text>')
                o.append(f'<text x="{x+PAD_X+46+off:.1f}" y="{yy+12}" font-family={FONT!r} font-size="{FS}" fill="#d4d4d4">{colorize(t)}</text>')
            yy += LINE_H
    o.append('</svg>')
    fn = OUT + '/' + sheet['id'] + '.svg'
    open(fn, 'w', encoding='utf-8').write('\n'.join(o))
    print(sheet['id'], W, 'x', H, len(cards), 'cards', len(sheet['edges']), 'arrows')
    return dict(id=sheet['id'], title=sheet['title'], w=W, h=H,
                blocks=len(cards), edges=len(sheet['edges']))


if __name__ == '__main__':
    meta = [render(s) for s in SHEETS]
    open(OUT + '/aspect-graphs.json', 'w', encoding='utf-8').write(json.dumps(meta, ensure_ascii=False, indent=2))
