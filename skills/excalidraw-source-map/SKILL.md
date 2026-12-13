---
name: excalidraw-source-map
description: '把源码讲成一份能顺着读下去的图集：分析 agent harness / agent 框架时按固定的十维（执行链路、数据结构、插件、工具权限、沙箱、提示词、压缩、fork、subagent、日志、并发锁、回退）逐维取证，再用带真实行号的源码卡、嵌套结构树、表层流程条、时序图和可缩放全屏的查看器组织成一页 HTML。适用于 harness/框架源码梳理、调用链、插件系统、fork/subagent、日志与并发等「逐段看代码 + 看关系 + 要能回查行号」的讲解。'
version: 3.0.0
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
| **A · harness 十维页（默认）** | 一个 HTML：00 总览 + 十维正文，含源码卡、嵌套树、流程条、时序图 | 被分析的是 agent harness / agent 框架 |
| **A′ · 通用图集页** | 同上，但按「链路清单」组织，不套十维 | 渲染引擎、编译器、网络库等非 harness 项目 |
| **B · Excalidraw 画布** | `.excalidraw` + PNG/SVG | 明确要求白板/手绘风，或只想要一张全景图 |

A 的规范：`references/harness-lenses.md`（十维）+ `references/visual-system.md`（技术栈与组件）+
`atlas.md`（页面）· `source-shots.md`（源码卡）· `structure-views.md`（嵌套结构）· `diagrams.md`（SVG）· `sandbox.md`（沙盒）。
B 的规范：`references/design-tokens.md` · `layout-patterns.md` · `scene-format.md` · `variants.md`，校验用 `scripts/verify_excalidraw.py`。

三条路线共用同一套分析流程和你下面这些红线。**先分析，再选形态。**

---

## 十维：harness 的固定分析角度

分析 harness 时，这十维就是页面骨架。**缺一维视为未完成**；每一维都要有「一句话结论 + 一张图 + 一块源码」。

| # | 维度 | 必答的核心问题 |
|---|---|---|
| 1 | 整体执行链路 | 几层循环？**一轮的终止条件有哪些**？每个出口对应哪个 reason？ |
| 2 | 数据结构 | 有哪几个核心结构、各活多久、谁持有谁、谁是真相谁是投影 |
| 3.1 | 插件 | 怎么注册、在 loop 哪几个点生效、怎么卸载 |
| 3.2 | 工具与权限 | 支持 code mode / PTC 吗？几层审批？规则还是模型审批？ |
| 3.3 | 沙箱 | 管哪些工具和操作、越权后果、平台差异 |
| 3.4 | 提示词 | 缓存策略、system 怎么拼、工具怎么进、AGENTS.md 与个性化怎么注入、有哪些消息类型 |
| 3.5 | 上下文压缩 | 界限、是否另起模型摘要、压缩提示词、对各类消息怎么处理 |
| 3.6 | fork | 实现原理、切点、日志继承与补收尾 |
| 3.7 | subagent | 进程模型、并发上限、模型/工具/沙箱继承、最大深度、消息回传、自我认知 |
| 3.8 | 日志 | 写在哪、时机、先入库还是先投影、崩溃怎么恢复 |
| 3.9 | 并发资源锁 | 多 agent 抢同一资源的手段、粒度、失败行为 |
| 3.10 | 回退 | 怎么恢复现场；资源不见或被改过怎么办 |

每一维的取证清单、产物要求和常见坑，在 `references/harness-lenses.md`。**不要凭记忆填表**：
写「没有这个能力」也要给出「查了哪里、为什么判断没有」。

---

## 视觉系统：四类图，一套交互

| 要表达 | 组件 | 生成方式 |
|---|---|---|
| 表层流程：这一步做什么、下一跳是谁 | `.flw` 流程条 | `scripts/render_flow.py` |
| 包含关系：谁装在谁里面 | `.ns` 嵌套树 | `scripts/render_tree.py` |
| 跨角色顺序：谁先调谁 | `.seq` 时序图 | `scripts/render_sequence.py` |
| 真实代码：哪一行生效 | `.shot` + `pre.sx` | `scripts/slice_source.py` |

四条硬约束：

1. **每个要点前面必须有一条 `.flw`**。读者先看现象，再看源码。
2. **数据结构必须有一棵 `.ns`**，最多 3 层；字段表只能补充。
3. **凡两个以上角色 + 有先后**，用时序图；角色名写源码标识符，中文作用放下面小字。
4. **大图必须能放大、能拖动、能全屏、能退出全屏**（按钮 + Esc）。统一用 `.viewer[data-zoom]`，
   `scripts/build_page.py` 注入的 `atlas.js` 会自动补控件，**不要手写按钮**。

