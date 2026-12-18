# 3.1 插件章：能力表、真实接口结构块与联动示例

> 3.1 只回答四件事：**插件长什么样、能往宿主里加什么、插件和宿主靠什么接口联动、在循环哪几个点生效**。
> 固定编排按本文件走；能力表、接口结构块、手写示例代码块分别用
> `scripts/render_plugin_caps.py`、`scripts/render_fields_block.py`、`scripts/render_code_block.py` 生成，不手拼 HTML。

---

## 1. 固定编排（按顺序，不要改）

| 顺序 | 块 | 写什么 | 生成方式 / 约束 |
|---|---|---|---|
| 1 | 源码入口 `.src-entry` | 1–5 条「符号 — 路径:行号」：激活、宿主组装、钩子登记、真实插件 | 手写；行号必须能回查 |
| 2 | 一句话结论 + 生命周期 `.flw` 流程条 | 插件不能接管主循环，只能从两处扩展：宿主传入的真实上下文对象 + 循环固定位置的钩子；点明哪些钩子能改请求内容、哪个钩子是唯一能拦工具执行的 | `.flw` 用 `render_flow.py`；结论用大白话 |
| 3 | **能力表**「插件能加什么：注册表、`/指令`、界面入口」 | 固定 3 列：**能加什么**（名称下面附源码链接）/ **怎么加** / **效果与边界**；每行至少一条源码链接 | 用 `render_plugin_caps.py` 生成；**不单独设依据列** |
| 4 | **真实接口结构块**「插件和宿主靠什么联动：`<真实类型>` 真实结构」 | 说明入参名（如 `ctx`）与真实类型（如 `Plugin.Context`）、宿主怎样按插件 ID 组装字段、作用域与卸载；结构块按源码顺序列全顶层字段，**每个字段上方一行中文注释** | 用 `render_fields_block.py` 生成；**禁止拿自己编的 `ctx = { ... }` 当接口结构** |
| 5 | **分组联动示例**（有序列表 `<ol>`） | 按用途分组（通常 5 组：会话与执行 / 注册表编辑 / 事件与数据 / 权限 / 界面交互），每组一段最短示例代码 + 1 句说明 + 边界链接；写清 `yield*` 的运行上下文；做不到的能力明确说「没有某接口，因此做不出来」并给依据链接 | 有序列表手写；代码块用 `render_code_block.py` 生成（高亮 + 2 空格缩进）；至少 3 组 |
| 6 | 真实插件源码卡 + 钩子登记 / 触发源码卡 | 按 `source-shots.md` 切真实源码：默认导出只给标识与效果函数、钩子登记与触发位置 | `slice_source.py` 生成 `.shot` / `pre.sx` |
| 7 | **钩子权限表** | 固定 3 列：**钩子 / 调用** / **落在循环哪一步（文件:行号）** / **能改什么（改写 / 拦截 / 只通知）**；每行给出 `a.srclink` 源码链接与循环位置；唯一能拦截工具执行的钩子标 `<b>唯一能拦截</b>` | 手写 `table.cmp.wide`；不得只写阶段名 |
| 8 | 一句话记法 + 卸载规则 `.note` | 钩子决定流程哪一步插手，注册表决定能加什么，真实上下文对象决定能调用哪些接口；卸载按插件标识做前缀 diff | 手写 `.note` |

- 能力表第一列的名称可以是纯文字，也可以带 `<code>` / `<b>`；源码链接必须写在名称下面（`span.evt-src`），不要放到表格最后一列。
- 结构块标题必须是 harness 真实类型。例如 opencode 是 `Plugin.Context`，入参名 `ctx`；字段按 `plugin/host.ts` 源码顺序列出，并写清哪些是公共字段、哪些按插件 ID 附加（`event`、`storage`）。
- 示例里的 `yield*` 必须交代运行上下文（例如写在插件 `effect` 的 `Effect.gen(function* () { ... })` 里），否则读者会以为插件效果函数可以直接写 `yield*`。
- 分组示例要写「做不到的边界」：核对真实接口后，如果某个常见能力（如复制旧会话的 `/fork`）没有对应方法，明确写「没有该接口，因此做不出来」并附源码链接。

### 固定 HTML 外壳

能力表由脚本直接产出 `<table class="cmp wide">…</table>`，模板里放 `<!--@@inc:plugin_caps.html@@-->`（或把脚本输出直接贴进来）。

结构块外壳：

