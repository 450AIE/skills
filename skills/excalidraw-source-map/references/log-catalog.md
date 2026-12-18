# 日志类型目录（`div.logcat`）

3.8 日志章节**必须**包含「日志类型目录」交互区，展示所有落盘日志类型的数据结构；由
`scripts/render_log_catalog.py` 从 JSON 生成，效果固定为「左侧选类型、右侧看代码、变种用 Tab」。

## 必须有

- **全部落盘类型都列出来**，不能只贴一两个样例：
  - `session_message` 的所有消息类型（如 user / system / assistant / synthetic / skill / shell /
    compaction / idle / agent-switched / model-switched / location-switched）；
  - `session_part` 的所有回复分片类型（text / reasoning / tool 等）。
  同一张表、外层结构相同的类型归到同一个分组；左侧每一项写 `类型名` + 一句作用说明。
- **右侧说明 + 代码块**：代码块上方先用大白话说明这是什么、什么时候出现、转成什么
  （JSON 的 `explain` 字段，可为字符串，或 `{text, points, after}`；`points` 渲染成竖排有序列表，
  多项场景禁止写成一行顿号串）；代码块只标注重要字段，`id` / `session_id` / `seq`、
  `time` / `time_created` / `time_updated` 这类通用字段不必解释（时间字段可直接省略）。
- **专业名词先解释再使用**：`compaction`、本地摘要、供应商原生压缩（native）、`synthetic`、`session_part`
  等必须先在说明里用大白话讲清，再使用术语；禁止直接写「不可重放」这类未解释说法。
  可给变种加 `note`（显示在该变种代码块上方，如 compaction 三状态、tool 四状态）。
- **变种用 Tab**：同一个类型下字段有几套变种时，在右侧代码上方放 Tab 切换。
  例：compaction 的 `running` / `completed` / `failed`；tool 的 `streaming` / `running` / `completed` / `error`。
- **样式与交互**：
  - 整体高度以右侧代码块为准；左侧类型列表独立滚动（`.lc-side` 相对定位 + `.lc-side-inner` 绝对填满、`overflow-y:auto`）。
  - 右侧是深色 `pre.code` 代码块，长注释自然换行，不出现横向滚动。
  - 点击左侧类型切换右侧面板；点击 Tab 切换变种，默认显示第一项。
  - 不要写成静态堆叠的多个代码块，也不要横版布局。

## 代码字段与注释（全局规则）

以下四条不只用于日志类型目录，整个图集的所有结构代码块 / 示例代码都适用：

1. **每个字段独占一行**：禁止把多个字段塞在同一行（`"id": ..., "session_id": ...` 必须拆行）。
2. **解释性注释写在字段上一行**，与该字段同缩进；做什么、为什么、触发什么事件，一律写在上一行，禁止挂在代码行尾。
3. **代码行右侧的 `//` 只留给「值展示」，且只允许出现在变量 / 赋值行上**：允许枚举、取值范围、示例值，
   如 `const next = yield* advanceToStep()  // Ready / Complete / Moved / Reloaded`、
   `"status": "exited", // running / exited / timeout / killed`、
   `"reason": "auto", // auto 自动（超窗口）/ manual 手动`；语句行（`if` / 调用 / `publish` …）与字段含义 / 用途解释不得放右侧。
4. **不打比方**：写实际表名 / 字段名（消息队列、`session_inbox` 表），不写「收件箱」「账本」。
5. **多项内容用竖排有序列表**：场景、类型、条件、步骤达到 3 项就写成 `<ol>` 竖排列表，不要塞进一句话。
6. **专业名词先解释再使用，或者不用**：首次出现前用大白话说明；能直接说清楚就不用黑话。

## JSON 输入

```json
{
  "aria_label": "日志类型目录",
  "groups": [
    {
      "label": "session_message（11 种：同表同外壳，type 与 data 不同）",
      "types": [
        {
          "id": "compaction",
          "label": "compaction",
          "desc": "上下文压缩记录（3 种状态）",
          "explain": {
            "text": "上下文压缩记录：历史太长时把旧历史替换成更短的表示。",
            "points": ["本地摘要：opencode 自己调模型总结旧历史", "供应商原生压缩：由模型供应商自己生成替换窗口"],
            "after": "选区时只认最近一次 completed 的压缩。"
          },
          "variants": [
            {
              "id": "running",
              "label": "running 进行中",
              "code": "{\n  \"type\": \"compaction\",\n  \"data\": {\n    // 压缩开始：先写一行 running\n    \"status\": \"running\"\n  }\n}"
            }
          ]
        }
      ]
    }
  ]
}
```

- 一个类型只有一个变种时：`variants` 只放一项，`label` 留空，不渲染 Tab。
- 多个变种时：每项都要有 `label`；`id` 用于点击切换。
- `code` 是普通多行文本，按 `//` 渲染绿色注释。

## 生成与放置

```bash
python scripts/render_log_catalog.py --in ana/log_types.json --out ana/log_types.html
```

把生成的 `div.logcat` 整段放在 3.8 里（或用 `<!--@@inc:log_types.html@@-->` 引入）；上方配一句说明：
「磁盘上真正留档的是哪些表/类型、外层公共列是什么、左侧选类型右侧看结构、变种用 Tab 切换」。
`lint_atlas.py --harness` 会检查 3.8 必须有 `.logcat`（含 `.lc-item` / `.lc-pane`）。
