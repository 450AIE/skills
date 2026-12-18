# 左选右看查看器（`.explorer`）：多组线索 + 提示词槽位标注

「模型收到哪几类提示词、每类里装了什么」和「12 个指令来源各自渲染出的提示词」这类内容，
上下堆卡片会越读越长：读者看第 4 条时已经忘了第 1 条的左边是什么，而且没法在类型之间横着比。
`div.explorer` 把这种内容压成一块亮色双栏：**左边按组选条目，右边只看选中项的细节**；
需要「发生什么事 → 多出哪一条」时，顶部再放场景按钮；提示词正文里的动态部分用**黄色槽位 + 编号说明**
标在出现的位置。

生成：`scripts/render_explorer.py`（数据驱动，**禁止手写 HTML / CSS / JS**）。
UI 框架：`assets/explorer.css` · `assets/explorer.js`（脚本内联进片段）。
示例数据：`assets/explorer-example.json`。

和已有组件的分工：

| 组件 | 用来做什么 | 不要拿它做什么 |
|---|---|---|
| `div.logcat` | 3.8 全部落盘日志类型目录：类型 → 字段结构，变种用 Tab | 不要拿来做跨类型拼装图或提示词块槽位标注 |
| `div.explorer` | 任意「分组条目 → 一条细节」的证据浏览器：字段 / 结构代码块 / 有序清单 / 提示词块（槽位 + 编号）/ 出处，可带场景切换 | 不是全屏查看器（`pre.code` 只换行不缩放）；不是事件名录（用 `.evt-table`） |

---

## 一、页面里的固定形状

```html
<style id="explorer-style"> …assets/explorer.css… </style>
<div class="explorer" data-explorer aria-label="…">
  <div class="ex-side"><div class="ex-side-in">
    <div class="ex-grp g-intro">…总览 · 怎么读按钮（可选）…</div>
    <div class="ex-grp g-sys">
      <div class="ex-group"><i></i>分组标题</div>
      <button class="ex-item" type="button" data-node="id" aria-pressed="false">
        <b>条目主标题</b><span>一句副标题</span>
      </button>
      …
    </div>
    …
  </div></div>
  <div class="ex-main">
    <div class="ex-scenes"><span class="lb">发生什么 →</span><button class="ex-scene" …>…</button>…</div>
    <div class="ex-detail" aria-live="polite"></div>
    <div class="ex-foot">…页脚规则…</div>
  </div>
  <script type="application/json" class="ex-data">{…}</script>
</div>
<script id="explorer-js"> …assets/explorer.js… </script>
```

- 左栏固定 **266px**，独立滚动（`.ex-side-in` 绝对定位铺满 + `overflow-y:auto`）；
  右栏高度随选中项内容变化，整体 `min-height:500px`，`≤760px` 变上下单栏（左目录最高 250px）。
- 每个条目必须是原生 `<button type="button" class="ex-item" data-node="…">`：键盘 Tab / Enter / Space 天然可达，
  不要换成 `<div onclick>`。
- 场景条可以没有；有就放在右栏最上方，`.ex-detail` 之前。

---

## 二、右栏详情的固定顺序

脚本按 JSON 字段渲染，顺序固定，**不要跳着拼**：

| 顺序 | JSON 字段 | 渲染成 | 写什么 |
|---|---|---|---|
| 1 | `k`（可省） | `<div class="ex-k">` | 源码位置 / 归属：如「请求顶层 system 字段 · system[0]」 |
| 2 | `h`（必填） | `<h4>` | 条目标题：这一条是什么 |
| 3 | `sum`（必填） | `<p class="ex-sum">` | 一句结论：干什么、什么时候进；允许 `<code>` / `<b>` |
| — | 场景点击时 | `.ex-trig`（插在 `.ex-sum` 后） | 场景说明：「场景 用户发消息 — 准入 → 落库 → 追加」 |
| 4 | `warn`（可省） | `.ex-warn` 黄框 | 只写最容易错的那一条（如「AGENTS.md 不在这里」） |
| 5 | `rows`（可省） | `<dl>` 字段表 | `[["包含", "…"], ["何时产生", "…"], ["位置", "…"]]`，2–4 行，键短、值具体 |
| 6 | `code` / `code_title` | `.ex-cap` 黑条 + `pre.code` | 模型请求 / 配置里的真实结构；`//` 注释染绿（只认字符串外的 `//`） |
| 7 | `ol`（可省） | `<ol class="ex-ol">` 两列有序清单 | 一组并列来源：`[["名称", "一句说明"], …]`；超过 3 项就竖排，不要塞进一句话 |
| 8 | `blocks`（可省） | 每个：`.ex-cap` + `pre.code.ex-prompt` + 可选 `.ex-notes` | 渲染出的提示词：`tpl` + `slots` + `notes`，见第四节 |
| 9 | `src`（可省，但应写） | `.ex-srcs` 出处链接 | `[["文件", "链接", "行区间"], …]`，显示成 `文件:行区间` |