技术栈是**零第三方依赖**：纯 HTML/CSS/内联 SVG + 一段内联 JS，Python 标准库生成，单文件离线可开。
理由与反模式在 `references/visual-system.md`。

---


## 三层模型

| 层 | 载体 | 颜色语义 |
|---|---|---|
| **证据** | 深色源码截图（`#282c34`，真实行号） | 只有三色荧光：蓝=关键行、绿=新增、红=切点 |
| **讲解** | 正文里的一句话断言 + 截图内的行尾注释 | 正文用 `#3b4048`，注释用绿 `#6a9955` |
| **关系** | 内联 SVG 箭头 / 结构视图的缩进线 | 红 `#e03131`（关键路径）、蓝 `#1971c2`（第二链路） |

三条硬规则：

1. **颜色不表示模块，只表示角色。**同一角色出现在哪都用同一色。
2. **代码块一律深色，正文一律浅色。**两者视觉上永不混用。
3. **强调色只有红和蓝。**全页彩色像素 ≤ 5%。

推论：**不要图例、不要色键、不要标题横幅、不要给卡片加彩色边框分类。**编号和位置就是导航。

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

1. **建十维表** — 用 `references/harness-lenses.md` 的十项，每维先填：有/无、主文件、一句话结论。
   填不出的维度标 `?`，不许猜；猜出来的结论最后一定会被源码打脸。
2. **逐维取证** — 按每一维的「取证清单」找符号，记 `文件:行号`。四类切口：注册/装配点、公共 API、
   框架回调、状态变更。异步处标断点（`await` 前后是两段）。判断「没有这个能力」也要留下查过的位置。
3. **定图的形状** — 每维先想「读者要看的是流程、包含、还是顺序」：
   流程 → `.flw`；包含 → `.ns`；跨角色顺序 → `.seq`；真实代码 → `.shot`。选错形状比写错字更伤。
4. **切片** — 用 `scripts/slice_source.py` 生成源码卡，不手拼；太长用 `scripts/trim_sx.py` 裁。
   留签名、分支条件、状态写入、调用下一跳；简单判断不贴代码，省略写 `.gap` 并说明省掉的是什么。
5. **生成图** — 写 JSON，跑脚本，不手摆坐标：
   ```bash
   python scripts/render_flow.py     --in flow.json --out flow.html
   python scripts/render_tree.py     --in tree.json --out tree.html
   python scripts/render_sequence.py --in seq.json  --out seq.html
   ```
   JSON 的字段说明在每个脚本的 docstring 里；改样式改 `assets/atlas.css`，不要改生成结果。
6. **组装页面** — 复制 `assets/harness-skeleton.html`，按十维填内容；把第 5 步的片段贴到对应
   `<!-- @flow: … -->` 占位处。非 harness 项目用 `assets/atlas-skeleton.html`，按链路清单组织。
7. **注入资源** — 生成单文件页面（样式与交互内联，离线可开）：
   ```bash
   python scripts/build_page.py --in page.tpl.html --out page.html
   ```
   幂等：重复跑不会叠两份样式。
8. **验收** — 结构脚本 + 截图 + 复述测试（见下）。**图里的字必须能在 100% 下读清**；
   放大靠查看器，不靠把字号调到 20px。
9. **推送** — 改完 skill 立刻提交并推到 GitHub，不留未提交改动。`~/.workbuddy/skills/excalidraw-source-map`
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
- 只写 happy path 视为未完成：关键 early-return / 异常路径至少各写一条。

**凭据类**

- 截图**只留关键代码**（6–16 行），每 2–3 行一条注释，注释写「为什么」不写「是什么」。
- **三句话能说清的判断，不贴代码。**整段方法搬上来再高亮三行 = 没做取舍，读者只多滚一屏。
- 行号只由 `counter-reset:ln N`（N = 起始行-1）生成；**永不手写、永不手改**。要裁已写好的块，跑 `scripts/trim_sx.py`。
- 省略必须显式：`.gap` 行写清**省掉的是什么**（「与切点无关的两个分支」），不是只写省了几行。
- 缩进按语义重排，不按源码原样：同层一律顶格，只有真实嵌套缩进，**每级 2 空格**；原样搬 3–5 层 tab 会看起来像整块居中。

