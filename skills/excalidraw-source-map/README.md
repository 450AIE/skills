# excalidraw-source-map

> 把源码讲成一份能顺着读下去的图集 —— 真实代码当证据，一句话当讲解，图当结构。

属于 [450AIE/skills](https://github.com/450AIE/skills) 技能集。

## 这是什么

一个 Agent Skill：让 AI 在分析框架/库源码时，**先读懂再产出**——先列链路清单，再把真实代码按 `文件:行号` 切成截图，配上结构视图、示意图和能跑的沙盒，组织成一页可按锚点跳转的 HTML 图集。

质量 90% 由分析决定。所以技能前半段是**怎么取证、怎么列链路、怎么判断切多细**，后半段才是组件与排版。跳过前半段，做得再精细也只是把错误的链路摆得更漂亮。

## 两条路线

| 路线 | 产物 | 用途 |
|---|---|---|
| **A · 图集页（默认）** | 一个 HTML：正文 + 源码截图 + 嵌套结构视图 + 内联 SVG + 沙盒 | 要讲清「怎么走 + 为什么」，读者会反复回来查 |
| **B · Excalidraw 画布** | `.excalidraw` + PNG/SVG | 明确要白板/手绘风，或只要一张全景图 |

## 三层披露

读者不是线性读完的。先扫全貌，卡住了才往下钻。同一件事写三遍，粒度不同：

| 层 | 写在哪 | 写什么 |
|---|---|---|
| **L0 全貌** | 篇首导语 + 一张图 | 由几段组成、入口出口、一句话结论（≤ 5 行字） |
| **L1 机制** | 每节开头 + 一张源码截图 | 这一步做什么、条件、下一跳（2–4 句 + 8–20 行代码） |
| **L2 内部** | 结构视图 / 沙盒 | 字段长什么样、边界在哪、哪一行生效 |

层间用**同一个名字**衔接：L0 图里的「④ 写回日志」= 第 4 节标题 = 截图里 `append()` 那一行。

## 六类组件

| 要表达 | 组件 | 规范 |
|---|---|---|
| 真实代码，行号可回查 | `.shot` + `pre.sx` | `source-shots.md` |
| 对象套对象、字段从哪来 | `.ns` 嵌套树 | `structure-views.md` |
| 分支 / 时序 / 区间 | 内联 SVG | `diagrams.md` |
| 能跑出结果的证明 | 代码 → 输出 → 生效点 | `sandbox.md` |
| 两方案对照 | `table.cmp` | `atlas.md` |
| 一句必须记住的话 | `.note` | `atlas.md` |

铁律：**截图只贴关键 8–20 行，每 2–3 行一条注释；行号由计数器生成，永不手写。**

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
SKILL.md                      主干：两条路线 / 三层模型 / 渐进式披露 / 9 步工作流 / 红线 / 三关验收
references/
  analysis-playbook.md        取证切口、链路清单、节点粒度、分层拆图、复述测试（必读）
  atlas.md                    图集页：骨架、章节形状、组件选择、长页面三个坑
  source-shots.md             源码截图：留什么删什么、注释怎么写、行号机制、高亮语义
  structure-views.md          嵌套数据结构：三层上限、字段取值域、事件序列
  diagrams.md                 内联 SVG：viewBox、字号、dominant-baseline、箭头、四类图套路
  sandbox.md                  沙盒：mini 实现、真实输出、生效点三条、选题递进
  deep-dive.md                按需专题：触发信号、6 节骨架、素材分工、验收
  design-tokens.md            画布路线的色值/字号/留白
  layout-patterns.md          画布路线：排布、走位、卡片数量
  scene-format.md             .excalidraw JSON 字段、图片挂载、双向绑定
  variants.md                 变体 A / B / C 的选择
  pitfalls.md                 交付前自查对照
scripts/
  slice_source.py             按 文件:行号 切片 → 直接产出 pre.sx（自动转义/着色/行号/gap）
  probe_page.py               从大页面抽出单篇 → 独立探针页（避免 #anchor 白屏）
  shoot.py                    无头截图 + 裁切（自动探测 Chrome/Edge）
  trim_sx.py                  把已有截图裁成「只留几行 + gap」，行号自动重算
  lint_atlas.py               结构校验：标签配对/死锚点/目录同步/编号漂移/Markdown 残留
  verify_excalidraw.py        画布路线的几何与样式校验
assets/
  atlas-skeleton.html         起手复制：完整页面 + 六类组件实例 + 全部 CSS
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

# 结构校验（0 error 才算过）
python scripts/lint_atlas.py docs/atlas.html

# 抽一篇做探针页，再截图看渲染
python scripts/probe_page.py docs/atlas.html --id fork --out-dir /tmp/probe
python scripts/shoot.py --page /tmp/probe/probe_fork.html --out /tmp/fork.png \
    --height 3000 --crop 60,780,1160,1330

# 画布路线
python scripts/verify_excalidraw.py <文件或目录> [--variant A|B|C]
```

五个脚本都零依赖（`shoot.py` 的裁切功能才需要 Pillow，没装会跳过裁切）。

## 设计取向

- 代码块底永远 `#282c34`，正文永远浅色，两者不混
- 强调色只有红 `#e03131`（关键/切点）与蓝 `#1971c2`（第二链路）
- 不用图例、色键、标题横幅；不给卡片加彩色边框分类
- 正文 14.5px / 行高 1.95；代码 12.6px / 行高 1.72
- 页面 `scroll-behavior:auto`（上万像素的页面用 smooth，点一下要滑三秒）

细节见 `SKILL.md` 与 `references/`。

## License

MIT
