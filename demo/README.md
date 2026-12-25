# demo · 各 skill 的真实产出案例

这里放**真正交付出来的成品**，不是模板也不是截图。每个子目录对应一个 skill 的一份完整案例，用来：

- 直接看效果（页面都是自包含的，双击就能开）；
- 对照 skill 的规范，看「各维度」「各类图」「源码卡」实际长什么样；
- 改 skill 之后回归：拿同一份案例比一比有没有退化。

目录按 `demo/<skill 名>/<案例名>/` 组织，新增案例只加目录，不动已有内容。
同一类分析对象（如 dsh、pi、opencode）各占一个目录，互不覆盖：`demo/excalidraw-source-map/<案例名>/`。

---

## excalidraw-source-map / dsh（DeepSeek Harness）

被分析的源码是 **deepseek-harness**（提交 `9e7a095`，dsh `0.3.0-rc.4`，2026-12-17）——一个「一切即插件」的 Cordis agent harness（TypeScript）。

产物是一份单页源码图集 + 一页运行时沙盘 + 完整的源码快照：

- **0 总览 + 13 个维度**：执行链路、数据结构、插件、工具和权限、沙箱、提示词、上下文压缩、fork、subagent、日志、并发资源锁、回退、事件时机。
- **296 处 `文件:行号` 链接**：全部可点击，回查 `src/dsh/` 里的源码快照。
- **两张主线 + 支线代码卡**（`.spine`，点带下划线的名字开页签）：主循环与各分支；以及单独的一张「压缩插件主流程」。
- **专题内容**：PTC（程序化工具调用）专节、压缩的「三个追问」与检查点示例、日志类型目录与转换沙盒、事件时机名录等。
- **运行时沙盘**：一条消息、一次工具调用、一次上下文压缩三个场景，共 32 步，左中右三栏同步展示。

### 文件

| 文件 | 说明 |
|---|---|
| `dsh-atlas.html` | 主图集（约 610 KB），样式与交互全部内联 |
| `dsh-runtime-sandbox.html` | 运行时沙盘，3 个场景 32 步（约 95 KB） |
| `src/dsh/` | 源码快照（1,243 个文件，约 12 MB）：`docs/`、`packages/`、`vendor/`、`snapshots/` 等 |

### 打开

本地直接双击 `dsh-atlas.html` 即可，但**必须保留同目录的 `dsh-runtime-sandbox.html` 和 `src/dsh/`**：正文里的源码链接和沙盘入口都指向它们。

**在 GitHub 上直接点 HTML 看到的是源码，不是页面**，这是正常的。想在线看，把本仓库开 GitHub Pages（Settings → Pages → Source 选 `main` / 根目录），然后访问：

```
https://450aie.github.io/skills/demo/excalidraw-source-map/dsh/dsh-atlas.html
```

也可以从 `demo/index.html` 这个入口页点进去。

### 再生成

主图集由 skill 的 `scripts/render_*.py`、`build_page.py`、`lint_atlas.py` 等生成，沙盘由 `build_scene.py` 生成；本案例的中间构建文件（`work/`）不在仓库里。要复现，按 `skills/excalidraw-source-map/SKILL.md` 的流程，从同一份 `deepseek-harness@9e7a095` 快照重新生成即可。

### 与 skill 的对应关系

| skill 规范 | 案例里的体现 |
|---|---|
| 各维度必答 | 13 个维度一一对应，细则在 `references/harness-lenses.md` |
| 一句话结论 + 图 + 源码 + 源码入口 | 每维开头都有，源码入口带行号 |
| 表层流程用 `.flw` 流程条 | 各节开头的阶段条 |
| 多角色 / 有先后用时序图 | 工具调用、fork、日志等章节的 `.seq` |
| 可折叠工具清单卡 | 第 4 维的 `.tinv` |
| 主线 + 支线代码卡可 Tab 切换 | 第 1 维的 `.spine`（主循环 + 压缩插件） |
| 提示词 / 压缩 / 日志专题 | 提示词中文译文、压缩三追问与检查点示例、日志类型目录 |
| 源码快照可回查 | `src/dsh/` + 296 处 `a.srclink` |

---

## excalidraw-source-map / pi（pi coding agent harness）

被分析的源码是 **earendil-works/pi**（提交 `b807b284b354aaff3b7a8b618d44007cc74d7a50`）——一个 TypeScript 编写的 coding agent harness，包含 agent loop、会话与压缩、插件扩展、subagent 示例和完整的会话日志系统。

产物是一份单页源码图集 + 一页运行时沙盘 + 源码快照：

