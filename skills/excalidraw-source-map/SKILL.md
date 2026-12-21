---
name: excalidraw-source-map
description: '把源码讲成一份能顺着读下去的图集：分析 agent harness / agent 框架时按固定的十一维（执行链路、数据结构、插件、工具和权限、沙箱、提示词、压缩、fork、subagent、日志、并发锁、回退、事件时机）逐维取证，再用带真实行号的源码卡、嵌套结构树、表层流程条、时序图和可缩放全屏的查看器组织成一页 HTML。适用于 harness/框架源码梳理、调用链、插件系统、fork/subagent、日志与并发等「逐段看代码 + 看关系 + 要能回查行号」的讲解。'
version: 3.18.9
---

# 源码图集

把**真实代码**当证据，把**一句话断言**当讲解，把**图**当结构。三者各占一层，读者可以停在任意一层。

目标不是好看，是**让读者从导语读到某一行代码，并且能回到原文**。

> **质量 90% 由分析决定，不是由排版决定。**
> 漏了一个分支，做得再精细也只是把错误摆得更好看。
> 动笔前必须先读 `references/analysis-playbook.md`；分析的是 harness 时，先读 `references/harness-lenses.md`。

---

## 两条入口，三种交付

| 入口 / 路线 | 产物 | 什么时候用 |
|---|---|---|
| **A · harness 十一维页（默认）** | 一个 HTML：0 总览 + 十一维正文，含源码卡、嵌套树、流程条、时序图 | 被分析的是 agent harness / agent 框架 |
| **A′ · 通用图集页** | 同上，但按「链路清单」组织，不套十一维 | 渲染引擎、编译器、网络库等非 harness 项目 |
| **B · Excalidraw 画布** | `.excalidraw` + PNG/SVG | 明确要求白板/手绘风，或只想要一张全景图 |

A 的规范：`references/harness-lenses.md`（十一维）+ `references/visual-system.md`（技术栈与组件）+
`atlas.md`（页面）· `source-shots.md`（源码卡）· `structure-views.md`（嵌套结构）· `diagrams.md`（SVG）·
`log-chapter.md`（**10 日志整章总编排：固定六段顺序、分析链路、五个 UI 组件与全部脚本**）·
`log-timeline.md`（日志竖向时序图）· `log-catalog.md`（日志类型目录与注释规则）·
`conversion-sandbox.md`（日志→模型消息转换沙盒）· `event-catalog.md`（13 事件名录表固定 3 列与触发时机人话规则）·
`plugin-chapter.md`（**3 插件章固定编排：能力表、真实接口结构块、分组联动示例与三个生成脚本**）·
`sandbox.md`（可跑示例）· `scene-walkthrough.md`（场景推演）· `sx-chain.md`（源码链）·
`trace-spine.md`（**第 1 维 1.2 整体链路：简化版主线 + 支线页签 `.spine`**）·
`explorer.md`（**左选右看查看器 `.explorer`：分组线索 + 提示词块槽位标注**）。
B 的规范：`references/design-tokens.md` · `layout-patterns.md` · `scene-format.md` · `variants.md`，校验用 `scripts/verify_excalidraw.py`。

三条路线共用同一套分析流程和你下面这些红线。**先分析，再选形态。**

---

## 十一维：harness 的固定分析角度

分析 harness 时，这十一维就是页面骨架。**缺一维视为未完成**；每一维都要有「一句话结论 + 一张图 + 一块源码 + 源码入口」；**7 压缩例外：只用一张 8 判断点表格写表层现象，不画图、不做可视化、不堆内部 API，提示词中文译文常驻表后**；**9 subagent 例外：不发源码卡 / 代码片段，保留一句话结论 + 时序图 + 源码入口 + 大白话表层控制表（依据列全部用 `a.srclink` 源码链接）**；**12 回退例外：不展示源码卡、源码入口，也不画任何图（流程条 / 时序图 / SVG 都不要），必须先用大白话交代回退策略与快照存储方式，再用列表回答各边界情况（回到哪个快照版本 / 用户改过 / 用户删过 / 新增文件）**。

| # | 维度 | 必答的核心问题 |
|---|---|---|
| 1 | 整体执行链路 | 几层循环？**每一环对应哪个函数**？**一轮的终止条件有哪些**、各对应哪个 reason？走一遍时数据结构怎么变？ |
| 2 | 数据结构 | 有哪几个核心结构、各活多久、谁持有谁、谁是真相谁是投影 |
| 3 | 插件 | 插件代码长什么样（默认导出什么、参数是谁）、能往宿主里加什么、插件和宿主靠什么接口联动（**真实接口结构块 + 分组最短示例，不写假 `ctx`**）、怎么注册、在 loop 哪几个点生效（**每个点对应 loop 源码行 + 此阶段能改什么**）、怎么卸载；**固定编排、模板与脚本见 `references/plugin-chapter.md`** |
| 4 | 工具和权限 | **固定按五块写、顺序不变**：① 一次工具调用经过哪些关卡——**默认真正把关的层**与**插件扩展点（默认没有）**分开，不混成 N 步或「N 关一审批」，含拒绝分支 ② 权限怎么定——默认生效的层按顺序、三旋钮对比表、走一遍例子（含拒绝 / 取消 / 无人应答）、规则还是模型审批 ③ 内置工具分几类、共几个、默认开哪几个、各模式入口数（条件工具和默认关的不混入） ④ **工具说明与参数 schema 走请求 `tools` 字段还是进系统提示词正文**——单列小节 + 高亮框 + 标准 / PTC 两行对比表，不能藏 ⑤ 若有 PTC / code mode 单列一节：模型看到什么（SDK 在系统提示词、中途开启是追加还是重写）、可见工具、嵌套调用各自过审、并发 / 额度、结果回传、日志、限制 |
| 5 | 沙箱 | 管哪些工具和操作、越权后果、平台差异 |
| 6 | 提示词 | 缓存策略、system 怎么拼、**工具说明与参数 schema 走请求 `tools` 字段还是进提示词正文（或两处都有）：标准模式、代码模式（PTC）分别写清，提示词里出现的是完整 schema、SDK 还是工具自带的短提示**、AGENTS.md 与个性化怎么注入、有哪些消息类型、拼出来一次长什么样、**插件能控制哪些 section（字段 → 哪段 → 示例代码）** |
| 7 | 上下文压缩 | **只用一张 8 判断点表**（触发 / 切分 / 已有摘要 / 执行 / 模型 / 提示词 / 产物 / 消费）：每点只写表层现象 + 关键数值，不画图、不做可视化、不堆内部 API；**表后必须有「三个追问」三问三答**：① 再次压缩时旧摘要怎么处理（普通消息一起重放还是专门标签 / 提示词交代、是否替换旧摘要）② 压缩出来的摘要长什么样（固定前缀 / 标签 / 角色 / 纯文本，**必须给一个完整检查点例子**：真实快照优先，否则标明示意）③ 压缩后下一轮 `messages[0]` 是不是摘要（先核对系统提示词走顶层 `system` 字段还是 `messages[0]`、增量 system 追加在哪，再分清第一条消息与第一条 user 消息）；提示词中文译文常驻表后，运行时拼接处用黄色槽位 + 编号说明 |
| 8 | fork | 实现原理、切点、日志继承与补收尾 |
| 9 | subagent | **默认跑在主进程内还是新开子进程**（默认值 + 另一种怎么触发 + 源码判据）、能派哪些代理、并发上限、模型/工具/沙箱继承、最大深度、消息回传、权限、续聊、取消、自我认知；**不贴源码卡/代码片段**，用 12 行「维度 / 子代理怎么来 / 依据」大白话表解释表层控制策略，依据列全部源码链接 |
| 10 | 日志 | **整章必须按 `references/log-chapter.md` 的固定顺序与五个组件生成**：一、日志组成部分（SQLite + JSONL 各是什么、没有哪层明确说没有）→ 二、同步还是异步写日志（开头交代混合 + 两类时机竖排列表）→ 竖向时序图 `.logtl` → 全部落盘类型目录 `.logcat`（逐类型通俗说明 + 变种 Tab + 竖排有序列表）→ 写入时机源码卡 → 重启恢复：选区窗口 `.lgw` → 转换总览 `.lmap` → 转换沙盒 `.csb`；先入库还是先投影、崩溃怎么恢复 |
| 11 | 并发资源锁 | **整节必须说人话、只讲策略**（读者是学策略的，不是写代码的）：多 agent 抢同一资源的手段、粒度、输了会怎样、跨进程怎么兜底。不写平台差异（POSIX / Windows / flock / 信号量）、内部变量 / 函数名、错误码等无关紧要的细节，非必要 API 一律不展示；固定 4 列表「资源 / 手段 / 粒度 / 抢不到时」且数据行不超过 7 行；源码卡至多 1 张；**必须点名列出受约束的操作 / 工具**（写、改、删、移等；只读工具、shell 直接写文件、远程后端不算），只说真正走这条路的；写法细见 `references/harness-lenses.md` 第 11 节 |
| 12 | 回退 | **先说回退策略与快照存储方式**（隐藏 Git 仓库还是文件副本、存在哪、何时拍、拍什么）；再用列表回答：回到哪个快照版本、用户改过、用户删过、新增文件各怎么处理。**不给源码卡、源码入口，也不画任何图（只要策略说明 + 情况列表）**；写法按全局规则：说人话、信息密度高，不堆 API 名称、错误码、平台差异和无关的括号注释；**本体没有回退能力时，必须去查最热的社区回退插件，写清它怎么实现（标注社区插件、非官方），不能只写「没有」** |
| 13 | 事件时机 | **事件 / 钩子名录：固定 3 列——事件名（源码链接放名称下面）— 什么时候触发（大白话，如请求大模型前 / 工具执行前 / 工具执行后 / 一轮对话开始时 / 结束时）— 作用（能不能改 / 拦 / 只通知）**；按「能改能拦」和「只读通知」分组，不展示核心代码、不单独设依据列；**用 `scripts/render_events.py` 从 JSON 生成，规范见 `references/event-catalog.md`** |

