# demo · 各 skill 的真实产出案例

这里放**真正交付出来的成品**，不是模板也不是截图。每个子目录对应一个 skill 的一份完整案例，用来：

- 直接看效果（页面都是自包含的，双击就能开）；
- 对照 skill 的规范，看「十维」「四类图」「源码卡」实际长什么样；
- 改 skill 之后回归：拿同一份案例比一比有没有退化。

目录按 `demo/<skill 名>/<案例名>/` 组织，新增案例只加目录，不动已有内容。

---

## excalidraw-source-map / deepseek-harness

被分析的源码是 **deepseek-harness**（一个 agent harness，TypeScript / cordis 插件体系），案例是一份单页源码图集：8 篇文章、约 70 个章节、9 张可缩放源码图、3 张内联时序图、130 多块带真实行号的源码卡。

### 覆盖的维度

| 区块 | 内容 |
|---|---|
| 0 全貌 | 一条消息的一生、三个特点、分层、一张总装图 |
| 1 整体执行链路 | 主线与支线、`preStep → step → tools.execute`、**一轮的 9 个出口**、模型「还在想」会不会被误判成结束、五家 harness 对照 |
| 2 数据结构 | 六个核心结构、字段解释、嵌套关系树 |
| 3.1 插件 | 怎么装、四类挂法、在循环里哪几个位置起作用 |
| 3.2 工具与权限 | 管线三阶段、审批层数、规则审批 vs 模型审批 |
| 3.3 沙箱 | 控制哪些工具和操作 |
| 3.4 提示词 | 35 个 section 怎么拼、缓存、工具注入、developer 消息 |
| 3.5 上下文压缩 | 阈值、选段、摘要输入、写回 |
| 3.6 fork | 切点、seed 三段、日志继承、前缀缓存收益 |
| 3.7 subagent | 同进程、8 个并发、模型与工具继承、深度、结果回传 |
| 3.8 日志 | 内存 log 是唯一读源、200ms 写盘、投影成 Message、崩溃恢复与闭合 |
| 3.9 快照回退 | 文件怎么回到某一轮 |
| 3.10 并发资源锁 | 两个 agent 同时改同一个文件；版本号由哪五个元数据拼成 |
| 专题 · 提示词全链路 | 从一句话到六段规则，四份真实 prompt |
| 专题 · fork / subagent / ctx.effect / 日志 | 各一组可视化源码互动图 + 时序图 |

### 文件

| 文件 | 说明 |
|---|---|
| `index.html` | 主页面，约 690 KB，样式、脚本、三张时序图的 SVG 全部内联 |
| `g30.svg` | 执行链路图（2520×5672） |
| `g31.svg` … `g38.svg` | 八个维度的源码图，共 91 张代码卡 / 82 条红箭头 |
| `09-trace.svg` | 一条消息的全局流程图 |
| `prompt-sandbox.html` | 提示词沙盒（能改输入看拼装结果） |
| `runtime-sandbox.html` | 运行时沙盒 |
| `aspect-graphs.json` | 各图尺寸与卡数记录，页面里的 `width/height` 与它对齐 |
| `scripts/` | 两张图的生成器快照，见下方说明 |

### 打开

本地直接双击 `index.html` 即可（没有外链、没有 CDN、没有 fetch）。图都能用滚轮缩放、按住拖动；每张图有「全屏」按钮，全屏后右上角有「退出全屏 ✕」，Esc 同样能退。

**在 GitHub 上直接点 `index.html` 看到的是源码，不是页面**，这是正常的。想在线看，把本仓库开 GitHub Pages（Settings → Pages → Source 选 `main` / 根目录），然后访问：

```
https://450aie.github.io/skills/demo/excalidraw-source-map/deepseek-harness/
```

也可以从 `demo/index.html` 这个入口页点进去。

### 再生成

页面和图都来自 deepseek-harness 仓库的 `docs/excalidraw/`。`scripts/` 里两个生成器是当时的快照：

- `gen_aspect_graphs.py`：产出 `g31.svg`–`g38.svg`，并更新 `aspect-graphs.json`；
- `gen_exec_chain.py`：产出 `g30.svg`，复用前者的着色与卡片函数。

两个脚本里的 `REPO` / `OUT` 写死了当时的本地路径，直接跑会失败；照着实现在新环境里改两行常量即可。**通用**的生成器（流程条 / 嵌套树 / 时序图）不在这个目录，在 `skills/excalidraw-source-map/scripts/render_*.py`。

### 与 skill 的对应关系

| skill 规范 | 案例里的体现 |
|---|---|
| 十维必答 | 3.1–3.10 一一对应，`references/harness-lenses.md` |
| 每个要点前有表层流程 | 各节开头的 `.flw` 阶段条 |
| 数据结构用嵌套树 | 第 2 节的 `.ns` 三层嵌套 |
| 多角色 + 有先后用时序图 | 3.6 / 3.7 / 3.8 与日志专题的内联 SVG |
| 大图可缩放全屏并可退出 | 12 个查看器（9 张源码图 + 3 张时序图） |
| 零第三方依赖 | 单文件 + 同目录 SVG，Python 标准库生成 |
