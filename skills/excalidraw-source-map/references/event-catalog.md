# 事件名录表：3.11 事件时机

> 3.11 只回答三件事：**有哪些事件 / 钩子、什么时候触发、能改还是只通知**。
> 产物是一张固定 3 列的 `table.evt-table`，用 `scripts/render_events.py` 从 JSON 生成，
> 不展示核心代码、不单独设「依据」列、触发时机必须说人话。

---

## 1. 固定形状（不要改）

| 列 | 写什么 | 硬约束 |
|---|---|---|
| 事件 / 钩子 | `<code>事件名</code>`（多个用 ` / ` 连接）+ 事件名下面附源码链接 | 源码依据用 `a.srclink` 放在**名称下面**，如 `session/execution.ts:84–91`；不单独设依据列 |
| 什么时候触发 | 用大白话写时间点 | 必须像「请求大模型前」「工具执行前」「工具执行后」「一轮对话开始时 / 结束时」这样一眼能懂；禁止内部步骤名 |
| 作用 | 只通知 / 能拦 / 能改什么 | 通知型写清「只通知 + 顺带写了什么」；钩子写清「前能改什么、后能改什么」 |

- **不展示核心代码或代码片段**（没有 `pre.evt-code`，没有「核心代码」列）。
- 顺序：先列 Bus 事件（只描述已经发生的事实），再列插件钩子（能改数据 / 能拦）；钩子行前缀写 `钩子 `。
- 每个事件 / 钩子必须在第一列名称下面带至少一条 `a.srclink` 源码链接（指向 `src/opencode/…` 快照文件）。

---

## 2. 触发时机：人话 vs 内部步骤名

| 写成这样（人话） | 不要写成这样（内部步骤名） |
|---|---|
| 一轮对话开始执行时 | 入口准入后，协调器开执行窗口 |
| 一轮对话正常跑完、准备收尾时 | 边界判空，结算归类成功 |
| 每一步开始、准备向大模型发请求时 | 每个 SessionStep.attempt 开流前 |
| 工具执行前（前置检查钩子跑完后） | 前置钩子之后、执行之前 |
| 工具执行完并返回结果后（成功或失败） | 工具执行器返回结果或失败后 |
| 大模型这一步输出结束时 / 这一步失败时 | 一步流式结算或失败 |
| 权限规则算完、弹出审批请求前 | 规则求值后、新建审批请求前 |
| 消息进入会话前 / 一轮对话即将结束返回空闲前 / 请求失败准备重试前 | 准入前、空闲返回前、重试前 |

`render_events.py` 和 `lint_atlas.py` 都会拦截一批内部步骤黑话（如「准入后」「边界判空」「开流前」
「流式结算」「中断结算」「规则求值后」「请求组装」「空闲返回前」等）。

---

## 3. JSON 字段

```json
{
  "rows": [
    {
      "prefix": "",
      "names": ["session.tool.called"],
      "basis": [
        {
          "href": "src/opencode/packages/core/src/session/runner/publish-stream-event.ts",
          "text": "session/runner/publish-stream-event.ts:524"
        }
      ],
      "timing": "工具执行前（前置检查钩子跑完后）",
      "effect": "只通知；本地工具等它落库才开跑"
    },
    {
      "prefix": "钩子 ",
      "names": ["tool.execute.before", "after"],
      "basis": [
        {"href": "src/opencode/packages/core/src/tool.ts", "text": "tool.ts:259–260, 298"}
      ],
      "timing": "工具执行前 / 工具执行完后",
      "effect": "前：能改入参、改名、<b>能拦</b>；后：能改结果"
    }
  ]
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `rows` | 是 | 事件 / 钩子行数组，至少 1 行；按「先 Bus 事件、后插件钩子」排序 |
| `rows[].prefix` | 否 | 只能是空串或 `"钩子 "`（钩子行用它，渲染在事件名前） |
| `rows[].names` | 是 | 事件名 / 钩子名数组，多个用 ` / ` 连接；只允许标识符与 `.` `*` `-`，不带 HTML 或空格 |
| `rows[].basis` | 是 | 名称下面的源码依据，至少 1 个链接对象；可混排纯文字说明，如 `{"text": "；投影在"}` |
| `rows[].basis[].href` | 链接对象必填 | 以 `src/opencode/` 开头的快照相对路径 |
| `rows[].basis[].text` | 是 | 链接文字写成 `文件:行号`；纯文字项里禁止出现裸 `文件:行号` |
| `rows[].timing` | 是 | 什么时候触发，纯文字、必须说人话；不要写 HTML |
| `rows[].effect` | 是 | 作用；只允许 `<b>` / `<code>` 行内标签，不放核心代码 |

---

## 4. 脚本用法

```bash
python scripts/render_events.py --in events.json --out events.html
python scripts/render_events.py --in events.json --check     # 只校验，不写文件
```

模板里不要手写 `table.evt-table`，放一条 include 即可：

```html
<!--@@inc:events.html@@-->
```

脚本校验项：

1. `rows` 非空，每行 `names` 合法、`timing` / `effect` / `basis` 齐全；
2. 触发时机不得出现内部步骤黑话；
3. 每行 `basis` 至少一条 `src/opencode/…` 源码链接，链接文字自带 `文件:行号`；
4. `effect` 只允许 `<b>` / `<code>`，不得出现核心代码样式 / `evt-code`；
5. 输出固定 3 列表格，源码链接渲染在事件名下面。

`lint_atlas.py --harness` 再兜底：`event-catalog` 查表缺失，`event-plain` 查核心代码 / 单独依据列 /
名称下缺源码链接 / 触发时机写成内部步骤名，`src-ref` 查全页未链接的文件行引用。