`sum / warn / rows 的键与值 / ol / notes / foot / scenes[].say` 允许行内 HTML；`label / sub / k / h / cap / title / tpl / slots 值 / code` 纯文本转义。

---

## 三、JSON 输入

```json
{
  "aria_label": "3.4 提示词：模型收到哪几类",
  "intro": {
    "label": "总览 · 怎么读", "sub": "六类提示词，谁写历史、谁不写",
    "k": "总览", "h": "这页怎么读", "sum": "…", "rows": [["包含", "…"], ["谁不写历史", "…"]]
  },
  "groups": [
    {"tone": "sys", "label": "请求 system 字段 · 不存历史", "items": [
      {"id": "toolGuide", "label": "① 工具指引", "sub": "system[0] · 用法说明，按工具集裁剪"},
      {"id": "instr", "label": "② 指令快照", "sub": "system[1] · 12 节按序拼，缺的省掉"}
    ]},
    {"tone": "user", "label": "messages · role: user", "items": [
      {"id": "user", "label": "用户自己发的", "sub": "skill 文本 + 正文 + 附件，合成一条"}
    ]}
  ],
  "items": {
    "toolGuide": {
      "k": "请求顶层 system 字段 · system[0]",
      "h": "① 工具指引",
      "sum": "系统提示模板里讲「怎么用这些工具」的那段。",
      "rows": [["包含", "…"], ["何时产生", "…"], ["位置", "请求最前的 <code>system[0]</code>"]],
      "code_title": "模型请求里的结构",
      "code": "{\n  \"system\": [\n    // 工具指引每轮现算\n    { \"text\": \"<…>\" },\n    { \"text\": \"<…>\" }\n  ]\n}",
      "src": [["session/system-prompt.ts", "src/…/session/system-prompt.ts", "15–37"]]
    },
    "instr": {
      "k": "请求顶层 system 字段 · system[1]",
      "h": "② 指令快照",
      "sum": "按固定顺序排好的 12 个来源，条件不满足整节不出现。",
      "warn": "注意：AGENTS.md 落在这一节，不是一条 user 消息。",
      "rows": [["包含", "…"], ["何时产生", "…"], ["位置", "…"]],
      "ol": [["CodeModeInstructions", "代码模式工具目录（codemode 开才有）"], ["mcp", "MCP 说明"]],
      "blocks": [
        {
          "title": "渲染出的提示词",
          "cap": "initial（中文译文；标签与变量保持原样）",
          "tpl": "# 代码模式（Code Mode）\n\n- [[1]] // [[2]]",
          "slots": {"1": "search(query: string): Promise<…>", "2": "列出仓库里的 issue"},
          "notes": [
            [1, "来自 <code>searchSignature</code>（<code>catalog.ts:61–67</code>）"],
            [2, "工具描述第一行，来自当前工具快照（<code>catalog.ts:75</code>）"]
          ]
        }
      ],
      "src": [["session/context.ts", "src/…/session/context.ts", "236–272"]]
    }
  },
  "scenes": [
    {"id": "send", "label": "用户发消息", "target": "user",
     "say": "用户发送 → <code>SessionPrompt.prepare</code> 准入 → 落成 <code>type:\"user\"</code> 消息 → 追加到末尾"}
  ],
  "scenes_label": "发生什么 →",
  "foot": "<b>插件改写点</b>：<code>session.prompt</code> → <code>session.context</code> → <code>session.model.request</code>"
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `aria_label` | 否 | 根节点无障碍名称 |
| `intro` | 否 | 给了就作为左栏第一项（`g-intro`，隐藏组头）并默认选中；含 `label / sub` + 与普通条目相同的详情字段；`id` 默认 `_intro` |
| `groups[].label` | 是 | 组头文字（灰字 + 色点） |
| `groups[].tone` | 否 | 组色：`sys`（靛蓝）、`user`（蓝）、`asst`（绿）、`tool`（琥珀）、`msgsys`（紫）、`tools`（玫红）、`info`（青）、`off`（灰）；不写用中性灰蓝 |
| `groups[].items[].id/label/sub` | 是 | 三个纯文本；`id` 只出现一次，且必须能在 `items` 找到详情 |
| `items.<id>.h / sum` | 是 | 条目标题、一句话结论 |
| `items.<id>.k / warn / rows / code / ol / blocks / src` | 否 | 按第二节顺序渲染；`code_title` 可改黑条标题（默认「数据结构」） |
| `scenes[].id/label/target` | 场景存在时必填 | `target` 必须是已列出的条目；`say` 是场景说明（允许行内 HTML） |
| `foot` | 否 | 页脚规则，允许行内标签 |

**脚本校验（不合法直接退出非 0，不产出坏页）**：`groups` / `items` 非空；条目 id 与详情双向闭合
（左侧没有 `items` 的条目、`items` 没有未列进组的孤儿）；场景 `id` 唯一且 `target` 已列出；
`default` 落在 `nodes` 里；提示词槽位 / 说明一一对应（见第四节）。

---

## 四、提示词块与槽位标注（`blocks`）

这是 `.explorer` 和第二栏普通字段表最大的区别：提示词原文里的动态值（当前工具签名、日期、路径、技能清单条目）
要**留在原文的位置上**用黄色框标出来，下面用同编号的灰底列表说明它来自哪里。

字段：

| 字段 | 说明 |
|---|---|
| `title` | 黑条左侧粗体；默认「提示词」 |
| `cap` | 黑条右侧小字（如 `initial（catalog 非空）`、`guide（允许 delegate）`）；纯文本 |
| `tpl` | 提示词模板，**必填**；槽位写 `[[n]]`；不要提前 HTML 转义。空白保留，开头结尾空行会去掉 |
| `slots` | `{"1": "运行时填进来的示例值", "2": "…"}`；每个 `[[n]]` 都要有值，每个值都要在 `tpl` 里出现一次以上（重复出现同一个编号允许） |
| `notes` | `[[1, "说明（可用 <code> 等）"], [2, "…"]]`；编号必须与 `slots` **完全一致** |

渲染：

```html
<div class="ex-cap"><b>渲染出的提示词</b><span>initial（…）</span></div>
<pre class="code ex-prompt">…<span class="ex-slot">示例值<sup>1</sup></span>…</pre>
<ol class="ex-notes">
  <li><b>1</b><span>来自哪里…</span></li>
  …
