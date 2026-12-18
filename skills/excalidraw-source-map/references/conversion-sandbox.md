# 转换沙盒（`div.csb`）：日志 → 处理策略 → 最新消息结构

讲「重启后日志怎么恢复成模型上下文」「各类日志怎么转成模型消息」时，**必须**用这个三栏沙盒，
由 `scripts/render_conversion_sandbox.py` 从 JSON 生成；不要退回静态长文或大表格。

## 形态（固定，不要改布局）

- **顶部**：阶段标签（`阶段 1 / 2 · 日志 → 模型消息`、`阶段 2 / 2 · 消息后处理 → 最终请求`）、
  `← 上一步 / 第 k / N 步 / 下一步 →`、一排可点击进度条。
- **三栏**（`.csb-grid`，左 1.05fr / 中 1.05fr / 右 1.2fr，窄屏折成一列）：
  1. **左栏：当前日志流 / 模型消息**
     - 阶段 1 显示 `logs`：`seq`、日志 `type`、一句内容摘要、状态标签；
       已处理项显示去向（如 `→ #4 assistant + #5 tool`、`不进模型 []`），当前项高亮，未到项变淡。
     - 阶段 2 自动切换为 `messages`：`#1`、`role`、一句说明，高亮当前正在处理的消息。
  2. **中栏：当前处理策略**
     - 顶部小标签（`选窗 + 类型转换` / `工具结果拆分` / `过滤` / `排序` / `自动压缩检查` /
       `拼 system 与初始指令` / `插件钩子 + 清理临时字段` / `媒体检查与裁剪` / `最终请求` 等）；
     - `strategy` 渲染成**竖排有序列表**（`<ol>`），每条只讲本步做了什么、为什么。
  3. **右栏：当前最新处理后的数据结构**
     - 深色 `pre.code`，显示本步最新产出的模型消息结构或请求结构（JSON 风格）；
     - 只留关键字段；不要把整份源码贴进来。

## 内容要求

- **步骤 12–20 步**：阶段 1 覆盖选区起点 → 典型日志类型逐条转换（含 1 条被过滤为 `[]` 的类型）→
  同一日志拆出多条模型消息（如 assistant 后另起一条 `role:"tool"`）；阶段 2 覆盖排序展开、
  自动压缩检查、拼 `system` 与初始指令、插件钩子与清理临时字段、媒体替换、最终请求。
- **样例自洽**：`logs` 的每条去向、最终 `messages` 条数、每步高亮的 `logIdx` / `msgTargets`
  必须与 `steps` 一致；数据结构的字段名与源码 schema 一致。
- **不出现未解释术语**：先在页面正文或中栏策略里用大白话解释（如「原生压缩只对同一供应商、
  同一模型、同一账号有效」），不要直接丢「不可重放」「hosted」「providerExecuted」「flatMap」。
- **不贴源码卡**：右栏只放消息/请求数据结构；必要源码定位折叠放在整节末尾。

## JSON 输入

```json
{
  "aria_label": "日志转模型消息转换沙盒",
  "logs": [
    { "seq": "41", "type": "compaction", "brief": "completed 本地摘要压缩",
      "route": "→ #1 user", "routeCls": "done" },
    { "seq": "49", "type": "agent-switched", "brief": "代理从 plan 切到 build",
      "route": "不进模型 []", "routeCls": "none" }
  ],
  "messages": [
    { "n": "#1", "role": "user", "label": "conversation-checkpoint（seq 41）" }
  ],
  "steps": [
    {
      "phase": "log",
      "logIdx": 0,
      "logBadge": "可选：当前日志行状态标签（不写则用 route）",
      "kind": "选窗 + 类型转换",
      "title": "当前步标题",
      "strategy": ["策略要点 1", "策略要点 2"],
      "outLabel": "#1 · role:user",
      "outCode": "{ \"role\": \"user\", \"content\": [] }"
    },
    {
      "phase": "msg",
      "msgTargets": [0],
      "kind": "排序",
      "title": "当前步标题",
      "strategy": ["…"],
      "outLabel": "messages（N 条）",
      "outCode": "[ … ]"
    }
  ]
}
```

- `phase: "log"` 用 `logIdx` 指向当前日志；同一条日志可连续占多步（先出 assistant，再出 tool）。
- `phase: "msg"` 用 `msgTargets`（数组）高亮当前处理的消息；左栏自动切到 `messages`。
- `outCode` 可以是含 `<…>` 的字符串；生成器会自动把 `<` 转义进脚本，页面显示为真实的 `<`。

## 样式约束

- 容器 `.csb`：`border:1px solid var(--line); border-radius:12px; background:#fbfcfd`。
- 三栏 `.csb-col`：白底、1px 边框、圆角 9px；栏头 `.csb-ch` 浅灰底。
- 左侧列表 `.csb-list`：最大高度 430px 独立滚动；当前行 `.is-cur` 浅蓝底，过去 `.is-past`、未来 `.is-future` 变淡。
- 右栏代码 `.csb-code`：深色 `pre.code`，`white-space:pre-wrap`，最大高度 430px，长行自然换行。
- 进度条 `.csb-dot`：未做 `#dde4ea`、已做 `#a9c3d9`、当前 `#1d5580`。

## 生成与放置

```bash
python scripts/render_conversion_sandbox.py --in ana/conversion_sandbox.json --out ana/conversion_sandbox.html
```

在 3.8 里用 `<!--@@inc:conversion_sandbox.html@@-->` 引入（`ana/assemble_atlas.py` 支持多层 include）。
生成物自带样式、三栏结构与切换脚本，不需要再手写 `.csb` 的 CSS/JS。