**可视化类**

- **每个要点前没有 `.flw` 流程条 → 未完成。** 读者不能在第一步就撞源码。
- **数据结构章节没有 `.ns` 嵌套树 → 未完成。** 字段表替代不了包含关系。
- 时序图的角色名写成纯中文（「发起方」）而不带源码标识符（`fork(boundary?)`）→ 未完成。
- 大图没包 `.viewer[data-zoom]`，或全屏后**没有「退出全屏」按钮**、不能拖动缩放 → 未完成。
- 手写查看器按钮 / 手摆 SVG 坐标 → 未完成；用 `build_page.py` 与 `render_*.py`。
- 图内正文 < 11px、角色名 < 13px → 放大才读得清，等于没设计。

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
| `references/harness-lenses.md` | **分析 harness 的第一件事**：十维的必答问题、取证清单、产物要求、常见坑 |
| `references/visual-system.md` | 选组件、定字号、查查看器行为、避免反模式 |
| `references/analysis-playbook.md` | 非 harness 项目的第一件事：取证切口、链路清单、节点粒度、分层拆图 |
| `references/atlas.md` | 起页面、定章节形状、选组件、渐进式披露的具体写法 |
| `references/source-shots.md` | 切代码块、写注释、高亮、行号与窗口条规范 |
| `references/structure-views.md` | 讲「谁装在谁里面」、字段取值域、事件序列 |
| `references/diagrams.md` | 手画内联 SVG：坐标、字号、留白、箭头、配色 |
| `references/sandbox.md` | 写可运行示例：mini 实现、真实输出、生效点 |
| `references/deep-dive.md` | **仅当读者卡住、要求举例/讲透时**：专题骨架与素材分工 |
| `references/design-tokens.md` · `layout-patterns.md` · `scene-format.md` · `variants.md` | 只在走路线 B（Excalidraw 画布）时 |
| `references/pitfalls.md` | 交付前自查对照 |
| `assets/harness-skeleton.html` | **harness 起手复制**：十维骨架 + 四类组件实例 + 注入占位 |
| `assets/atlas-skeleton.html` · `assets/atlas.css` · `assets/atlas.js` | 通用骨架；样式与查看器交互（由 build_page 注入） |
| `assets/chains-template.md` | 非 harness 项目的链路清单模板（动笔前必须填） |
| `assets/template-minimal.excalidraw` · `assets/viewer.html` | 路线 B 的起手模板与查看器 |

---

## 验收

**三关，缺一不可。**

第一关，结构：生成后必须跑脚本，不要靠肉眼。

```bash
python scripts/build_page.py --in <页面.html> --check   # 样式与查看器脚本已内联？
python scripts/lint_atlas.py <页面.html> [--harness]    # 标签配对/死锚点/编号漂移；--harness 另查十维与组件
python scripts/probe_page.py <页面.html> --id <篇> --out-dir /tmp/probe
python scripts/shoot.py --page /tmp/probe/probe_<篇>.html --out /tmp/p.png --height 3000
```

截图至少看四处：**第一张源码卡**（行号是否对齐）、**任意一张 SVG / 时序图**（文字是否压框、标签是否重叠）、
**任意一棵 `.ns`**（第三层是否还看得清）、**一个 `.viewer`**（点全屏 → 拖动 → 点「退出全屏 ✕」，三件事都要成）。

`--harness` 会检查：十维的节是否齐全、每节是否有流程条、数据结构是否有嵌套树、
每个 `<svg>` 是否有 `viewBox`、查看器是否带 `data-zoom` 且能退出。缺项直接判失败，不要手改断言去绕。

路线 B 用：

```bash
python scripts/verify_excalidraw.py <文件或目录> [--variant A|B|C] [--no-numbering] [--no-main-card]
```

退出码非 0 即失败，逐条按提示修。**不要把断言逻辑贴进上下文或重写脚本**，跑它、读输出即可。

第二关，语义：**复述测试**。让没读过源码的人回答——入口是什么、有几个决策点、状态最后写到哪、哪一步最反直觉。答不出来就是漏了环节，回第 2 步补清单，不要靠加注释硬圆。

第三关，只在交付了专题时：每个示例都能跑通吗、输出是粘贴的还是编的、每段生效点写满三条了吗、把专题删掉图集还成立吗。最后一问答"不成立"，说明图本身没写完。

起手：复制 `assets/atlas-skeleton.html`，删掉示例节，把 `<article>` 换成你的内容。