每一维的取证清单、产物要求和常见坑，在 `references/harness-lenses.md`。**不要凭记忆填表**：
写「没有这个能力」也要给出「查了哪里、为什么判断没有」。

**本体不支持时，去查最热的社区实现**：如果 harness 本体（含官方随附插件）确实没有某项能力——比如回退、快照、撤销——不要只写一句「没有」就结束。去插件市场 / npm 找这类插件里最热的一个（按近 30 天下载量最高、近期仍在更新、适配当前版本挑选），用大白话写清它怎么实现这项能力：核心做法、数据存在哪、保留多少、跟踪不到哪些情况，并标注「第三方社区插件、非官方」，附上查询日期与热度依据；有余力再列一两个次热门插件的做法差异。确实查不到社区实现，才写「没有」并说明查过哪里。各维通用，回退（第 12 维）尤其必须这么做。

---

## 视觉系统：组件清单，一套交互

| 要表达 | 组件 | 生成方式 |
|---|---|---|
| 表层流程：这一步做什么、下一跳是谁 | `.flw` 流程条 | `scripts/render_flow.py` |
| 包含关系：谁装在谁里面 | `.ns` 嵌套树 | `scripts/render_tree.py` |
| 跨角色顺序：谁先调谁 | `.seq` 时序图 | `scripts/render_sequence.py` |
| **日志写入时机：同步 / 异步 / 混合各在何时** | `.dia.logtl` 竖向日志时序图 | `scripts/render_log_timeline.py` |
| **日志类型目录：全部落盘日志的字段结构** | `div.logcat` 交互区 | `scripts/render_log_catalog.py` |
| **日志选区窗口：按压缩边界截取哪些日志** | `div.lgw` 场景切换 + 分段条 + 规则卡 | `scripts/render_log_window.py` |
| **日志转换总览：每种日志落在哪类模型消息** | `div.lmap` 2×2 卡片 + 竖排有序清单 | `scripts/render_log_conversion_map.py` |
| **日志→模型消息转换：逐条看日志、处理策略与最新结构** | `div.csb` 三栏转换沙盒 | `scripts/render_conversion_sandbox.py` |
| 真实代码：哪一行生效 | `.shot` + `pre.sx` | `scripts/slice_source.py` |
| **执行链路：简化版主线，点开看支线** | `div.spine` 主线 + 支线页签 | `scripts/render_spine.py` |
| **按组线索 + 细节：左选右看，提示词块标出拼接值** | `div.explorer` 左目录 + 右详情 + 场景切换 | `scripts/render_explorer.py` |
| **字段级：这个字段谁写、谁读、什么时候清** | `.sxf` 字段注释卡 | `scripts/render_struct.py` |
| **工具面：给了模型哪些工具、各几个** | `.tinv` 工具清单卡 | `scripts/render_tools.py` |
| **事件时机：有哪些事件 / 钩子、什么时候触发、能改什么** | `table.evt-table` 3 列事件名录 | `scripts/render_events.py` |
| **同一份数据在 N 个时刻**（三个场景：消息 / 工具 / 压缩） | 场景推演页 | `scripts/build_scene.py` |

十二条硬约束：

1. **每个要点前面必须有一条 `.flw`**。读者先看现象，再看源码。
2. **一条 `.flw` 至少 3 个主框、至少一处分组或分叉，每行都要有旁注。** 只有「入口 → 出口」两格的流程条
   等于一行表格，读者读完不知道中间发生了什么。主干超过 6 环时用 `.flw-grp` 把循环框出来。
3. **数据结构必须有一棵 `.ns`，外加至少一张 `.sxf` 字段注释卡**，最多 3 层；字段表只能补充。
   树讲「谁装在谁里面」，表讲「可变不可变」，**字段卡讲「谁写、谁读、什么时候清」**——
   三样各答一问，缺了字段卡，读者还是得自己把源码读一遍才知道某个字段意味着什么。
   卡里切的是真源码（`render_struct.py` 按行号取行），注释是插进去的，每个字段两行。
   **注释一律中文，不夹带英文。** 源码是英文的，注释就是把它译过来：「只追加，不改不删」
   而不是「只 push」，「当前分支末端」而不是「leafId 是游标」。字段名不用抄，它就在注释下面。
   源码自带的英文注解由脚本折掉（`keep_doc: true` 才留），图注统一说明一句。
4. **凡两个以上角色 + 有先后**，用时序图；角色名写源码标识符，中文作用放下面小字。
5. **大图必须能放大、能拖动、能全屏、能退出全屏**（按钮 + Esc）。统一用 `.viewer[data-zoom]`，
   `scripts/build_page.py` 注入的 `atlas.js` 会自动补控件，**不要手写按钮**。默认按图宽高比贴满卡片
   完整显示；放大不封顶，拖动不设边界、不回弹。
6. **工具章（4）必须有一张 `.tinv` 工具清单卡**（默认折叠的两张卡：注册工具 + 模式），
   用 `scripts/render_tools.py` 生成：注册工具卡按分类、**每个工具一行并配一句中文说明**（`descs`，
   去掉单独的来源列，`from` 仍保留在 JSON 供复核）；模式卡写清「模型直接看到 / 怎么来的」，
   通俗直白，入口数固定时才加 `count` 列。个数与合计由脚本按工具名个数算出，不手写。
   **「一切即插件」的 harness 按官方默认装配逐行数**，默认关的行、按模式开的行放进 `modes`；
   内建工具集型的 harness 按源码常量或全部注册点数，默认集合与开关分开。规范见
   `references/tool-inventory.md`。
7. **10 日志的写入时机可视化必须用 `scripts/render_log_timeline.py` 生成 `figure.dia.logtl`**：
   中间一列动作框、向下箭头、箭头左侧引线标注同步写库（暖色）与异步广播（蓝字、不落库），
   不要右侧说明栏；不得用横版 `.seq`、`.flw` 或源码链路代替；节首先说明日志是同步、异步还是混合及各自时机。
   规范见 `references/log-timeline.md`。
8. **10 日志必须包含日志类型目录交互区 `div.logcat`**（由 `scripts/render_log_catalog.py` 生成）：
   左侧列出全部落盘日志类型（如 `session_message` 11 种 + `session_part` 3 种），右侧代码块展示 `type` 与 `data`
   字段结构，并在代码上方给一段大白话说明「这是什么、什么时候出现、转成什么」，多项场景用竖排有序列表；
   同一类型有字段变种时（如 compaction 3 状态、tool 4 状态）在右侧顶部用 Tab 切换；
   整体高度以右侧代码块为准、左侧类型列表独立滚动；不得用静态单块或一两个样例行代替。
   规范见 `references/log-catalog.md`。