- **0 总览 + 13 个维度**：执行链路、数据结构、插件、工具和权限、沙箱（含 Code Mode）、提示词、上下文压缩、fork、subagent、日志、并发资源锁、回退、事件时机。
- **177 处 `文件:行号` 链接**：全部可点击，回查 `src/pi/` 里的源码快照。
- **主线 + 支线代码卡**（`.spine`）：把 `runLoop` 外层/内层循环、`prepareNextTurn`、`prepareRequest`、工具执行等分支拆成可点开的页签；源码块注释统一写在对应行上方。
- **专题内容**：工具 schema 与 `tools` 字段分工、压缩「8 判断点表 + 三个常见问题 + 首次/再次压缩提示词」、`firstKeptEntryId` 连续压缩示意图、日志类型目录与转换沙盒、Code Mode 脚本与工具声明说明。
- **运行时沙盘**：一条消息、一次工具调用、一次上下文压缩三个场景，共 27 步，左中右三栏同步展示。

### 文件

| 文件 | 说明 |
|---|---|
| `pi-atlas.html` | 主图集（约 398 KB），样式与交互全部内联 |
| `pi-runtime-sandbox.html` | 运行时沙盘，3 个场景 27 步（约 84 KB） |
| `src/pi/` | 源码快照（345 个文件，约 3.9 MB）：`packages/agent`、`packages/coding-agent`（含 `docs/`、`examples/`） |

### 打开

本地直接双击 `pi-atlas.html` 即可，但**必须保留同目录的 `pi-runtime-sandbox.html` 和 `src/pi/`**：正文里的源码链接和沙盘入口都指向它们。

想在线看，可访问：

```
https://450aie.github.io/skills/demo/excalidraw-source-map/pi/pi-atlas.html
```

也可以从 `demo/index.html` 这个入口页点进去。

### 再生成

主图集与沙盘由 skill 的 `scripts/render_*.py`、`build_page.py`、`lint_atlas.py`、`build_scene.py` 等生成；本案例的中间构建文件不在仓库里。要复现，按 `skills/excalidraw-source-map/SKILL.md` 的流程，从同一份 `earendil-works/pi@b807b284` 快照重新生成即可。

### 与 skill 的对应关系

| skill 规范 | 案例里的体现 |
|---|---|
| 各维度必答 | 13 个维度一一对应，第 7 维压缩只用表层判断表与提示词译文 |
| 一句话结论 + 图 + 源码 + 源码入口 | 每维开头都有，源码入口带行号 |
| 表层流程用 `.flw` / 多角色时序用 `.seq` | 各节开头的阶段条、工具调用与事件时序图 |
| 主线 + 支线代码卡可 Tab 切换 | 第 1 维的 `.spine`（主循环 + 压缩、工具等支线） |
| 提示词 / 压缩 / 日志 / 沙盘专题 | 提示词译文、压缩判断表与 prompt、日志目录与转换沙盒、Code Mode 说明、运行时沙盘 |
| 源码快照可回查 | `src/pi/` + 177 处 `a.srclink` |

---

## excalidraw-source-map / opencode（opencode v2.5.1）

被分析的源码是 **opencode**（`opencode@v2.5.1` 的本地快照，无提交元数据）——一个基于 Effect 服务、事件日志与 SQLite 投影的 TypeScript agent harness。

产物是一份单页源码图集 + 一页运行时沙盘 + 完整的源码快照：

- **0 总览 + 13 个章节**：执行链路、数据结构、插件、工具和权限、沙箱、提示词、上下文压缩、fork、subagent、日志、并发锁、回退、事件时机。
- **160 处 `文件:行号` 链接**：全部可点击，回查 `src/opencode/` 里的源码快照。
- **专题内容**：`Plugin.Context` 真实结构块与 5 个联动示例、一次工具调用的 2 步前置检查 + 5 层规则判定 + 用户审批、提示词地图与本地日志投影链路、指令快照 12 节实际提示词、压缩 8 判断点表、事件名录表等。
- **运行时沙盘**：一条消息（8 步）、一次工具调用（10 步）、一次上下文压缩（8 步）三个场景共 26 步，左中右三栏同步展示。

### 文件

| 文件 | 说明 |
|---|---|
| `opencode-harness-atlas.html` | 主图集（约 560 KB），样式与交互全部内联 |
| `sandbox.html` | 运行时沙盘，3 个场景 26 步（约 91 KB） |
| `src/opencode/` | 源码快照（512 个文件，约 4 MB）：`packages/core`、`packages/schema`、`packages/server` 等 |

### 打开

本地直接双击 `opencode-harness-atlas.html` 即可，但**必须保留同目录的 `sandbox.html` 和 `src/opencode/`**：正文里的源码链接和沙盘入口都指向它们。

想在线看，可访问：

