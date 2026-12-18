# 3.8 日志章节标准：从分析链路到全部 UI 组件

> 这是 3.8「日志」维度的总编排规范。写 3.8 前先读本文件。
> 结论：日志章节不是一堆散装代码块，而是**固定六段顺序 + 五个专用 UI 组件**；
> 每个组件都有生成脚本与 JSON 数据，禁止在正文里手写一份样式/脚本的拷贝。

当前完整样板：`opencode-harness-atlas.html` 的 3.8 节（open / 恢复逻辑 / 转换沙盒）。

---

## 一、固定章节顺序（不要打乱）

| 顺序 | 内容 | 形式 | 生成方式 |
| --- | --- | --- | --- |
| 0 | 源码入口 `p.src-entry` | 文字 + 相对路径:行号 | 手写，按通用规则 |
| 1 | **一、日志组成部分** | `h4.mini` + 一段短文 | 手写 |
| 2 | **二、同步还是异步写日志** | `h4.mini` + 一句话结论 + 同步/异步时机竖排列表 | 手写 |
| 3 | 日志写入竖向时序图 | `figure.dia.logtl`（`.logtl`） | `scripts/render_log_timeline.py` |
| 4 | 事件表真实样例行（可选） | 真实 JSON 一行 + 字段说明 | 手写 |
| 5 | 全部落盘日志类型 | `.logcat` 交互目录 | `scripts/render_log_catalog.py` |
| 6 | 写入时机源码卡 | 三段真实源码拼在一张卡 | 按源码卡规范手写 |
| 7 | **重启之后：日志怎么选、怎么转成模型消息** | 子章：导语 + 三段 UI + 折叠源码定位 | 见下 |
| 7.1 | ① 选区窗口 | `.lgw` | `scripts/render_log_window.py` |
| 7.2 | ② 转换总览 | `.lmap` | `scripts/render_log_conversion_map.py` |
| 7.3 | ③ 转换沙盒 | `.csb` | `scripts/render_conversion_sandbox.py` |
| 8 | 崩溃后怎么恢复（若与 7 不同，补一段简述） | 文字 | 手写 |

### 2 的写法：先组成，再同步/异步

- **一、日志组成部分**：只回答「日志由哪几层组成、各起什么作用」。
  比如很多 harness 是 `SQLite + JSONL`：SQLite 存状态与索引，JSONL 是一行一条 JSON 的追加写事件文件；
  本项目只有 SQLite 一层、没有 JSONL，要**明确写出“没有哪一层”**并说明为什么（如所有状态与投影都在 SQLite）。
  一两段就够，不展开表结构（表结构在日志类型目录里）。
- **二、同步还是异步写日志**：标题后第一句必须直接交代「同步、异步还是混合」；接着分两块写清楚：
  - 同步：哪些事实在发生当下同步写库、调用方是否等事务提交；
  - 异步：哪些只是内存广播 / 不落库、每 100ms 批量、后台补发等。
  同步/异步各自的项目用竖排列表，禁止用顿号串成一句话。
- 下面立刻接 `.logtl` 竖向时序图（见第三节），让读者顺着一轮生命周期看每条箭头是同步还是异步。

### 5 的写法：日志类型目录 `.logcat`

- 左侧是**全部落盘类型**（如 `session_message` 11 种 + `session_part` 3 种），每项带一句作用；
- 右侧代码块**上方**先给通俗说明 `explain`：这是什么、什么时候出现、转成什么；
  多项场景用 `points` 渲染成竖排有序列表；有字段变种的再加 `note`（如 compaction 三状态、tool 四状态）；
- 代码块里**每个字段独占一行**，解释性注释写在字段上一行（同缩进），禁止挂在代码行尾；行尾 `//` 只允许变量 / 赋值行写值枚举 / 范围 / 示例值；
- 整体高度以右侧代码高度为准，左侧类型列表独立滚动；
- 规范见 `references/log-catalog.md`。

---

## 二、分析链路：这些内容怎么从源码得到

按下面顺序取证，每步都要有 `文件:行号` 证据，再填进 JSON/正文：

1. **日志由什么组成**
   - 看数据库 schema / migration / 文件写入点 / 配置：确认有没有 SQLite、有没有 JSONL 或缺席；
   - 若没有 JSONL：说明它通常是什么、这里为什么不需要；不要编造字段。
2. **同步还是异步**
   - 搜事件定义里的 `durable` / `ephemeral` 标记、事件发布入口、projector 写入方法；
   - 搜流式增量的批量定时（如 100ms 广播）、后台用量更新、flush 逻辑；
   - 分成「同步写库」与「异步广播/不落库」两类，记录触发时机与事件名；
   - 没有源码确定的地方标「未包含源码 / 待确认」，不要猜。
3. **日志写入竖向时序图 `.logtl`**
   - 节点按一轮生命周期排：收消息 → 轮开始 → 领消息 → 步开始 → 流式输出 → 工具调用 → 步结束 → 轮结束；
   - 节点间向下箭头左侧用暖色标同步写库、蓝色标异步广播（只广播、不写库）；
   - 用 `render_log_timeline.py` + `ana/log_timeline.json` 生成，不要把源码调用链画成时序图；
   - 规范见 `references/log-timeline.md`。
