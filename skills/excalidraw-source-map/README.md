# excalidraw-source-map

> 把源码讲成一份能顺着读下去的图集 —— 真实代码当证据，一句话当讲解，图当结构。

属于 [450AIE/skills](https://github.com/450AIE/skills) 技能集。

## 这是什么

一个 Agent Skill：让 AI 在分析框架/库源码时，**先读懂再产出**——先列链路清单，再把真实代码按 `文件:行号` 切成截图，配上嵌套结构树、表层流程条、时序图、能跑的沙盒和可步进的场景推演，组织成一页可按锚点跳转的 HTML 图集。

分析 **agent harness / agent 框架**时，默认按**固定十维**走：执行链路、数据结构、插件、工具和权限、沙箱、提示词、压缩、fork、subagent、日志、并发锁、回退。每一维的必答问题与取证清单在 `references/harness-lenses.md`，缺一维视为未完成。

质量 90% 由分析决定。所以技能前半段是**怎么取证、怎么列链路、怎么判断切多细**，后半段才是组件与排版。跳过前半段，做得再精细也只是把错误的链路摆得更漂亮。

## 三条路线

| 路线 | 产物 | 用途 |
|---|---|---|
| **A · harness 十维页（默认）** | 一个 HTML：00 总览 + 十维正文 + 五类图 + 源码卡，外加一页场景推演 | 被分析的是 agent harness / 框架 |
| **A′ · 通用图集页** | 同上，按链路清单组织 | 渲染引擎、编译器、网络库等 |
| **B · Excalidraw 画布** | `.excalidraw` + PNG/SVG | 明确要白板/手绘风，或只要一张全景图 |

## 三层披露

读者不是线性读完的。先扫全貌，卡住了才往下钻。同一件事写三遍，粒度不同：

| 层 | 写在哪 | 写什么 |
|---|---|---|
| **L0 全貌** | 篇首导语 + 一张图 | 由几段组成、入口出口、一句话结论（≤ 5 行字） |
| **L1 机制** | 每节开头 + 一张源码截图 | 这一步做什么、条件、下一跳（2–4 句 + 8–20 行代码） |
| **L2 内部** | 结构视图 / 沙盒 / 场景推演 | 字段长什么样、边界在哪、走到第 3 步时结构里存着什么 |

层间用**同一个名字**衔接：L0 图里的「④ 写回日志」= 第 4 节标题 = 截图里 `append()` 那一行。

## 组件与交互

| 要表达 | 组件 | 生成方式 |
|---|---|---|
| 表层流程：这一步做什么、下一跳是谁 | `.flw` 流程条 | `render_flow.py` |
| 对象套对象、字段从哪来 | `.ns` 嵌套树 | `render_tree.py` |
| 跨角色顺序：谁先调谁 | `.seq` 时序图 | `render_sequence.py` |
| 真实代码，行号可回查，注释是中文 | `.shot` + `pre.sx` | `slice_source.py` |
| **执行链路：简化版主线，点开看支线** | `div.spine` 主线 + 支线页签 | `render_spine.py` |
| **按组线索左选右看 / 提示词槽位标注** | `div.explorer` 左目录 + 右详情 + 场景 | `render_explorer.py` |
| 代码串成链路，环号对齐流程条 | `.sxchain` 源码链 | `render_sxchain.py` |
| 字段谁写、谁读、什么时候清 | `.sxf` 字段注释卡 | `render_struct.py` |
| 给了模型哪些工具、各几个 | `.tinv` 工具清单卡 | `render_tools.py` |
| 有哪些事件、什么时候触发、能改什么 | `table.evt-table` 事件名录 | `render_events.py` |
| 同一份数据在 N 个时刻 | 场景推演页 | `build_scene.py` |

附加组件：`table.cmp`（对照）、`.note`（一句必记）、`.segs`（区间比例）、`.hook`（生效点）、`.pp-fold`（小知识折叠）。

十条铁律：

1. **每个要点前必须有 `.flw`**，一条至少 3 个主框、每行有旁注；只有入口和出口的两格流程条是表格。
   环号从 1 连续编，正文「第 N 环」、源码卡、推演步号三处同号。
   流程条有环号，就必须有代码那一侧的接头：**第 1 维 1.2 用 `.spine`（简化版主线 + 支线页签），
   其余用 `.sxchain`**；两者至少有一个，否则「图讲顺序、卡讲实现」中间没有接头。
2. 数据结构章必须有 `.ns`（最多 3 层）**和至少一张 `.sxf` 字段注释卡**：树讲包含、表讲可变性，
   字段卡讲「谁写、谁读、什么时候清」。卡里切真源码、每个字段两行注释，注释密度 ≥ 35%。
   注释**一律中文**，源码的英文注解折掉——写「只追加，不改不删」而不是「只 push」。
3. **第 1 维必须配一页场景推演，至少三个场景**：一条消息 / 一次工具调用 / 一次上下文压缩
   （`kind` = `turn` / `tool` / `compact`）。每场景 8–14 步，每步只改一个字段；三栏是
   界面 / 源码与阐述 / 数据结构，右栏给完整快照。只讲主路径，读者撞不到循环的分支。
   推演页是独立文件，页顶必须常驻「← 返回图集」（JSON 的 `back.href` 带锚点），
   否则读者走完就出不去，只能靠浏览器后退。反过来，主图顶栏也要常驻 `▶ 沙盘` 入口。
4. **多角色 + 有先后**用时序图；角色名写源码标识符，中文作用放下方小字。
5. 大图一律 `.viewer[data-zoom]`：滚轮缩放、拖动、全屏、**必须能退出全屏**（按钮 + Esc）。
   技术栈零第三方依赖：纯 HTML/CSS/内联 SVG + 一段内联 JS，Python 标准库生成，单文件离线可开。
6. **`<nav>` 是 `<body>` 的第一块，`<header>` 在它下面。** 顶栏 sticky 常驻，标题滚走就滚走；
   顺序写反，读者往下读时就没有章节入口。推演页的入口（`▶ 沙盘`）放顶栏末尾常驻——
   正文那张 `.scene-cta` 滚过去就找不到了。
7. **样式只有一个来源**：`assets/atlas.css`，靠 `build_page.py` 注入。页面里另起 style 块重定义
   `.flw-*` / `.ns-*` / `.viewer` 会覆盖它，同一组件在两个页面里就长得不一样。图被裁是 fit 的 bug，
   改 `atlas.js`，不要写 `max-width` 补丁。
8. **工具章（3.2）必须有一张 `.tinv` 工具清单卡**：分类 → 工具 → 个数 → 装配来源，合计由脚本按
   工具名个数算，不手写。插件型 harness（一切即插件）按官方默认装配逐行数，来源列写插件行 id；
   默认关的、按模式开的行（标准 / PTC / Team / 预设）放进第二张模式表，写清「模型直接看到 /
   入口数 / 怎么来的」——PTC 的入口数是 1，不是绑定数。
9. **第 1 维 1.2「整体链路」用 `div.spine`（`render_spine.py`）**：简化版主线只留三段骨架
   （① 装配与启动 → ② 主循环 drain 八行 → ③ 退出结算，≤ ~120 行）；`runStep` / `SessionStep.attempt` /
   `advanceToStep` 这些大块只写带下划线的名字，**Ctrl + 点击 / Ctrl + 右键**在顶部开页签看支线，
   支线里继续下钻。可以精简、删冗余边界条件，但函数名 / 变量名 / 事件名 / hook 名逐字同源码，
   整条链路与全部 hook（`★`）/ 事件（`◆`）不得少。样式与交互在 `assets/spine.css` / `spine.js`。
10. **3.4 提示词的「类型 → 细分来源」与「逐节提示词」用 `div.explorer`（`render_explorer.py`）**：
   左栏按组选条目、右栏看选中项的字段表 / 结构代码 / 提示词块 / 出处；提示词块的动态值写成 `[[n]]` 槽位
   （黄色高亮 + 上标编号），下面用同编号说明它取自哪里；面向中文读者时固定散文译成中文，标签 / 变量 / 签名原样。
   场景按钮切换「发生什么 → 多出哪一条」。规范见 `references/explorer.md`。

规范见 `references/visual-system.md`，执行链路 1.2 见 `references/trace-spine.md`，左选右看查看器见 `references/explorer.md`。

## 安装

```bash
npx skills add 450AIE/skills --skill excalidraw-source-map -g
```

或手动放进 agent 的 skills 目录（`~/.workbuddy/skills/`、`~/.claude/skills/`）。

## 什么时候会触发

- "把这段源码讲清楚，代码要贴出来"
- "梳理 React 的 render 流程 / diff 算法 / hooks 原理"
- "画个源码链路图，白板风"
- "fork / subagent 是怎么实现的，配源码截图"

不适用：纯概念介绍、需要精确排版的 UML、印刷级矢量交付。

**读完还卡住怎么办**：不会自动加料。只有当你说"没看懂"、"给几个能跑的例子"、或同一概念被追问第二次时，才追加一个**专题**——不是更多理论，是几个能 `node` 跑出结果的完整示例，每个后面写「哪一行生效、没有它会怎样」。规范见 `references/deep-dive.md`。

## 目录结构

```
SKILL.md                      主干：三条路线 / 十维 / 四类图 / 9 步工作流 / 红线 / 三关验收
references/
  harness-lenses.md           harness 十维：必答问题、取证清单、产物要求、常见坑（必读）
  mechanism-chain.md          通用机制分析链路：七问顺序、分析卡模板、横向校验、压缩示例问题表
  visual-system.md            技术栈与视觉系统：组件选择、字号下限、查看器行为、反模式
  analysis-playbook.md        取证切口、链路清单、节点粒度、分层拆图、复述测试
  atlas.md                    图集页：骨架、章节形状、组件选择、长页面三个坑
  source-shots.md             源码截图：留什么删什么、注释怎么写、行号机制、高亮语义
  structure-views.md          嵌套数据结构：三层上限、字段取值域、事件序列
  diagrams.md                 内联 SVG：viewBox、字号、dominant-baseline、箭头、四类图套路
  sandbox.md                  沙盒：mini 实现、真实输出、生效点三条、选题递进
  scene-walkthrough.md        场景推演：三个场景、字段表、三栏版式、验收六问
  sx-chain.md                 源码链：环号规则、切片方式、验收五问
  trace-spine.md              执行链路 1.2：简化版主线 + 支线页签 .spine（内容清单 / UI 框架 / 验收）
  explorer.md                 左选右看查看器 .explorer：分组目录 + 右详情 + 提示词槽位标注 / 场景（UI 框架 / 验收）
  deep-dive.md                按需专题：触发信号、6 节骨架、素材分工、验收
  plugin-chapter.md           3.1 插件章固定编排：能力表、真实接口结构块、分组联动示例与生成脚本
  design-tokens.md            画布路线的色值/字号/留白
  layout-patterns.md          画布路线：排布、走位、卡片数量
  scene-format.md             .excalidraw JSON 字段、图片挂载、双向绑定
  variants.md                 变体 A / B / C 的选择
  pitfalls.md                 交付前自查对照
scripts/
  build_page.py               把 atlas.css / atlas.js 内联进页面（幂等，产物单文件离线可开）
  render_flow.py              JSON → .flw 表层流程条
  render_tree.py              JSON → .ns 嵌套结构树
  render_sequence.py          JSON → 内联 SVG 时序图（自带可缩放全屏查看器）
  render_spine.py             JSON → 执行链路 1.2：简化版主线 + 支线页签（div.spine）
  render_explorer.py          JSON → 左选右看查看器（div.explorer：分组目录 + 右详情 + 提示词槽位标注）
  render_events.py            JSON → 3.11 事件名录表（固定 3 列、源码链接在名称下）
  render_plugin_caps.py       JSON → 3.1 插件能力表（固定 3 列、源码链接在名称下）
  render_fields_block.py      JSON → 真实接口字段结构块（逐字段上方中文注释 + 高亮）
  render_code_block.py        JSON → 手写示例代码块（TS / JS / JSON 语法高亮，保留缩进）
  slice_source.py             按 文件:行号 切片 → 直接产出 pre.sx（自动转义/着色/行号/gap）
  probe_page.py               从大页面抽出单篇 → 独立探针页（避免 #anchor 白屏）
  shoot.py                    无头截图 + 裁切（自动探测 Chrome/Edge）
  trim_sx.py                  把已有截图裁成「只留几行 + gap」，行号自动重算
  lint_atlas.py               结构校验；--harness 另查十维齐全、每维有流程图、数据结构有嵌套树
  verify_excalidraw.py        画布路线的几何与样式校验
assets/
  harness-skeleton.html       harness 起手复制：十维骨架 + 组件实例 + 注入占位
  atlas.css / atlas.js        统一样式与查看器交互（由 build_page.py 注入）
  spine.css / spine.js        .spine 主线页签的样式与交互（由 render_spine.py 内联进片段）
  spine-example.json          .spine 最小示例数据（试跑 / 对照 JSON 字段）
  explorer.css / explorer.js  左选右看查看器的样式与交互（由 render_explorer.py 内联进片段）
  explorer-example.json       .explorer 示例数据（总览 / 两组条目 / 场景 / 槽位提示词块）
  atlas-skeleton.html         通用起手复制：页面 + 组件实例（同样走注入）
  shot-template.html          反面/正面：同一段逻辑的两种截法
  chains-template.md          链路清单模板（动笔前必须填）
  template-minimal.excalidraw 画布起手模板
  viewer.html                 画布查看器（缩放/平移，零依赖）
```

## 脚本

```bash
# 切一段源码成截图（蓝色高亮 884/890，把 895-897 折成 ⋯，带窗口条）
python scripts/slice_source.py src/session/index.ts --start 879 --end 902 \
    --hl 884,890 --gaps 895-897 --bar --label packages/core/session/src/index.ts

# 截图太长：只留几行，其余折成带说明的 gap（行号自动重算，别手删 span）
python scripts/trim_sx.py docs/atlas.html --rg "L2205–L2206" --keep 2205,2206,2241,2249 \
    --note 2241:"中间是 setup 回调与两个分支，与切点无关"

# 起手：复制骨架 → 生成图 → 注入样式，产出单文件
python scripts/render_flow.py --in flow.json --out flow.html
python scripts/render_sequence.py --in seq.json --out seq.html
python scripts/render_spine.py --in spine.json --out spine.html
python scripts/render_explorer.py --in explorer.json --out explorer.html
python scripts/build_page.py --in page.tpl.html --out page.html

# 结构校验（0 error 才算过；harness 页面加 --harness）
python scripts/lint_atlas.py docs/atlas.html --harness

# 抽一篇做探针页，再截图看渲染
python scripts/probe_page.py docs/atlas.html --id fork --out-dir /tmp/probe
python scripts/shoot.py --page /tmp/probe/probe_fork.html --out /tmp/fork.png \
    --height 3000 --crop 60,780,1160,1330

# 画布路线
python scripts/verify_excalidraw.py <文件或目录> [--variant A|B|C]
```

所有脚本都零依赖（`shoot.py` 的裁切功能才需要 Pillow，没装会跳过裁切）。

## 设计取向

- 代码块底永远 `#282c34`，正文永远浅色，两者不混
- 强调色只有红 `#e03131`（关键/切点）与蓝 `#1971c2`（第二链路）
- 不用图例、色键、标题横幅；不给卡片加彩色边框分类
- 正文 14.5px / 行高 1.95；代码 12.6px / 行高 1.72
- 页面 `scroll-behavior:auto`（上万像素的页面用 smooth，点一下要滑三秒）

细节见 `SKILL.md` 与 `references/`。

## License

MIT
