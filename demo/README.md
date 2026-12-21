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

## 后续案例

- `demo/excalidraw-source-map/<案例名>/`：pi、opencode 等 harness 的图集后续按同样结构放进来。