9. **10 里讲「重启后日志怎么恢复、怎么转成模型消息」时，必须用 `scripts/render_conversion_sandbox.py` 的转换沙盒 `div.csb`**：
   顶部步骤条 + 三栏——左栏是当前日志流（进入后处理阶段自动切为已截取出的模型消息）、
   中栏是当前处理策略（竖排有序列表 + 类型标签）、右栏是当前最新处理后的数据结构；
   不得用静态大表格或长段文字替代。样式与编写规范见 `references/conversion-sandbox.md`。
10. **10 日志整章按 `references/log-chapter.md` 固定编排，五个专用 UI 必须由脚本生成**：
   `.logtl`（`render_log_timeline.py`）、`.logcat`（`render_log_catalog.py`）、
   `.lgw`（`render_log_window.py`）、`.lmap`（`render_log_conversion_map.py`）、
   `.csb`（`render_conversion_sandbox.py`）；禁止手写重复的 CSS/JS 拷贝，也禁止只写文字段落代替组件。
11. **第 1 维 1.2「整体链路」必须用 `scripts/render_spine.py` 生成 `div.spine`（简化版主线 + 支线页签）**：
   主线只留三段骨架（① 装配与启动 → ② 主循环 drain 八行 → ③ 退出结算），约 2 屏（≤ ~120 行）；
   `runStep` / `SessionStep.attempt` / `advanceToStep` / `promptPrepare` / `outcome` 这些大块**只写带下划线的名字**
   （`{{id}}` / `{{id|显示文字}}`），Ctrl + 点击或 Ctrl + 右键在顶部开页签看它的完整简化代码，支线里继续下钻。
   可以精简、删冗余边界条件，但**函数名 / 变量名 / 事件名 / hook 名逐字同源码**，整条链路与全部 hook（`★`）/
   事件（`◆`）不得少。禁止把大函数内联成长卷。样式与交互在 `assets/spine.css` / `assets/spine.js`（脚本内联），
   不要手写拷贝。规范、19 条支线参照清单与验收见 `references/trace-spine.md`。
12. **6 提示词的「类型 → 细分来源」与「逐节提示词」必须用 `scripts/render_explorer.py` 生成 `div.explorer`**：
   左栏 266px 按组列出条目（`intro` 总览可省），右栏只显示选中项：`k` 归属 → `h` 标题 → `sum` 一句话 →
   `warn` → `rows` 字段表 → `code` 结构代码块 → `ol` 竖排有序清单 → `blocks` 提示词块 → `src` 出处；
   上方场景按钮演示「发生什么 → 多出哪一条」。提示词块必须用 `tpl` + `slots` + `notes`：
   `[[n]]` 渲染成黄色槽位 + 上标编号，紧跟着同编号的说明列表，**槽位与说明一一对应**；
   面向中文读者时固定散文译成中文，XML 标签 / 变量名 / 函数名 / 工具签名保持原样并在上方标注「中文译文」。
   禁止上下堆叠卡片代替左选右看、禁止手抄 CSS / JS。样式与交互在 `assets/explorer.css` / `assets/explorer.js`（脚本内联），
   规范、两种固定用法、JSON 字段与验收见 `references/explorer.md`。

还有一条位置约束：**`<nav>` 必须是 `<body>` 的第一块，`<header>` 在它下面**。
顶栏 `position:sticky` 常驻，标题是正文的一部分——顺序写反，读者一往下读就没有章节入口了。

以及一条入口约束：**推演页的入口要在顶栏常驻一份**（`<a class="scene-jump">`，贴右）。
正文里的 `.scene-cta` 滚过去就没了，读者读到一半想「把这一节走一遍」，不该先翻回那一节。

另有一条贯穿全页的约束：**链路环号 = 源码卡 = 场景推演步号**。第 1 节写「④ 写回日志」，
源码卡就必须是那一步的函数，推演第 4 帧就必须是写完之后的样子。三处不同号，读者每次都要重找位置。

技术栈是**零第三方依赖**：纯 HTML/CSS/内联 SVG + 一段内联 JS，Python 标准库生成，单文件离线可开。
理由与反模式在 `references/visual-system.md`。

---


## 三层模型

| 层 | 载体 | 颜色语义 |
|---|---|---|
| **证据** | 深色源码截图（`#282c34`，真实行号） | 只有三色荧光：蓝=关键行、绿=新增、红=切点 |
| **讲解** | 正文里的一句话断言 + 截图内写在代码上方的注释（行尾只给变量标值） | 正文用 `#3b4048`，注释用绿 `#6a9955` |
| **关系** | 内联 SVG 箭头 / 结构视图的缩进线 | 红 `#e03131`（关键路径）、蓝 `#1971c2`（第二链路） |

三条硬规则：

1. **颜色不表示模块，只表示角色。**同一角色出现在哪都用同一色。
2. **代码块一律深色，正文一律浅色。**两者视觉上永不混用。
3. **强调色只有红和蓝。**全页彩色像素 ≤ 5%。

推论：**不要图例、不要色键、不要标题横幅、不要给卡片加彩色边框分类。**编号和位置就是导航。

### 代码块、字段注释与文字表达（全局规则）

适用于全页所有正文、结构代码块、JSON 示例、字段清单与交互目录：

1. **每个字段独占一行**，禁止把多个字段挤在同一行（如 `"id": ..., "session_id": ...` 必须拆行）。
2. **解释性注释一律写在代码上方**：单独一行、与被注释代码同缩进；做什么、为什么、触发哪个 hook（★）、发布什么事件（◆）、
   走向哪，全部写在上一行。每个字段上方必须有中文注释，解释字段含义 / 用途；手写的结构块（如字段清单
   `Plugin.Context { ... }`）同样逐字段上方写注释。**禁止把解释挂在代码行尾。**
3. **代码行右侧的 `//` 只留给「值展示」，且只允许出现在变量 / 赋值行上**：这一行必须是变量（或字段赋值），
   右侧只写它的值——枚举、取值范围、示例值（如 `const next = yield* advanceToStep()  // Ready / Complete / Moved / Reloaded`、
   `// running / exited / timeout / killed`、`// auto 自动（超窗口）/ manual 手动`）。
   语句（`if` / `for` / 调用 / `return` / `publish` 等）以及字段用途、行为、原因说明一律写到上一行，不得挂在右侧。
4. **所有代码块必须有语法高亮和正确缩进**：`<pre class="code">` 内的关键字、字符串、数字、注释、函数 / 方法名、
   属性名都要用对应的 span 上色（`.k` 关键字、`.s` 字符串、`.c` 注释、`.n` 数字、`.f` 函数 / 方法、`.p` 属性名 / 标点）；
   禁止纯文本无高亮的代码块；嵌套按 2 空格层级缩进，多行对象 / 回调按层级重排，长行拆行，不在右侧溢出。
5. **不打比方**：写实际数据结构名 / 表名（消息队列、`session_inbox` 表），不写「收件箱」「账本」这类比喻；
   也不用拟人或含糊指代代替机制说明（如「点名」「后台自动用」），直接写清对象、动作和条件。
6. **多个事项用竖排有序列表**：3 项及以上的并列内容（场景、步骤、原因、类型、条件）必须写成 `<ol>` / `<ul>`
   竖排列表，禁止用顿号 / 逗号塞进一句话（例如 synthetic 的场景不能写成「子代理完成、续写、重启、加载指令、插件通知」一行）。
7. **专业名词先解释再使用，或者不用**：术语、缩写、内部黑话（如「不可重放」「hosted」「providerExecuted」「flatMap」）
   首次出现前必须用大白话说明白，或直接改成通俗说法（如「原生压缩只在同一供应商、同一模型、同一账号下能用，
   换模型或账号就不能沿用」），禁止不解释直接抛词。
8. **写给学策略的人看：说人话、信息密度高**（全页所有章节通用，不只某一维）：正文用自然语言把机制和结论讲清楚，读者不写代码也能复述。
   - 只讲策略与结论：谁和谁撞、靠什么防、什么情况变成什么；不堆实现细节，不复述源码。
   - 非核心必要的 API、函数名、变量名、错误码、平台差异（POSIX / Windows / flock / 信号量）一律不展示；必须提到的名字，先用一句大白话说明它是什么。
   - 少用括号补注：无关紧要的（）说明、参数释义、内部标识符直接删掉，把要说的写进正文句子。
   - 每句话都要给读者新信息；写完通读一遍，能删的细节就删。