</ol>
```

铁律：

1. **有槽位就必须有说明，说明编号必须与槽位编号完全一一对应。** 脚本在生成时报错；
   `lint_atlas.py` 在成品页上再查一遍（`explorer-slot`）。
2. **`tpl` 按源码固定文案的真实结构写**：`# 标题`、XML 标签、缩进、列表符号都保留；
   条件分支（如 `delegate` 不允许的短版、空列表兜底、`removed` 文案）拆成独立 block，各自给 `cap`。
3. **一个黄色槽位 = 一处「从别处拼进来」的值**：工具签名 / 工具描述、日期、路径、工作目录、机器 id、
   skill 的 id/name/description、密钥名、agent 名、指令条目 key/value。整块来自子系统的动态节也要标。
4. **给中文读者看就译成中文**（见第五节）；槽位里的示例值如果是散文也一起译，纯代码 / 路径 / 标识符保持原样。
5. **没槽位的 block 不写 `notes`**（写空数组可省），也不要在 block 外单独挂 `.ex-notes`。
6. 说明里写清**取自哪个变量 / 哪行源码**，用 `<code>文件:行号</code>` 或片段，不要只写「来自工具」。

---

## 五、提示词译文规则（中文读者优先）

`.explorer` 的提示词块面向中文读者时（参照 `opencode-harness-atlas.html` 3.4）：

- **固定散文译成中文**：标题（`# 代码模式（Code Mode）`）、引导句、字段说明（`工作目录：…`）、
  `Instructions from:` 这类模板前缀也译（如「以下文件的指令：」），但要在 `rows` / `notes` 里保留源码英文原字面量
  （`<code>Instructions from:</code>`）方便回查。