4. **全部落盘类型**
   - 从 schema 的 message 联合类型、part 联合类型、表定义枚举全部 `type`；不能只挑两三个；
   - 每个类型记录：作用、字段、字段的四种变种（如 status）、出现场景、转成什么；
   - 场景等多项内容写成 JSON `explain.points`，不要写成一句话顿号串；
   - 生成 `ana/log_types.json` → `ana/log_types.html`。
5. **写入时机源码卡**
   - 从 loop 里找事件发布 + 投影写入 + 顺序锁三段代表源码，合成一张 18–30 行的源码卡；
   - 行号与仓库一致，注释解释「为什么走这条」。
6. **重启恢复：选哪些日志 `.lgw`**
   - 看历史加载器：压缩边界查找（completed vs running/failed）、读取起点（`seq >= compaction.seq`）、
     分片拼回（`session_part` 按 `ordinal`）、媒体回读、用不了的原生压缩回退、在线重建最近文本、旧系统项过滤；
   - 把三种选区情况做成场景切换：无压缩 / 有摘要压缩 / 原生压缩换模型后用不了回退；
   - 场景之前先解释 compaction 三状态、本地摘要（summary + metadata.keepID）与供应商原生压缩（native + native.messages）；
   - 生成 `ana/log_window.json` → `ana/log_window.html`。
7. **重启恢复：每种日志转成什么 `.lmap`**
   - 读消息类型转换函数（如 `toLLMMessages`）：逐类型记录条件、输出结构（role + content）、作用；
   - 按目标模型消息分组：`role:"user"` / `role:"assistant"`（含本地工具结果 `role:"tool"`）/ `role:"system"` / `不进模型 []`；
   - 先写读图说明（`role` / `content` / `tool-call` / `tool-result` / `reasoning` / `conversation-checkpoint`）；
   - 用 2×2 卡片 + 卡片内竖排有序列表，点击高亮并显示规则；不要退回五行密集大表格；
   - 另列不转换成模型消息的库表 / 记录（状态表、队列、原始事件表、发号表、快照、运行日志）；
   - 生成 `ana/log_conversion_map.json` → `ana/log_conversion_map.html`。
8. **重启恢复：转换沙盒 `.csb`**
   - 读「选区 → 转换 → 排序展开 → 请求前处理」全链路：排序规则、自动压缩检查、拼 system 与初始指令、
     插件钩子与清理临时字段、媒体能力检查与替换、最终 `{system, messages, tools}` 请求；
   - 造一份 8–10 条样例日志和 8–10 条最终模型消息，覆盖典型类型与 1 条转成 `[]` 的过滤类型；
   - 生成 12–20 步沙盒：阶段 1 左栏显示源日志、阶段 2 自动切为模型消息列表；中栏为竖排有序策略列表；右栏为最新数据结构；
   - 生成 `ana/conversion_sandbox.json` → `ana/conversion_sandbox.html`；
   - 规范见 `references/conversion-sandbox.md`。
9. **术语与文字检查**
   - 通读本章，确认每个专业名词在首次出现前已用大白话解释，或直接改成通俗说法；
   - 禁止直接出现「不可重放」「hosted」「providerExecuted」「flatMap」等未解释词；
   - 3 项及以上的并列内容全部拆成竖排有序列表；
   - 不打比方（写消息队列、`session_inbox` 表，不写收件箱/账本）。

---

## 三、五个专用 UI 组件与脚本

| 组件 | 用途 | 生成器 | 数据文件 | 规范 |
| --- | --- | --- | --- | --- |
| `.logtl` 竖向日志时序图 | 一轮生命周期中同步/异步写日志的位置 | `scripts/render_log_timeline.py` | `ana/log_timeline.json` | `log-timeline.md` |
| `.logcat` 日志类型目录 | 全部落盘类型的字段结构与通俗说明 | `scripts/render_log_catalog.py` | `ana/log_types.json` | `log-catalog.md` |
| `.lgw` 选区窗口 | 三种选区场景切换 + 分段条 + 规则卡 | `scripts/render_log_window.py` | `ana/log_window.json` | 本文件 |
| `.lmap` 转换总览 | 2×2 目标消息卡片 + 竖排有序日志清单 + 规则栏 | `scripts/render_log_conversion_map.py` | `ana/log_conversion_map.json` | 本文件 |
| `.csb` 转换沙盒 | 左日志/模型消息、中策略、右最新结构的三栏交互 | `scripts/render_conversion_sandbox.py` | `ana/conversion_sandbox.json` | `conversion-sandbox.md` |

### 生成命令

```bash
python scripts/render_log_timeline.py --in ana/log_timeline.json --out ana/log_timeline.html
python scripts/render_log_catalog.py --in ana/log_types.json --out ana/log_types.html
python scripts/render_log_window.py --in ana/log_window.json --out ana/log_window.html
python scripts/render_log_conversion_map.py --in ana/log_conversion_map.json --out ana/log_conversion_map.html
python scripts/render_conversion_sandbox.py --in ana/conversion_sandbox.json --out ana/conversion_sandbox.html
```