---

## 渐进式披露：一页三层

同一件事写三遍，粒度不同。读者先扫全貌，卡住了才往下钻。

| 层 | 写在哪 | 写什么 | 篇幅 |
|---|---|---|---|
| **L0 全貌** | 篇首导语 + 一张图 | 由几段组成、入口出口、一句话结论 | ≤ 5 行字 |
| **L1 机制** | 每节开头 + 一张源码截图 | 这一步做什么、条件、下一跳 | 2–4 句 + 8–20 行代码 |
| **L2 内部** | 该节后紧跟的结构视图 / 沙盒 | 字段长什么样、边界在哪、哪一行生效 | 一张结构图或一个可跑示例 |

三条约束：

- **导语里不讲机制。**讲了就是占 L1 的位置。
- **每节第一段必须是「这一步在干什么」**，不带代码、不堆术语。读者是在这里放弃的。
- **L2 只展开一个难点。**其余字段用一张表带过；全展开等于没重点。

层间用**同一个名字**衔接：L0 图里的「④ 写回日志」= 第 4 节标题 = 截图里 `append()` 那一行。名字变了读者就得重找位置。

---

## 工作流

分析在产出之前，图在正文之前，验收在交付之前。**不许跳步，也不许改完就停。**

1. **建十一维表** — 用 `references/harness-lenses.md` 的十项，每维先填：有/无、主文件、一句话结论。
   填不出的维度标 `?`，不许猜；猜出来的结论最后一定会被源码打脸。
2. **逐维取证** — 按每一维的「取证清单」找符号，记 `文件:行号`。四类切口：注册/装配点、公共 API、
   框架回调、状态变更。异步处标断点（`await` 前后是两段）。判断「没有这个能力」也要留下查过的位置。
3. **定图的形状** — 每维先想「读者要看的是流程、包含、还是顺序」：
   流程 → `.flw`；包含 → `.ns`；跨角色顺序 → `.seq`；真实代码 → `.shot`；
   **代码怎么串成链路 → 第 1 维 1.2 用 `.spine`（简化版主线 + 支线页签），其余章节用 `.sxchain`**
   （流程条一有环号，两者至少有一个，不是可选）。选错形状比写错字更伤。
4. **切片** — 用 `scripts/slice_source.py` 生成源码卡，不手拼；太长用 `scripts/trim_sx.py` 裁。
   留签名、分支条件、状态写入、调用下一跳；简单判断不贴代码，省略写 `.gap` 并说明省掉的是什么。
   **代码里的注释一律译成中文**：源码是英文的，读者是来读中文的，遇到 `// Outer loop: …`
   就得停下来翻译一次。先列清单再回填：
   ```bash
   python scripts/slice_source.py a.ts --start 186 --end 196 --list-comments   # 出待译 JSON
   python scripts/slice_source.py a.ts --start 186 --end 196 --zh zh.json --bar # 注释换中文
   ```
   `--zh` 只换 `//` 后面的散文，代码、缩进、行号一个不动，`文件:行` 照样能回查。
   标识符不必译（它就在代码里），但「outer loop」「follow-up messages」这种要译成
   「外层循环」「追问消息」——半句英文半句中文，读者还是得切一次语言。
5. **生成图** — 写 JSON，跑脚本，不手摆坐标：
   ```bash
   python scripts/render_flow.py     --in flow.json --out flow.html
   python scripts/render_tree.py     --in tree.json --out tree.html
   python scripts/render_sequence.py --in seq.json  --out seq.html
   python scripts/render_sxchain.py  --in chain.json --out chain.html   # 源码链
   python scripts/render_spine.py    --in spine.json --out spine.html   # 执行链路 1.2：简化版主线 + 支线页签
   python scripts/render_explorer.py --in explorer.json --out explorer.html # 左选右看查看器：分组线索 + 提示词槽位标注
   python scripts/render_struct.py   --in struct.json --out struct.html # 字段注释卡
   python scripts/render_tools.py    --in tools.json  --out tools.html  # 工具清单卡
   python scripts/render_events.py   --in events.json --out events.html # 13 事件名录表
   python scripts/render_plugin_caps.py --in plugin_caps.json --out plugin_caps.html # 3 插件能力表（固定 3 列）
   python scripts/render_fields_block.py --in fields.json --out fields.html         # 真实接口字段块（逐字段上方注释 + 高亮）
   python scripts/render_code_block.py --in code.json --out code.html               # 手写示例代码块（TS / JS / JSON 语法高亮）
   python scripts/render_log_timeline.py --in log_timeline.json --out log_timeline.html # 竖向日志时序图
   python scripts/render_log_catalog.py --in log_types.json --out log_types.html       # 日志类型目录
   python scripts/render_log_window.py --in log_window.json --out log_window.html      # 日志选区窗口
   python scripts/render_log_conversion_map.py --in log_conversion_map.json --out log_conversion_map.html # 转换总览
   python scripts/render_conversion_sandbox.py --in conversion_sandbox.json --out conversion_sandbox.html # 转换沙盒
   ```
   JSON 的字段说明在每个脚本的 docstring 里；改样式改 `assets/atlas.css`，不要改生成结果。
   源码链紧贴流程条放（中间不隔说明段），环号取同一条流程条的 `.flw-num`，
   代码从源文件切片、写真实 `start` 行号。规范见 `references/sx-chain.md`。
6. **组装页面** — 复制 `assets/harness-skeleton.html`，按十一维填内容；把第 5 步的片段贴到对应
   `<!-- @flow: … -->` 占位处。非 harness 项目用 `assets/atlas-skeleton.html`，按链路清单组织。
7. **做场景推演** — 第 1 维必须有，而且**至少三个场景**：
   `kind: "turn"`（一条消息走完循环）、`kind: "tool"`（一次工具调用）、`kind: "compact"`（一次上下文压缩）。
   只讲「一条消息」是走马观花——循环真正的分支在工具与压缩上，这两条不讲，
   读者遇到「为什么改完文件模型还记得」「为什么会话越跑越久」就答不上来。
   每个场景 8–14 步，每步只改一件字段。
   写 JSON（`references/scene-walkthrough.md` 有字段表），跑脚本生成独立页，从主页面链过去。
   **JSON 根上必须写 `back`**：`{"href": "index.html#trace", "label": "返回 xx 图集"}`。
   推演页是独立文件、同标签页打开，没有这个按钮读者就只剩浏览器后退一条路；
   `build_scene.py` 会把顶栏常驻的「← 返回」和末帧底栏的收尾口一起填上，href 打不开直接报错。
   页面固定三栏：**左 = 界面**（读者看到的气泡、工具卡、输入框，靠场景级 `ui.chat` + 步级 `ui.upTo` 渐进显隐）、
   **中 = 源码与阐述**（这一步真跑的 3–6 行 + 它为什么这么写，右上角写 `src: 文件:行区间`）、
   **右 = 数据结构**（同一棵树跨步只改字段）。每一步都要给 `src`，读者才回查得到原文。
   ```bash
   python scripts/build_scene.py --in scene.json --out sandbox.html --title "运行时沙盘"
   python scripts/build_scene.py --in scene.json --check
   ```
   贴着源码的步，`code` 字段用第 4 步切出来的同一段；推演和正文的数字必须对得上。
8. **注入资源** — 生成单文件页面（样式与交互内联，离线可开）：
   ```bash
   python scripts/build_page.py --in page.tpl.html --out page.html
   ```
   幂等：重复跑不会叠两份样式。场景推演页自带样式，不需要注入。
9. **验收** — 结构脚本 + 截图 + 复述测试（见下）。**图里的字必须能在 100% 下读清**；
   放大靠查看器，不靠把字号调到 20px。
10. **推送** — 改完 skill 立刻提交并推到 GitHub，不留未提交改动。`~/.workbuddy/skills/excalidraw-source-map`
    是指向 `RaccoonWork/github-skills` 的 junction，改这里就是改仓库本体：

```bash
cd /c/Users/11048/RaccoonWork/github-skills
git add -A skills/excalidraw-source-map
git commit -m "feat|fix|docs(范围): 一句话说清改了什么"
git push origin main
```

---

## 按需专题：默认不做