```
https://450aie.github.io/skills/demo/excalidraw-source-map/opencode/opencode-harness-atlas.html
```

也可以从 `demo/index.html` 这个入口页点进去。

### 再生成

主图集与沙盘由 skill 的 `scripts/render_*.py`、`build_page.py`、`lint_atlas.py`、`build_scene.py` 等生成；本案例的中间构建文件不在仓库里。要复现，按 `skills/excalidraw-source-map/SKILL.md` 的流程，从同一份 `opencode@v2.5.1` 快照重新生成即可。

### 与 skill 的对应关系

| skill 规范 | 案例里的体现 |
|---|---|
| 各维度必答 | 0 总览 + 13 个章节一一对应，每维先给一句话结论与源码入口 |
| 一句话结论 + 图 + 源码 + 源码入口 | 各节开头均有，源码入口带行号 |
| 表层流程用 `.flw` / 多角色时序用 `.seq` | 执行链路、工具权限、日志写入等处的流程条与时序图 |
| 可折叠工具清单卡 | 工具和权限章的 `.tinv`（分类 + 工具 + 个数 + 装配来源） |
| 插件章 / 提示词 / 压缩 / 日志专题 | `Plugin.Context` 与联动示例、提示词地图与日志投影、指令快照 12 节、压缩判断表、事件名录 |
| 源码快照可回查 | `src/opencode/` + 160 处 `a.srclink` |

---

## excalidraw-source-map / claude-code（Claude Code 2.1.337）

被分析的源码是 **Claude Code 2.1.337**（`@anthropic-ai/claude-code@2.1.337` 官方 Bun 单文件压缩包，展开出 4,233 个 JS 模块）。产物是一份单页源码图集 + 一页运行时沙盘 + 一张可交互执行链路白板：

- **0 总览 + 13 个维度**：执行链路、数据结构、插件、工具与权限、沙箱、提示词、上下文压缩、fork、subagent、日志、并发资源锁、回退、事件时机。
- **180 处源码索引链接**：全部可点击，回查 `src/claude-code/` 里的同名 TS 结构快照；2.1.337 的结论、数字与代码整理稿以展开后的 `chunk-*.js` 实际行为为准。
- **100+ 段源码整理稿**：代码块带 `chunk-*.js` 与模块内偏移，A / B 级证据分开标注。
- **可交互执行链路白板**：21 张真实源码卡，红线串成完整链路，可缩放、拖拽。
- **运行时沙盘**：按条件走一遍执行链路并观察出口。

### 文件

| 文件 | 说明 |
|---|---|
| `claude-code-atlas.html` | 主图集（约 545 KB），样式与脚本全部内联 |
| `claude-code-runtime-sandbox.html` | 运行时沙盘（约 83 KB） |
| `claude-code-trace.html` | 可交互执行链路白板（约 2 MB，21 张源码卡） |
| `src/claude-code/` | 52 个同名 TS 结构索引文件，供 `a.srclink` 的源码位置链接打开 |

### 打开

本地直接双击 `claude-code-atlas.html` 即可，但**必须保留同目录的 `claude-code-runtime-sandbox.html`、`claude-code-trace.html` 和 `src/claude-code/`**：正文里的源码链接和沙盘入口都指向它们。

想在线看，可访问：

```
https://450aie.github.io/skills/demo/excalidraw-source-map/claude-code/claude-code-atlas.html
```

也可以从 `demo/index.html` 这个入口页点进去。

### 再生成

主图集与沙盘由 skill 的 `scripts/render_*.py`、`build_scene.py`、`build_page.py`、`lint_atlas.py` 等生成；本案例的中间构建文件不在仓库里。要复现，按 `skills/excalidraw-source-map/SKILL.md` 的流程，从同一份 `@anthropic-ai/claude-code@2.1.337` 包重新展开生成即可。

### 与 skill 的对应关系

| skill 规范 | 案例里的体现 |
|---|---|
| 各维度必答 | 0 总览 + 13 个维度一一对应；3–13 覆盖插件、工具权限、沙箱、提示词、压缩、fork、subagent、日志、并发锁、回退与事件时机 |
| 一句话结论 + 图 + 源码 + 源码入口 | 各节开头给出结论、阶段条与源码入口 |
| 复杂机制配可交互图 | `claude-code-trace.html` 白板与 `claude-code-runtime-sandbox.html` 沙盘 |
| 源码可回查 | `src/claude-code/` + 180 处 `a.srclink`（同名 TS 结构索引） |
| 零第三方依赖 | 纯 HTML/CSS/JS 与内联 SVG |

---

## 后续案例

- `demo/excalidraw-source-map/<案例名>/`：其他 harness 的图集后续按同样结构放进来。