- **不译的**：XML 标签名（`<env>`、`<available_skills>`、`<context>`）、代码标识符、函数名、类型签名、
  工具名 / 路径 / 密钥名 / 机器 id / 字段名（`role`、`content`、`type`、`system[0]`）、`<skill_content>` 这类模型约定标签。
- **顶部加说明**：组件上方的引导句要写明「中文译文，XML 标签、变量名与工具签名保持原样」，
  block 的 `cap` 也标注「中文译文」，避免读者误以为译文就是源码字面量。
- **每组固定文案只译一处**：源码里的 `guide` 等长常量如果在多个条目复用，译文常量只维护一份。

---

## 六、3.4 提示词的两个固定用法

### 1. 模型收到的提示词类型 → 细分来源（拼装图）

- `intro`：总览「怎么读」：包含哪几个地方、谁不写历史、同名陷阱。
- `groups`：按模型请求里的位置分组，**顺序固定**：
  1. `请求 system 字段 · 不存历史`（`tone: sys`）：工具指引 `system[0]`、指令快照 `system[1]`。
  2. `messages · role: user`（`tone: user`）：用户自己发的、系统代发 synthetic、技能激活 skill、
     终端输出 shell、切换提示、压缩检查点 compaction。**每个细分来源单独一条**，不要合并。
  3. `messages · role: assistant`（`tone: asst`）：模型输出。
  4. `messages · role: tool`（`tone: tool`）：本地工具结果（内置结果留 assistant 的写在说明里）。
  5. `messages · role: system（不是 system 字段）`（`tone: msgsys`）：指令更新通知。
  6. `tools 字段（不是消息）`（`tone: tools`）：每个工具一条。
  7. `不进消息的存储类型`（`tone: off`）：`agent-switched · idle · model-switched`，一条带过。
- `items` 每条：`k` 写位置，`rows` 写「包含 / 何时产生 / 位置」（不写「怎么进」，读者只关心收到什么），
  有请求结构就给 `code_title: "模型请求里的结构"` + `code`，`src` 给出处；
  需要列 12 个来源就放 `ol`（`instr` 条目）。
- `scenes`：每种「发生什么 → 多出哪一条」一个按钮；`say` 写清事件 / 函数 → 落成什么 type → 角色。
- `foot`：插件改写点（`session.prompt` → `session.context` → `session.model.request`）+ 一句示意范围声明。

### 2. 指令快照 12 个来源：逐节提示词

- `groups` 只一组（`tone: sys`），组头写「指令快照 12 节 · 按 combine 顺序」，组内按 `Instructions.combine` 入参顺序列 12 条；
  没有 `intro`，默认选中第一条。
- `items.<id>`：
  - `k` 写 `combine 第 N 项 · <key>`；`h` 写 `<来源名> — 一句作用`；
  - `sum` 写这一节在做什么，提到 `combine` 会 `flat()` 展开的就写清实际节数（builtins 拆 3 节、entries 每条一节）；
  - `rows` 固定三行：`出现条件 / 内容来源 / 变化时`；讲不清就回源码查，别猜；
  - `blocks`：一个 block 放 `initial` 渲染出的提示词；条件分支（短版、空列表兜底、离场文案）再各放一个；
    `slots` + `notes` 标出每个动态值；
  - `warn`：这一节最容易误解的一条（如「AGENTS.md 落在这里，不是 user 消息」）；
  - `src`：对应的源码文件与行区间。
- `foot`：`Instructions.combine([...])` 的拼接规则（`flat()`、`renderInitial` 只渲染存在的 key、`join` 用空行连接、
  黄色框的含义）。

---

## 七、UI 框架：结构与交互

### 1. DOM 与 `.ex-data`

`render_explorer.py` 把每个条目的详情**预渲染成 HTML 字符串**，放进根内的
`<script type="application/json" class="ex-data">`：

```json
{
  "default": "_intro",
  "nodes": { "guide": { "html": "<div class=\"ex-k\">…</div><h4>…</h4>…" }, "…": {} },
  "scenes": { "send": { "target": "user", "say": "<b>场景</b>：用户发消息 — …" } }
}
```