**图集是主交付，专题是附录。不要主动写。**

只有读者卡住时才补，判据不在"这个概念重不重要"，在**读者是不是靠图已经过不去了**：

| 信号 | 动作 |
|---|---|
| 明说没懂（"X 是个什么函数"） | 先用一段话答，别急着开专题 |
| 一轮之后还卡 | 开专题 |
| 要例子而非要图 | 直接开专题 |
| 同一概念被追问 ≥ 2 次 | 主动提议开一节讲透 |
| 复述测试两问答不出 | 缺的是因果 → 开专题 |

形态固定：**追加到已有页面的 `<article>`**，不新建文件。骨架、素材分工、落地约束、验收在 `references/deep-dive.md`。

---

## 红线

**分析类（违反即重做）**

- 没有链路清单不许动笔。清单在 `assets/chains-template.md`。
- 代码必须按 `文件:行号` 真实切片，禁止手抄、改写、凭记忆补。
- **源码引用一律做成源码链接（全局规则）**：正文、表格「依据」列、图注里的 `文件:行号` / `路径:行号` 必须写成
  `<a class="srclink" href="src/opencode/..."><code>文件:行号</code></a>`，禁止裸 `<code>文件:行号</code>` 文本；
  `<pre>` 代码块内注释除外。`lint_atlas.py` 的 `src-ref` 会拦。
- 只写 happy path 视为未完成：关键 early-return / 异常路径至少各写一条。

**凭据类**

- 截图**只留关键代码**（6–16 行），每 2–3 行一条注释，注释写「为什么」不写「是什么」。
- **三句话能说清的判断，不贴代码。**整段方法搬上来再高亮三行 = 没做取舍，读者只多滚一屏。
- 行号只由 `counter-reset:ln N`（N = 起始行-1）生成；**永不手写、永不手改**。要裁已写好的块，跑 `scripts/trim_sx.py`。
- 省略必须显式：`.gap` 行写清**省掉的是什么**（「与切点无关的两个分支」），不是只写省了几行。
- 缩进按语义重排，不按源码原样：同层一律顶格，只有真实嵌套缩进，**每级 2 空格**；原样搬 3–5 层 tab 会看起来像整块居中。

**可视化类**

- **每个要点前没有 `.flw` 流程条 → 未完成。** 读者不能在第一步就撞源码。
- **`.flw` 只有两格（入口/出口）→ 未完成。** 主框少于 3 个、没有分组或分叉、旁注列空着，都是把流程条写成了表格行。
- **流程条带环号，却没有代码那一侧的接头（`.spine` 或源码链）→ 未完成。** 环号是正文、源码卡、推演步号三处的接头；
  代码那一侧不挂环号，接头就断了一头，读者只能自己猜「第 3 环是哪张卡」。
  用 `scripts/render_spine.py`（第 1 维 1.2 的 `.spine`）或 `render_sxchain.py`，环号取自同一条流程条（子集即可，至少 3 环）。
- **源码链与流程条中间隔了说明段落 → 未完成。** 「上面那条流程条」会变成「上文某处」。
- **第 1 维 1.2 不是 `div.spine`，或把 `runStep` / `SessionStep.attempt` / `advanceToStep` 整段内联成主线长卷 → 未完成。**
  大块只写带下划线的名字（xref），点开在页签里看；主线只留三段骨架（装配与启动 → 主循环 drain → 退出结算），
  约 2 屏（≤ ~120 行）。每一项大块都要有对应支线（参照 19 条：promptPrepare / coordinator / execSettled / inboxOps /
  settleStale / advanceToStep / contextSelect / titleGen / compactionCompact / modelRequest / runStep / attempt /
  outcome / attemptTail / toolFiber / toolsExecute / classifyToolExits / streamPublisher / retry）。
- **主线或支线里出现源码没有的函数名 / 变量名 / 事件名 / hook 名 → 未完成。** 可以精简、删冗余边界条件，
  但名字必须逐字同源码；整条链路、全部 hook（`★`）与事件（`◆`）不得少（`★`/`◆` 写在触发行 / 发事件行的上一行）。
- **`.spine` 缺 `#spine-style` / `#spine-js`、点开过支线后点「主要流程」切不回、关别的页签被踢回主线 → 未完成。**
  只能由 `scripts/render_spine.py` 生成完整片段（样式与交互见 `assets/spine.css` / `assets/spine.js`），
  页签点击走 `.spine-bar` 事件委托，`closeTab` 只在关的是激活页签时回落 `main`。规范见 `references/trace-spine.md`。
- **6 提示词只有上下堆叠的卡片 / 表格，没有 `div.explorer` 左选右看；或指令快照没有逐节提示词块 + 黄色槽位与同编号说明 → 未完成。**
  必须用 `scripts/render_explorer.py` 生成：左栏按组列条目（`intro` 总览可选），右栏按固定顺序渲染
  `k → h → sum → warn → rows → code → ol → blocks → src`；场景按钮切换「发生什么 → 多出哪一条」。
  提示词块用 `tpl` + `slots` + `notes`，每个 `[[n]]` 有对应值的黄色槽位和同编号说明；
  面向中文读者时固定散文译成中文（XML 标签 / 变量名 / 函数名 / 工具签名原样），并在上方标注「中文译文」。
  禁止手抄 `explorer.css` / `explorer.js` 或在页面另写 `<style>` 覆盖 `.explorer`。规范见 `references/explorer.md`。
- **数据结构章节没有 `.ns` 嵌套树 → 未完成。** 字段表替代不了包含关系。
- **插件章节没有一段真实扩展源码（默认导出函数 + `pi.on` / `pi.register*`）→ 未完成。**
  钩子表只说「有哪些位置」，不说「插件长什么样、`pi` 是什么」；例子必须带一个能改变循环走向的调用
  （拦工具 / 追加回合 / 取消操作），并用一张表把它映射到循环里的具体一步。
- **提示词章节只有顺序图和拼装代码、没有一次真实拼装结果 → 未完成。** 固定一组输入跑一次构造函数，
  把返回原样贴出来（长段可折，图注写明折了什么），再配一张「section → 代码里谁写的 → 实际文本」表。
- **subagent 章节没有回答「默认在主进程内还是新开子进程」，或漏掉能派哪些代理 / 权限 / 续聊 / 取消 / 并发 / 自我认知 → 未完成。**
  要给出默认值（哪个配置或哪一行判断决定）、另一种模式怎么触发、判据在源码哪一行
  （同进程 `createAgentSession` / `agents.create`，新进程 `spawn()`）；只写「同进程或独立进程都行」不算回答。
  权限、续聊、取消是固定回答项，必须写出子代理按什么规则审批、怎么续上同一个子会话、父会话中断时会不会被一起取消。
  **9 固定不展示源码**：不贴源码卡或代码片段，用 12 行表（进程模型、能派哪些代理、深度上限、模型、工具与代理、权限、
  工作位置、并发、结果回传、续聊、取消、自我认知）的大白话说明表层控制策略；禁止用「点名」「后台自动用」这类比喻，
  主代理 / 隐藏代理要写清是什么、各自做什么。
- **3 插件章没有「插件能加什么」能力表、真实接口结构块或分组联动示例 → 未完成。**
  能力表固定 3 列：能加什么（名称下面附源码链接，不单独设依据列）/ 怎么加 / 效果与边界，用 `render_plugin_caps.py` 生成；
  接口结构块必须是 harness 真实类型（如 `Plugin.Context`），按源码顺序列全顶层字段，每个字段上方一行中文注释（同缩进），
  用 `render_fields_block.py` 生成，禁止拿自己编的 `ctx` 对象当接口结构；
  联动示例按用途分组写成有序列表（至少 3 组，通常 5 组：会话与执行 / 注册表编辑 / 事件与数据 / 权限 / 界面交互），
  每组一段最短高亮代码（`render_code_block.py`），写清 `yield*` 的运行上下文与做不到的边界。规范见 `references/plugin-chapter.md`。