```html
<h4 class="mini" id="a31-ctx">插件和宿主靠什么联动：Plugin.Context 真实结构</h4>
<p>插件效果函数收到的参数叫 <code>ctx</code>，类型是 <code>Plugin.Context</code>（<a class="srclink" href="src/opencode/packages/core/src/plugin/host.ts">plugin/host.ts:157–161</a>）。宿主加载每个插件时，先放好公共字段，再按插件 ID 补上 <code>event</code> 和 <code>storage</code>（<a class="srclink" href="src/opencode/packages/core/src/plugin/host.ts">plugin/host.ts:705–726</a>）；插件在独立作用域里运行，卸载或重载时关闭这个作用域（<a class="srclink" href="src/opencode/packages/core/src/plugin.ts">plugin.ts:62–95</a>）。顶层字段固定为下面这些键：</p>
<div class="cap">Plugin.Context 顶层字段（按 plugin/host.ts 源码顺序；前 N 个来自 baseContext，其余按插件 ID 单独附加）<span class="role"><a class="srclink" href="src/opencode/packages/core/src/plugin/host.ts">plugin/host.ts:157–161, 705–726</a></span></div>
<!--@@inc:plugin_ctx.html@@-->
```

分组示例外壳：

```html
<p>下面按用途分组，每组给一个最短的联动例子；例子里的 <code>yield*</code> 都写在插件 <code>effect</code> 的 <code>Effect.gen(function* () { ... })</code> 里。</p>
<ol>
  <li>
    <b>会话与执行</b>：用 <code>session</code> 操作会话，<code>agent</code>、<code>model</code>、<code>provider</code> 分别读取代理、模型和供应商信息。例如 <code>/side</code> 可以临时开会话、发消息、等结束、删会话：
<!--@@inc:plugin_example_session.html@@-->
    这份 <code>ctx.session</code> 接口里没有 <code>fork</code> 或复制旧会话的方法，所以原生等价的 <code>/fork</code> 做不出来（<a class="srclink" href="src/opencode/packages/core/src/plugin/host.ts">plugin/host.ts:609–653</a>）。
  </li>
  <li>
    <b>注册表编辑</b>：……
  </li>
</ol>
```

钩子权限表外壳：

```html
<table class="cmp wide">
  <thead><tr><th>钩子 / 调用</th><th>落在循环哪一步（文件:行号）</th><th>能改什么（改写 / 拦截 / 只通知）</th></tr></thead>
  <tbody>
    <tr><td><code>tool.execute.before</code></td><td>工具执行前，<code><a class="srclink" href="src/opencode/packages/core/src/tool.ts">tool.ts:259–260</a></code></td><td>能改写入参、改名；<b>唯一能拦截</b>（抛 <code>Tool.Error</code>）</td></tr>
  </tbody>
</table>
```

---

## 2. 能力表：`render_plugin_caps.py`

输入 JSON：