- 场景说明 `say` 预渲染成 `"<b>场景</b>：标签 — 说明"`，JS 直接插进 `.ex-trig`。
- JSON 里的 `</` 转义成 `<\/`，避免脚本块提前闭合。
- 详情 HTML 顺序与第二节一致；场景触发时 JS 把 `.ex-trig` 插在 `.ex-sum` 之后（没有摘要就插到最前）。

### 2. 交互清单（`assets/explorer.js`）

1. **每个 `.explorer` 独立初始化**：读自己根内的 `.ex-data`，同一页多个组件互不干扰。
2. **点 `.ex-item[data-node]`**：该条加 `.on`、`aria-pressed="true"`，清掉所有场景按钮的 `.on`；`.ex-detail` 换成 `nodes[id].html`。
3. **点 `.ex-scene[data-scene]`**：选中 `scenes[sid].target` 那条（左侧高亮），场景按钮 `.on`；详情里插入 `.ex-trig`。
4. **滚动跟手**：渲染后把选中项滚进 `.ex-side-in` 可视区（比较 `offsetTop` 与 `scrollTop`），
   并用 `requestAnimationFrame` **再滚一次**——右栏变高变矮会改变左栏的可视高度，只滚一次会被之后的布局挤偏。
5. **不拦截键盘 / 不绑全局**：全部条目是原生 `<button>`；IIFE，`DOMContentLoaded` 或立即 `boot()`。

### 3. 样式要点（`assets/explorer.css`）

- 全部选择器以 `.explorer` 开头，**不污染全局**；自包含 `pre.code` 深色底与 `.c` 注释色，
  不依赖 atlas.css 里其它组件（放进只有 `atlas.css` 的页面也能看）。
- `.ex-grp` 用 CSS 变量 `--gc / --onbg / --onbd / --onc` 定义组色，选中项继承所在组的颜色。
- 槽位 `.ex-slot` 是深色代码块上的黄色高亮（`rgba(250,204,21,.18)` 底 + 虚线边 + `#ffd479` 字），
  `sup` 是 9.5px 上标编号；`.ex-notes` 是浅灰底圆角卡片，编号是黄底圆形徽标。
- `pre.code` 统一 `white-space:pre-wrap; overflow-wrap:anywhere`：长签名、XML 行不把右栏撑出横向滚动。
- 改样式改 `assets/explorer.css`，改交互改 `assets/explorer.js`，改完重新生成片段；
  不要在页面里另写 `<style>` 覆盖 `.explorer` 下的类，也不要手抄一份 JS。

---

## 八、生成与校验

```bash
python scripts/render_explorer.py --in explorer.json --out explorer.html
# 输出 = <style id="explorer-style"> + div.explorer + .ex-data + <script id="explorer-js">
# 同时打印 groups / items / scenes / prompt blocks / slots 计数；校验失败退出码 1
```

- 把片段贴进图集模板对应位置（`<!--@@inc:explorer.html@@-->` 占位），用 `build_page.py` 注入 `atlas.css` / `atlas.js`。
- 快速自测：`python scripts/render_explorer.py --in assets/explorer-example.json --out /tmp/explorer-example.html`。
- 成品页跑 `python scripts/lint_atlas.py <页面.html>`。

`lint_atlas.py` 对 `.explorer` 的检查码：

| 检查码 | 拦什么 |
|---|---|
| `explorer-assets` | 只贴了 `div.explorer`，缺 `#explorer-style` 或 `#explorer-js`（左栏点不动 / 没样式） |
| `explorer-shape` | 缺双栏骨架（`.ex-side` / `.ex-main` / `.ex-detail`），或左栏没有任何 `.ex-item[data-node]` 条目 |
| `explorer-data` | 缺 `.ex-data`、JSON 不合法、`nodes` 为空，或 `default` 不在 `nodes` 里 |
| `explorer-node` | 条目没有 `html`、缺 `<h4>` / `.ex-sum`；左栏 `data-node` 在 `nodes` 找不到；`nodes` 里有没列进左栏的孤儿条目 |
| `explorer-scene` | 场景按钮 `data-scene` 没定义，或场景 `target` 不在 `nodes` 里 |
| `explorer-slot` | 提示词块残留 `[[…]]`；有槽位却没有紧跟的 `.ex-notes`；槽位编号与说明编号不一致；有 `.ex-notes` 却没有槽位 |
| `explorer-src` (warn) | 某个条目没有 `.ex-srcs` 出处：读者回查不到 `文件:行号` |