### 页面拼装

- 3.8 正文只保留固定顺序的标题、两段说明、`.rc` / `.rc-stage` 骨架、非消息库表条、折叠源码定位；
- 各 UI 用 `<!--@@inc:xxx.html@@-->` 引入生成片段；
- `ana/assemble_atlas.py` 需支持多层 include（当前实现循环展开最多 3 层），
  这样 `atlas.tpl.html → recovery_funnel.html → log_window.html / log_conversion_map.html / conversion_sandbox.html` 一次装配完成。

### 选区窗口 `.lgw` 数据要点

- `note_html`：先区分 compaction 三状态（running 进行中 / completed 已完成 / failed 失败）与两种 completed 实现
  （本地摘要 summary + metadata.keepID；供应商原生压缩 native + native.messages），先讲清楚再使用术语；
- `scenarios`：至少 3 个——无压缩 / 有摘要压缩 / 原生压缩换模型后用不了回退；
- `segments`：每个场景可见的分段，`tone` 取 `old`（被遮蔽，删除线）/ `start`（起点，暖色）/ `read`（读取，浅蓝）/ `drop`（丢弃，虚线）；
- `notes`：如 keepID 重建最近文本说明；`captions`：每个场景一句结论；
- `rules`：4–6 张规则卡（找边界 / 定起点 / 拼分片 / 用不了回退 / 在线重建最近文本 / 过滤旧系统项），每张标题 + 短句。

### 转换总览 `.lmap` 数据要点

- `guide_html`：读图说明，解释 `role` / `content` / `tool-call` / `tool-result` / `reasoning` / `conversation-checkpoint`；
- `cards`：2×2 布局（`tone` 取 `user` / `asst` / `sys` / `none`）；
  - `role_html`、`sub`、`out_html`（输出结构一行，`<` 写成 `&lt;`）；
  - `items`：`{name, hint, rule}`，渲染成竖排有序列表（序号 / 名称 / 一句去向）；
  - `subbox`：可选，用于卡片内嵌套第二个目标角色（如 assistant 卡片里的 `role:"tool"` 本地工具结果）；
- 点击任意条目高亮所属卡片并在底部规则栏显示 `rule`；
- 卡片等高、条目列宽固定，不使用会乱换行的小标签；底部另列非消息库表条。

---

## 四、完成判据（逐条检查）

- [ ] 3.8 一、二两节标题明显分开（`h4.mini`：“一、日志组成部分”“二、同步还是异步写日志”）。
- [ ] 日志组成部分说清 SQLite / JSONL 各是什么、起什么作用、本仓库没有的层明确说没有。
- [ ] 同步/异步写在最前面，且同步项与异步项分别竖排列出；后面紧接竖向 `.logtl` 图（位置在左、不放在右侧）。
- [ ] `.logcat` 覆盖全部落盘类型，每类型有通俗 `explain`、多项场景竖排有序列表、变种 Tab、每字段一行。
- [ ] 写入时机源码卡存在，三段真实源码行号正确。
- [ ] 重启恢复子章有①选区 `.lgw`、②转换总览 `.lmap`、③转换沙盒 `.csb` 三段，全部由脚本生成，没有手写重复 CSS/JS。
- [ ] `.lmap` 是 2×2 卡片 + 有序列表，点击有规则高亮；不使用密集大表格。
- [ ] `.csb` 12–20 步，阶段 2 左栏自动从日志切为模型消息，右栏树结构字段与源码 schema 一致。
- [ ] 术语首次出现前已解释（如 compaction / native / synthetic / session_part / keepID / role）；
      没有「不可重放」「hosted」「providerExecuted」「flatMap」等未解释词；没有顿号长串枚举、没有比方。
- [ ] 运行 `lint_atlas.py --harness` 通过（日志相关 error 为 0），并截图检查交互与窄屏没有溢出。

---

## 五、常见坑

- 把日志类型写成静态堆叠或只贴两三条样例：必须由 `render_log_catalog.py` 生成完整 `.logcat`。
- 把同步/异步写在后面或只写「混合」不列时机：必须开头结论 + 两类竖排列表。
- 把竖向 `.logtl` 图写成横向 `.seq` 或源码调用链：必须中间动作框向下箭头、左侧同步/异步标注。
- 把转换关系写回五列密集表格：必须 `.lmap` 2×2 卡片 + 竖排有序日志列表。
- 自己手写 `.lgw` / `.lmap` / `.csb` 的 CSS/JS 拷贝：必须改 JSON 并调用对应生成脚本。
- 沙盒阶段 2 左栏仍显示日志或直接换成最终 JSON 列表：左栏应切换为「已截取出的模型消息」并高亮当前消息。
- 术语未解释或场景/步骤用顿号串成一句：违反全局文字规则，先解释再使用，多项内容用竖排有序列表。
- 生成片段后忘记在 `ana/assemble_atlas.py` 支持嵌套 include，导致页面出现 `<!--@@inc:...@@-->` 原文。