```json
{
  "rows": [
    {
      "name": "新工具（<code>tool</code>）",
      "basis": [
        {"href": "src/opencode/packages/core/src/tool.ts", "text": "tool.ts:72–86"},
        {"href": "src/opencode/packages/core/src/plugin/host.ts", "text": "plugin/host.ts:544–549"}
      ],
      "how": [
        "<code>ctx.tool.transform(editor =&gt; ...)</code> 进入工具表编辑器",
        "<code>editor.add</code> 新增工具"
      ],
      "effect": "插件激活时通过编辑器接口改宿主注册表，不直接改内部数据；新增工具进入工具表后，模型可以正常调用"
    }
  ]
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `rows` | 是 | 能力行数组，至少 1 行 |
| `rows[].name` | 是 | 第一列名称，允许 `<code>` / `<b>` |
| `rows[].basis` | 是 | 名称下面的源码链接数组，至少 1 条；渲染时用 ` · ` 连接；每项含 `href`（`src/opencode/…`）与 `text`（`文件:行号`） |
| `rows[].how` | 是 | 怎么加；字符串渲染为一段话，字符串数组渲染为 `<ol>` |
| `rows[].effect` | 是 | 效果与边界；字符串或字符串数组（数组渲染为 `<ol>`） |

校验项：

1. `rows` 非空；每行 `name`、`basis`、`how`、`effect` 齐全；
2. `basis` 每条链接都有 `href` 与 `text`，`href` 指向 `src/opencode/…`，`text` 写成 `文件:行号`；
3. `name` / `how` / `effect` 只允许 `<code>` / `<b>` 行内标签，禁止 `<pre>` 等块级标签；
4. `how` / `effect` 正文里不允许出现裸 `文件:行号`；
5. 输出固定 3 列：`能加什么 | 怎么加 | 效果与边界`，源码链接固定渲染在第一列名称下面（`span.evt-src`）。

用法：

```bash
python scripts/render_plugin_caps.py --in plugin_caps.json --out plugin_caps.html
python scripts/render_plugin_caps.py --in plugin_caps.json --check
```

---

## 3. 真实接口结构块：`render_fields_block.py`

输入 JSON：

```json
{
  "title": "Plugin.Context",
  "fields": [
    {"name": "app", "comment": "应用服务实例"},
    {"name": "location", "comment": "当前项目位置：目录、工作区与项目信息"}
  ]
}
```

输出固定：

```html
<pre class="code"><span class="k">Plugin.Context</span> {
  <span class="c">// 应用服务实例</span>
  <span class="p">app</span>
  <span class="c">// 当前项目位置：目录、工作区与项目信息</span>
  <span class="p">location</span>
}</pre>
```

校验项：

1. `title` 是真实类型名（标识符与 `.`），不带 HTML；
2. `fields` 非空、字段名是合法标识符且不重复；
3. 每个字段必须有 `comment`：单行、中文、纯文字，写清含义 / 用途；
4. 注释固定放在字段上一行（同缩进），不用行尾注释；
5. 字段名用 `.p` 高亮，类型名用 `.k` 高亮，注释用 `.c` 高亮。

用法：

```bash
python scripts/render_fields_block.py --in fields.json --out fields.html
python scripts/render_fields_block.py --in fields.json --check
```

---

## 4. 手写代码块：`render_code_block.py`

用于结构字段块以外的**手写短示例 / JSON 样例 / 拼合代码**；真实源码切片继续用 `slice_source.py`。

输入 JSON（单块）：

```json
{
  "lang": "ts",
  "code": "const side = yield* ctx.session.create({ title: \"side\" })\nyield* ctx.session.wait({ sessionID: side.id })"
}
```

多块用 `{"blocks": [{"lang": "ts", "code": "..."}, ...]}`。`lang` 支持 `ts`（含 `js` / `typescript` / `javascript` 别名）与 `json`。

高亮规则：`.k` 关键字、`.s` 字符串、`.c` 注释、`.n` 数字、`.f` 函数 / 方法调用、`.p` 属性名 / JSON 键。只做词法着色，**不重排代码、不改原缩进**；HTML 特殊字符自动转义。

校验项：

1. `lang` 只允许 `ts` / `js` / `json`；
2. 禁止 Tab（缩进统一用 2 空格层级）、禁止行尾空白、非空行缩进必须是 2 的倍数；
3. 单行不得超过 100 字符：长行按层级拆行，避免右侧溢出；
4. 输出固定 `<pre class="code">…</pre>`，不允许纯文本无高亮代码块。

用法：

```bash
python scripts/render_code_block.py --in code.json --out code.html
python scripts/render_code_block.py --in code.json --check
```

---

## 5. 反例

| 错误写法 | 后果 | 正确做法 |
|---|---|---|
| 自己编一个 `ctx = { session, tool, ... }` 当接口结构 | 读者以为是真实 API，不知道哪些字段真的存在 | 换成 harness 真实类型（如 `Plugin.Context`），按源码顺序列全顶层字段，逐字段注释 |
| 能力表单开「依据」列 | 表格横向占满，名称与依据对不上号 | 删除依据列，源码链接放第一列名称下面（`span.evt-src`） |
| 只给钩子表和真实插件源码，不讲联动怎么调 | 读者知道插件能挂哪里，却不知道怎样调宿主接口 | 补真实接口结构块 + 按用途分组的最短示例（至少 3 组） |
| 例子里写不存在的接口（如 `ctx.session.fork`） | 读者照抄会报错，文档失去可信度 | 核对真实类型；做不到就写明「没有该接口，因此做不出来」并附源码链接 |
| 结构块只列字段名、把含义写右侧或干脆不写 | 读者不知道每个字段能做什么 | 每个字段上方一行中文注释（同缩进），用 `render_fields_block.py` 生成 |
| 联动示例挤成一行、无高亮、缩进混乱 | 代码和正文混在一起，看不出调用层级 | 用 `render_code_block.py` 生成高亮块，2 空格层级缩进 |
| 把 `ctx` 说成全局变量 | 读者误解生命周期与作用域 | 写清它由宿主按插件传入、在独立作用域运行、卸载或重载时关闭 |

---

## 6. 验收

- [ ] 3.1 有能力表：固定 3 列，无依据列，首列每行名称下面都有 `a.srclink` 源码链接；
- [ ] 3.1 有真实接口结构块：类型名来自 harness 真实类型，字段按源码顺序列全，每个字段上方有中文注释且字段高亮；
- [ ] 3.1 有按用途分组的最短联动示例：有序列表至少 3 组，每组一段高亮代码，写清 `yield*` 上下文与做不到的边界；
- [ ] 3.1 有真实插件源码卡、钩子权限表（3 列，每行有循环位置源码链接与能改 / 能拦 / 只通知说明）；
- [ ] 所有示例代码块有语法高亮且缩进为 2 空格层级，无长行溢出。

`lint_atlas.py --harness` 兜底：

| 检查 | 拦什么 |
|---|---|
| `plugin-caps` | 缺能力表、表头不是固定 3 列 / 带依据列、每行不是 3 格、首列名称下面缺源码链接 |
| `plugin-fields` | 缺真实接口结构块（`Type { ... }`），或结构块字段上方缺中文注释 / 字段未用 `.p` 高亮 |
| `plugin-examples` | 缺分组联动示例（有序列表内至少 3 段高亮代码），或示例代码块没有语法高亮 |
| `plugin-loop` | 3.1 没有任何 `文件:行号`（原有 warn 检查） |