**验收（脚本 + 无头浏览器 / 人工）**

1. 生成命令 0 报错；`lint_atlas.py` 里 `explorer-*` 零 error、`explorer-src` 零 warn。
2. 打开页面默认选中 `default` 项（有 `intro` 就是总览），右栏显示它的 `h / sum / 行 / 块 / 出处`。
3. 逐条点左栏：每条右栏都有内容；选中项按所在组着色；长条目（12 条 `ol`、多 block）不坏版。
4. 点每个场景按钮：目标条目被选中（左侧在可视区里），场景按钮蓝底，右栏摘要后出现 `.ex-trig`；
   再点普通条目后场景高亮清掉。
5. 点最后一个条目时左栏会把它滚进视野（`ex-side-in` 独立滚动）。
6. 提示词块：每个 `.ex-slot` 都有上标编号，下面 `.ex-notes` 的编号集合与上标编号集合相同；
   页面上搜不到 `[[` / `{{` 残留。
7. `≤760px` 窗口：变上下单栏，左目录最高 250px 可滚；宽屏两栏左 266px。
8. 截图看：亮色分栏、深色代码块与黑条标题、黄色槽位、黄色注意框、蓝色链接、出处分隔线是否正常。

**内容（对照源码）**

- 每个 `src` 的 `文件:行区间` 回仓库核对存在且内容对得上；`k / h / rows` 里的名字逐字同源码。
- 提示词 `tpl` 与源码模板逐句对照（固定散文译文、标签 / 标识符 / 签名原样）；
  条件分支、空列表兜底、`removed` 文案没漏。
- 槽位说明写到「哪个变量 / 哪行源码」，不是只写「来自工具」。
- 场景按钮的 `say` 链路上的函数 / 事件 / type 名与源码一致。

---

## 九、常见错误

| 现象 | 原因 | 修法 |
|---|---|---|
| 左栏点了没反应 | 缺 `#explorer-js`，或 `.ex-data` JSON 坏了 | 用 `render_explorer.py` 生成；`lint_atlas.py` 看 `explorer-assets` / `explorer-data` |
| 页面一片空白 / 没有样式 | 缺 `#explorer-style` | 重新生成片段，不要只手抄 `<div class="explorer">` |
| 默认选中项不是总览 / 第一条 | `default` 没落在 `nodes` 里 | 检查 `intro.id` 是否被覆盖；生成器会拒绝 |
| 某个条目点了是空白 | 左栏 `data-node` 与 `nodes` 的 key 对不上 | 重新生成；`lint_atlas.py` 的 `explorer-node` 会拦 |
| 点场景按钮没高亮目标 | 场景 `target` 不在 `nodes` 里，或 `data-scene` 写错 | 重新生成；`explorer-scene` 会拦 |
| 槽位没有黄色高亮 / 页面出现 `[[1]]` | 手写了 `tpl` 没用脚本，或槽位编号与 `slots` 不对 | 用 `render_explorer.py`；`explorer-slot` 会拦残留 `[[` |
| 槽位有上标但下面没说明 / 编号对不上 | `notes` 漏项或写了别的编号 | 生成器直接报错（缺编号 / 说明缺编号），补齐 `notes` |
| 居中堆叠成长页，信息读不动 | 又回去用上下卡片 | 用 `.explorer` 左选右看；一组一目录，右侧只放选中项 |
| 把 `tools` 字段或 `AGENTS.md` 归进 user 消息 | 凭印象分类 | 按「请求顶层 system 字段 / messages role / tools 字段」三处回源码核对；`warn` 写清同名陷阱 |
| 提示词块里还是整段英文 | 直接抄了源码原文没译 | 按第五节译固定散文；标签 / 变量 / 签名保持原样；引导句标注「中文译文」 |
| 12 个来源合并成一条 / 只列了 3 条 | 把「12 个入参」当成不用逐条看 | `groups` 按 `combine` 顺序列 12 条，`flat()` 展开（builtins 3 节、entries 每条一节）写进 `sum` |
| 列出「怎么进」这种内部步骤 | 把存储机制搬到提示词章节 | `.explorer` 的 `rows` 只写「包含 / 何时产生 / 位置」；持久化留给 3.8 日志 |