- **插件介入点不落到 loop 源码行 → 未完成。** 每个介入点要写出 `文件:行区间`、当时在干什么、此阶段能改什么（改参数 / 拦下 / 换结果 / 只能看），只写「工具执行前后」「请求之前」这种阶段名不算。
- **日志章节没有「格式 + 一条真实记录」或写入时机没落到 loop 源码行 → 未完成。** 要写清 header 字段、每行 entry 的字段与 `type` 取值、贴一条合法样例行（标明来源）；每个写入时机给出 `文件:行区间 → 函数 → 写出哪种 entry`，只写「模型回复后落盘」不算；**写入时机必须用代码块呈现**——贴核心几行真实源码（多函数用 `// 1.` `// 2.` 拼在同一张卡，行号各自回原文件），写出的 entry 用 JSON 对象代码块，不要写成文字表格。
- **提示词章节没写「插件能控制哪些 section」→ 未完成。** 至少列出 `promptSnippet`（→ `<tools>`）、`promptGuidelines`（→ `<rules>`），以及整份覆盖 `systemPrompt` / 自定义消息等入口（按源码），配一段真实插件的完整示例代码（注册工具/命令并带提示词字段），并指出写出的文字落在哪一段。
- **每一维没有「源码入口」块 → 未完成**（12 回退除外：按 12 专项，不展示源码与任何图，只要策略说明 + 情况列表）。
  在节首放 `<p class="src-entry">`：1–5 条 `符号名 — 路径:行号`
  （能带仓库链接就带）。整体链路给核心循环函数，fork / subagent 给对应函数；日志这类分散的维度，
  必须同时给出「写日志的函数」和「日志记录类 / 结构」两处位置。只写文件名、不写行号，或只写一句「见源码」不算。
- **回退章节没先交代策略、贴了源码卡 / 源码片段、或画了图（流程条 / 时序图 / SVG）→ 未完成。** 必须先说明回退策略与快照存储（独立 Git 仓库 /
  影子仓库 / 文件副本 / 版本库？存在哪、何时拍、拍什么），再用列表逐条回答「回到哪个快照版本 / 用户中途改过 /
  用户已删除 / 新增文件」；不展示源码卡、源码入口和代码片段，也不画任何图——这一节只要策略说明 + 情况列表。
- **没有 13「事件时机」→ 未完成。** 逐条列出全部扩展事件：**事件名（源码链接放名称下面）+ 什么时候触发（必须说人话）+ 作用**
  （能不能改值 / 拦下 / 只是通知）。触发时机写成「请求大模型前」「工具执行前」「工具执行后」「一轮对话开始时 / 结束时」这种
  一眼能懂的表述，禁止写「入口准入后」「边界判空」「开流前」「规则求值后」这类内部步骤名。按「能改能拦」与「只读通知」分组，
  放一张 `table.evt-table`；**固定 3 列，不展示核心代码 / 代码片段，也不单独设依据列**，源码链接用 `a.srclink` 放在事件名下面；
  只列插件钩子表、不列事件名不算。**必须按 `references/event-catalog.md` 写 JSON 并用 `scripts/render_events.py` 生成**，
  不要手写这张表。
- **第 1 维没有场景推演页 → 未完成。** 流程条说「做了什么」，推演说「做完之后现场是什么样」，两样缺一读者拼不出全貌。
- **推演页只有一个场景 → 未完成。** 至少 turn / tool / compact 三个；只讲主路径，读者遇不到分支。
- **中栏没有 `src` → 未完成。** 贴了代码却不说是哪个文件的哪几行，读者没法回查，也没法判断是不是这一段生效。
- **场景推演里 `delta` 路径与 `snap` 对不上 → 未完成。** 高亮不出现，读者以为什么都没变。
- **推演里的数字与日志/压缩等章节的结论不一致 → 未完成。** 读者只会信一个，然后两个都不信。
- 时序图的角色名写成纯中文（「发起方」）而不带源码标识符（`fork(boundary?)`）→ 未完成。
- 大图没包 `.viewer[data-zoom]`，或全屏后**没有「退出全屏」按钮**、不能拖动缩放 → 未完成。
- **页面里有 `.viewer` 却没有 `vfs-exit` 按钮 → 未完成。** 那是 `atlas.js` 没注入，滚轮、拖动、全屏
  全都不生效，查看器只是个带边框的 div。只能靠 `build_page.py` 注入，不要手写这段 JS。
- **另起一个 `<style>` 块重定义 `.flw-*` / `.ns-*` / `.viewer` → 未完成。** 后定义的会覆盖 `atlas.css`，
  同一个组件在两个页面里栅格、字号都不一样。缺什么就往 `assets/atlas.css` 里加，再重新注入。
  图在宽容器里被裁、要写 `max-width` 补丁，是 `atlas.js` 的 fit 有问题，修 fit，不要在页面里打补丁。
- **流程条环号断裂或重号 → 未完成。** 环号是正文「第 N 环」、源码卡、推演步号三处的接头，
  从 1 连续编号；主框有几个就编几个。
- **数据结构章只有树和表、没有 `.sxf` 字段注释卡 → 未完成。** 读者读到「`byId: Map<string, SessionEntry>`」
  仍然不知道谁往里塞、什么时候读、失败时谁负责回滚。一段代码值不值钱，全看那两行注释。
- **工具章没有「内置工具分类及其数目」清单卡（`.tinv`）→ 未完成。** 读者答不出「给了模型哪些工具、各几个」，
  后面的审批、沙箱讨论全是悬空的。卡片默认折叠（注册工具 + 模式两张卡），注册工具必须每个工具一行
  配一句中文说明，模式卡用大白话讲清怎么来的；「一切即插件」的 harness 按官方默认装配逐行数，
  默认关的行、按模式开的行单列进 `modes`，别混进合计；个数与合计由 `render_tools.py` 按工具名个数算。
- **代码块里多个字段挤在同一行、解释性注释写在代码行尾、右侧注释写用途解释、字段上方没有中文注释，
  或 `pre.code` 没有语法高亮 / 缩进错乱 → 未完成。**
  每个字段独占一行、上方必须有中文注释（同缩进）；所有代码块必须有语法高亮（`.k` / `.s` / `.c` / `.n` / `.f` / `.p`）
  与 2 空格层级缩进；**解释性注释一律单独写在代码上方**；行尾 `//` 只允许出现在变量 / 赋值行上写值（枚举 / 范围 / 示例值），
  语句行上的解释、原因、事件 / 钩子说明挂在行尾同样算未完成。
- **10 日志没有「日志类型目录」交互区（`div.logcat`）或只贴一两个样例行 → 未完成。**
  左侧全部落盘类型、右侧字段结构与变种 Tab，按 `references/log-catalog.md` 生成；每个类型必须用大白话说明是什么、
  何时出现、转成什么，多项场景用竖排有序列表。
- **10 讲重启恢复 / 日志转模型消息却没有转换沙盒（`div.csb`）→ 未完成。**
  必须用 `scripts/render_conversion_sandbox.py` 生成三栏沙盒：左栏日志流（阶段二切为模型消息）、
  中栏当前处理策略、右栏最新数据结构；按 `references/conversion-sandbox.md` 编写。
- **10 没有按 `references/log-chapter.md` 的固定顺序与五个 UI 组件生成，或手写了组件的 CSS/JS 拷贝 → 未完成。**
  固定结构：一、日志组成部分 → 二、同步还是异步写日志 → `.logtl` → `.logcat` → 写入时机源码卡 →
  重启恢复三段（`.lgw` 选区窗口 → `.lmap` 转换总览 → `.csb` 转换沙盒）；全部由脚本生成，用 include 拼装。
- **把 3 项以上的并列内容用顿号 / 逗号塞进一句话，或专业术语未解释就使用 → 未完成。**
  竖排有序列表优先；所有术语首次使用前先解释或改用大白话，例如不能只写「不可重放」。
- **源码卡的注释还是英文 → 未完成。** 代码是英文的没问题（标识符就是证据），注释是给人读的；
  「`// Outer loop: continues when …`」这种原样搬过来，等于让读者在中文页里做一次翻译。
  用 `slice_source.py --zh` 换掉，行号不动。
- **推演页的入口只在正文里、顶栏没有 → 未完成。** 正文那张 `.scene-cta` 滚过去就找不到了，
  顶栏要常驻一个 `.scene-jump`（贴右、绿色），任何位置都能一步跳进沙盘。
- **字段卡的注释里夹着英文单词 → 未完成。** 「只 push 不删」「leafId 是游标」这种半中半英，
  读者要在两种语言之间来回切一次；字段名下一行就是，注释里再抄一遍只是噪音。
  写「只追加不删」「当前分支末端是游标」。源码自带的英文注解也别留着，让脚本折掉。
