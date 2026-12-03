# excalidraw-source-map

> 把源码变成一张能顺着读完的图 —— Excalidraw 源码链路图技能。

属于 [450AIE/skills](https://github.com/450AIE/skills) 技能集。

## 这是什么

一个 Agent Skill：让 AI 在分析框架/库源码时，**先读懂再画图**——产出链路清单，再把代码摆成一张 Excalidraw 手绘链路图。

图的质量 90% 由分析决定。所以技能分两段：前半段是**怎么取证、怎么列链路、怎么判断切多细**，后半段才是配色与排版。跳过前半段，视觉再合规也只是把错误的链路画得更漂亮。

图里有三层，颜色只区分角色：

| 层 | 载体 | 颜色 |
|---|---|---|
| 证据层 | 深色代码卡（真实源码片段） | `#282C34` |
| 讲解层 | 手写编号批注 | `#E03131` |
| 关系层 | 细线箭头 + 起点空心圆 | `#E03131` |

读者沿着 ①②③… 的箭头走一遍，就等于把这条调用链读了一遍。

## 安装

```bash
npx skills add 450AIE/skills --skill excalidraw-source-map -g
```

或手动放进 agent 的 skills 目录（例如 `~/.claude/skills/`、`~/.workbuddy/skills/`）。

## 什么时候会触发

- “用白板/手绘风格讲讲 React 的 render 流程”
- “把这次 diff 算法的源码梳理成图”
- “画个源码链路图，代码要贴出来，别只画方块”

不适用：纯概念图、需要精确排版的 UML / 时序图、印刷级矢量交付。

**读完图还卡住怎么办**：不会自动加料。只有当你说"没看懂"、"给几个能跑的例子"、或同一个概念被追问第二次时，才会在图集页后面追加一个**专题**——不是更多理论，是几个能 `node` 跑出结果的完整示例，每个后面标注「哪一行生效、没有它会怎样」。规范见 `references/deep-dive.md`。

## 产物

```
<name>.excalidraw   源场景（可在 excalidraw.com 继续编辑）
<name>.png          导出的位图
```

必须两个都给 —— 只交 PNG 后续就只能重画。

## 目录结构

```
SKILL.md                      主文件（三层模型 / 8 步工作流 / 7 条红线 / 双重验收）
references/analysis-playbook.md  分析手册：取证切口、链路清单、节点粒度、详细度基准、分层拆图、复述测试
references/design-tokens.md   色值、字号、留白等具体数值
references/layout-patterns.md 排版、S 形走位、卡片数量、例外条件
references/scene-format.md    .excalidraw JSON 字段、图片挂载、双向绑定
references/variants.md        变体 A / B / C 的选择
references/pitfalls.md        交付前自查、常见错误对照
references/deep-dive.md       按需专题：七节骨架、可运行示例的写法、落地约束（读者卡住时才用）
scripts/verify_excalidraw.py  几何与样式校验器（独立运行，不依赖模型）
assets/chains-template.md     链路清单模板（画之前必须填）
assets/template-minimal.excalidraw  起手模板
assets/viewer.html            图集页模板（画布式缩放/平移，零依赖）
```

## 校验

```bash
python scripts/verify_excalidraw.py <文件或目录> \
  [--variant A|B|C] [--no-numbering] [--no-main-card] [--json] [--strict]
```

检查项：起点圆唯一性、锚点卡面积比、编号连续性、箭头颜色/粗糙度/线宽/绑定有效性/双向登记、批注样式与行数、文本尺寸完整性、批注压卡、箭头穿卡、色板合规、图片二进制完整性。

退出码非 0 即失败，按提示逐条修。

## 设计取向

- 代码卡无标题栏、无阴影、圆角 ≤2px
- 批注一律红色手写体，字号是代码的 1.4–1.6 倍
- 全图彩色像素 ≤5%，不用图例、色键、标题横幅
- 有且只有一个起点，编号沿路径单调递增

细节见 `SKILL.md` 与 `references/`。

## License

MIT