- **顶栏写在 `<header>` 后面 → 未完成。** 滚动后章节入口消失，读者只能一路拉回顶部。
- **`.scene-cta` 指向的页面不存在 → 未完成。** 读者点进去是 404。
- **推演页没有回图集的按钮 → 未完成。** 独立页只有「上一步/下一步」，读者走完就卡在那一页，
  只能按浏览器后退，还不一定退回原来那一条流程条。按钮由 `build_scene.py` 按 JSON 的 `back` 填。
- 手写查看器按钮 / 手摆 SVG 坐标 → 未完成；用 `build_page.py` 与 `render_*.py`。
- 字号按**等效字号**算：图内正文 < 11px、角色名 < 13px 即「得放大才看得清」。680 宽画布里的 9px
  在 1200 宽容器里显示成 15.9px，是合格的；2822 宽画布里的 10.2px 折算后只有 4.3px，是不合格的。

**结构类**

- 嵌套视图最多 3 层；第 4 层折成字段表。
- SVG 的每个 `<text>` 必须写 `dominant-baseline="central"`；每个 `<svg>` 必须有 `viewBox`。
- 沙盒示例必须真跑，输出必须粘贴；生效点三条（证据/归因/反事实）写满。

**禁止项**

- 「自查 N 个问题」板块 —— 读者不是来考试的。
- 「先纠正 N 个误会」板块 —— 直接陈述事实，不要用否定式开场。
- 比喻（卷宗/复印/印章/账本/血统） —— 用真实数据结构名。
- 图例 / 色键 / 总结横幅。
- 自造说法的标题（「两个常量之间的距离」「三个世界的交界」）—— 标题只写对象和结论，名词必须是代码里有的。

---

## 参考文件

按需读取，不要一次性全读。第 1 项必读。

| 文件 | 什么时候读 |
|---|---|
| `references/harness-lenses.md` | **分析 harness 的第一件事**：十一维的必答问题、取证清单、产物要求、常见坑 |
| `references/visual-system.md` | 选组件、定字号、查查看器行为、避免反模式 |
| `references/analysis-playbook.md` | 非 harness 项目的第一件事：取证切口、链路清单、节点粒度、分层拆图 |
| `references/atlas.md` | 起页面、定章节形状、选组件、渐进式披露的具体写法 |
| `references/source-shots.md` | 切代码块、写注释、高亮、行号与窗口条规范 |
| `references/structure-views.md` | 讲「谁装在谁里面」、字段取值域、事件序列 |
| `references/diagrams.md` | 手画内联 SVG：坐标、字号、留白、箭头、配色 |
| `references/sandbox.md` | 写可运行示例：mini 实现、真实输出、生效点 |
| `references/scene-walkthrough.md` | **做场景推演时**：字段表、粒度、快照放什么、验收四问 |
| `references/sx-chain.md` | **把源码串成链路时**：环号规则、切片方式、验收五问 |
| `references/trace-spine.md` · `scripts/render_spine.py` | **第 1 维 1.2 整体链路（动笔前先读）**：简化版主线 + 支线页签 `.spine`：三段主线、19 条支线参照清单、简化与保真规则（名字同源码 / hook `★` / emit `◆`）、UI 结构与交互、验收清单与常见错误 |
| `assets/spine.css` · `assets/spine.js` · `assets/spine-example.json` | `.spine` 的样式与交互框架（由 `render_spine.py` 内联进片段，页面不手写）；最小示例 JSON 可用来试跑 |
| `references/explorer.md` · `scripts/render_explorer.py` | **左选右看查看器（写 6 提示词前先读）**：`div.explorer` 的分组目录 + 右栏详情（字段表 / 结构代码 / 有序清单 / 提示词块 / 出处）、场景切换、`tpl + slots + notes` 槽位标注规则、中文译文规则、6 的两种固定用法、验收与常见错误 |
| `assets/explorer.css` · `assets/explorer.js` · `assets/explorer-example.json` | `.explorer` 的样式与交互框架（由 `render_explorer.py` 内联进片段，页面不手写）；最小示例 JSON 含总览 / 两组条目 / 场景 / 槽位提示词块，可用来试跑 |
| `assets/scene-template.html` · `scripts/build_scene.py` | 场景推演的模板与生成器（数据驱动，不手写 HTML） |
| `scripts/render_struct.py` | **字段注释卡**：给结构切片、逐字段压注释，产出 `figure.sxf` |
| `references/log-chapter.md` | **10 日志整章总编排（写 10 前先读）**：固定六段顺序、源码取证链路、五个 UI 组件与脚本清单、术语/枚举规则、完成判据与坑 |
| `references/log-timeline.md` · `scripts/render_log_timeline.py` | **10 日志写入时机**：竖向日志时序图 `.dia.logtl`（中间动作框 + 向下箭头 + 左侧同步/异步标注） |
| `references/log-catalog.md` · `scripts/render_log_catalog.py` | **10 日志类型目录**：左侧选类型、右侧字段结构与通俗说明（`explain` / `note`）、变种 Tab 的交互区 `div.logcat`，并写明全局字段注释规则 |
| `scripts/render_log_window.py` | **10 日志选区窗口 `.lgw`**：三种选区场景切换 + 分段条 + keepID 说明 + 规则卡片（数据规范见 `log-chapter.md`） |
| `scripts/render_log_conversion_map.py` | **10 日志转换总览 `.lmap`**：2×2 目标消息卡片 + 卡片内竖排有序日志清单 + 点击规则栏（数据规范见 `log-chapter.md`） |
| `references/conversion-sandbox.md` · `scripts/render_conversion_sandbox.py` | **10 日志→模型消息转换**：三栏转换沙盒 `div.csb`（左日志/模型消息、中策略、右最新结构），含 JSON 字段与样式规范 |
| `references/tool-inventory.md` | **写工具章时**：内置工具分类及其数目的口径、JSON 字段、验收四问、反例 |
| `scripts/render_tools.py` | **工具清单卡**：默认折叠的注册工具卡（分类 / 工具 / 一句话说明）+ 模式卡，产出 `figure.tinv` |
| `references/event-catalog.md` · `scripts/render_events.py` | **13 事件名录表**：固定 3 列（事件名 + 名称下面附源码链接 / 大白话什么时候触发 / 作用），不展示代码、不单独设依据列；JSON 字段、人话规则与校验见文档 |
| `references/plugin-chapter.md` | **写 3 插件章前先读**：固定编排、能力表 / 真实接口结构块 / 分组联动示例模板，三个生成脚本与 JSON 字段、反例与验收 |
| `scripts/render_plugin_caps.py` | **3 插件能力表**：固定 3 列（能加什么 + 名称下面附源码链接 / 怎么加 / 效果与边界），不设依据列 |
| `scripts/render_fields_block.py` | **真实接口结构块**：`Type { ... }` 逐字段上方中文注释 + 高亮，禁止拿自己编的 `ctx` 当接口结构 |
| `scripts/render_code_block.py` | **手写代码块高亮**：TS / JS / JSON → 带 `.k/.s/.c/.n/.f/.p` 的 `pre.code`，保留缩进并校验 2 空格层级 |
| `references/deep-dive.md` | **仅当读者卡住、要求举例/讲透时**：专题骨架与素材分工 |
| `references/design-tokens.md` · `layout-patterns.md` · `scene-format.md` · `variants.md` | 只在走路线 B（Excalidraw 画布）时 |
| `references/pitfalls.md` | 交付前自查对照 |
| `assets/harness-skeleton.html` | **harness 起手复制**：十一维骨架 + 四类组件实例 + 注入占位 |
| `assets/atlas-skeleton.html` · `assets/atlas.css` · `assets/atlas.js` | 通用骨架；样式与查看器交互（由 build_page 注入） |
| `assets/chains-template.md` | 非 harness 项目的链路清单模板（动笔前必须填） |
| `assets/template-minimal.excalidraw` · `assets/viewer.html` | 路线 B 的起手模板与查看器 |

---

## 验收

**三关，缺一不可。**

第一关，结构：生成后必须跑脚本，不要靠肉眼。

```bash
python scripts/build_page.py --in <页面.html> --check   # 样式与查看器脚本已内联？
python scripts/lint_atlas.py <页面.html> [--harness]    # 标签配对/死锚点/编号漂移；--harness 另查十一维与组件
python scripts/probe_page.py <页面.html> --id <篇> --out-dir /tmp/probe
python scripts/shoot.py --page /tmp/probe/probe_<篇>.html --out /tmp/p.png --height 3000
```

截图至少看四处：**第一张源码卡**（行号是否对齐）、**任意一张 SVG / 时序图**（文字是否压框、标签是否重叠）、
**任意一棵 `.ns`**（第三层是否还看得清）、**一个 `.viewer`**（点全屏 → 拖动 → 点「退出全屏 ✕」，三件事都要成）。

`--harness` 会检查：十一维的节是否齐全、每节是否有图、数据结构是否有嵌套树、
每个 `<svg>` 是否有 `viewBox`、查看器是否带 `data-zoom` 且能退出。缺项直接判失败，不要手改断言去绕。

它还会拦六类「生成时看不出、事后才暴露」的问题，都按 error 报：

| 检查 | 说明 |
|---|---|
| `viewer-inject` | 有 `.viewer` 但没有退出按钮 → `atlas.js` 没注入，查看器是死的 |
| `atlas-rewrite` | 另起 style 块重定义 `.flw-*` / `.ns-*` / `.viewer` → 覆盖 `atlas.css` |
| `flw-number` | 流程条环号断裂、重号，或主框数与环号数不一致 |
| `scene-link` | `.scene-cta` 指向的推演页不存在或不是 `build_scene.py` 产物 |
| `scene-back` | 推演页没有回图集的按钮、按钮 href 是 `#`、或指向的页面不存在 |
| `scene-kinds` | 推演页场景 < 3，或缺 turn / tool / compact 三种之一：读者看不到循环的分支 |
| `harness-struct` | 数据结构章没有 `.sxf` 字段注释卡：树和表都不回答「谁写这个字段」 |
| `tools-inventory` | 工具章（4）没有 `.tinv` 工具清单卡；分类 rowspan 与个数不符、工具行缺中文说明、合计与实际行数不一致、模式列数不对或入口数（有该列时）不是数字 |
| `struct-density` | 字段卡注释少于代码行的 35%：只注一半，读者仍要自己读代码 |
| `struct-size` | 字段卡切了 60 行以上源码：该用 `skip` 只留关键字段 |
| `sxf-cn` | 字段卡注释或图注里夹着英文单词：注释要中文直译，字段名下一行就有 |
| `sx-cn` | 源码卡的注释还是英文：切片时用 `--zh` 译成中文，行号不动 |
| `nav-scene` | 有 `.scene-cta` 但顶栏没有指向推演页的入口：滚动后读者找不到 |
| `topbar-first` | 顶栏写在 `<header>` 后面：滚动后没有章节入口 |
| `scene-steps` | 推演总步数少于 8，看不出结构怎么变 |
| `sx-chain` | 流程条有环号，但既没有 `.spine`（1.2 主线 + 支线）也没有源码链，或链的环号与流程图对不上 |
| `spine-assets` | `div.spine` 缺配套的 `#spine-style` 或 `#spine-js`：只贴了 div，页签点不开 / 没样式（用 `render_spine.py` 生成） |
| `spine-shape` | `div.spine` 缺静态「主要流程」页签或它的面板：点开支线后切不回主线 |
| `spine-data` | `div.spine` 缺 `.spine-data` JSON、JSON 不合法或没有任何支线 |
| `spine-meta` | 支线缺 `title / file / range / html`，或 `html` 里没有 `.fn-head`（真实文件 · 行区间） |
| `spine-xref` | `a.xref` 的 `data-fn` 指向不存在的支线，或主线 / 支线里残留 `{{…}}` 标记 |
| `spine-links` | 主线里一个跳转支线都没有（warn）：大块没交出去 |
| `explorer-assets` | `div.explorer` 缺配套的 `#explorer-style` 或 `#explorer-js`：只贴了 div，左栏点不动 / 没样式（用 `render_explorer.py` 生成） |
| `explorer-shape` | `div.explorer` 缺双栏骨架（`.ex-side` / `.ex-main` / `.ex-detail`），或左栏没有任何 `.ex-item[data-node]` 条目 |
| `explorer-data` | `div.explorer` 缺 `.ex-data` JSON、JSON 不合法、`nodes` 为空，或 `default` 不在 `nodes` 里 |
| `explorer-node` | 条目没有 `html`、缺 `<h4>` / `.ex-sum`；左栏 `data-node` 在 `nodes` 找不到；`nodes` 里有没列进左栏的孤儿条目 |
| `explorer-scene` | 场景按钮 `data-scene` 没定义，或场景 `target` 不在 `nodes` 里 |
| `explorer-slot` | 提示词块残留 `[[…]]`；有槽位却没有紧跟的 `.ex-notes`；槽位编号与说明编号不一致；有 `.ex-notes` 却没有槽位 |
| `explorer-src` | 某个条目没有 `.ex-srcs` 出处（warn）：读者回查不到 `文件:行号` |
| `css-font` | 样式里字号 < 11px（`kf-tag` 折叠控件除外） |
| `svg-font` | 折算到页面宽后等效字号 < 11px，一张图报一次，不逐条报 |
| `src-entry` | 某一维（1、2、3–13）没有 `.src-entry` 源码入口块：读者不知道该从哪个函数读起 |
| `src-ref` | 正文 / 表格依据 / 图注里的 `文件:行号` 没有包成 `a.srclink` 源码链接（`<pre>` 代码块内注释除外） |
| `subagent-plain` | 9 subagent 贴了源码卡 / 源码片段，或表层控制表缺少固定维度（进程模型、能派哪些代理、深度上限、模型、工具与代理、权限、工作位置、并发、结果回传、续聊、取消、自我认知） |
| `event-catalog` | 13 事件时机没有 `table.evt-table` 事件名录（固定 3 列：事件名+名称下面的源码链接 / 什么时候触发 / 作用） |
| `event-plain` | 13 事件表还展示了核心代码、单独设了依据列、事件名下面缺源码链接，或触发时机写成内部步骤名而不是大白话 |
| `log-format` | 10 日志没有贴出日志样例行（`<pre>` 里一条含 `"type"` 与 `"timestamp"` 的记录）：读者不知道每行存的是什么 |
| `log-timeline` | 10 日志没有 `figure.dia.logtl` 竖向日志时序图，或 10 里出现了横版 `.seq`：必须用 `scripts/render_log_timeline.py` 生成 |
| `log-catalog` | 10 日志没有日志类型目录交互区 `div.logcat`（含 `.lc-item` / `.lc-pane`）：必须用 `scripts/render_log_catalog.py` 生成，左侧选全部落盘类型、右侧看字段结构、变种用 Tab |
| `log-timing-code` | 10 写入时机没有拼合代码块（`// 1.` `// 2.` …）或没把写出 entry 贴成 JSON 对象代码块（warn） |
| `plugin-caps` | 3 缺少「插件能加什么」3 列能力表、还带着依据列，或源码链接没放在第一列名称下面（`span.evt-src`） |
| `plugin-fields` | 3 缺少真实接口结构块（`Type { ... }`），或字段上方缺中文注释 / 字段未用 `.p` 高亮 |
| `plugin-examples` | 3 缺少按用途分组的最短联动示例（有序列表内至少 3 个 li 含高亮代码块），或示例代码块没有语法高亮 |
| `plugin-loop` | 3 插件没有给出 loop 的 `文件:行号`：介入点没落到具体代码行（warn） |
| `prompt-plugin` | 6 提示词没写「插件能控制哪些 section」（warn） |

路线 B 用：

```bash
python scripts/verify_excalidraw.py <文件或目录> [--variant A|B|C] [--no-numbering] [--no-main-card]
```

退出码非 0 即失败，逐条按提示修。**不要把断言逻辑贴进上下文或重写脚本**，跑它、读输出即可。

第二关，语义：**复述测试**。让没读过源码的人回答——入口是什么、有几个决策点、状态最后写到哪、哪一步最反直觉。答不出来就是漏了环节，回第 2 步补清单，不要靠加注释硬圆。

第三关，只在交付了专题时：每个示例都能跑通吗、输出是粘贴的还是编的、每段生效点写满三条了吗、把专题删掉图集还成立吗。最后一问答"不成立"，说明图本身没写完。

起手：复制 `assets/atlas-skeleton.html`，删掉示例节，把 `<article>` 换成你的内容。
