# 执行链路 1.2：简化版主线 + 支线页签（`.spine`）

第 1 维「执行链路」最容易写成两种废稿：一堆互不相连的源码卡（读者拼不出全貌），
或者一条两千行的「完整代码长卷」（读者滚十几屏还找不到主循环）。

`div.spine` 是第三种写法：**第一眼只有一段能顺着读下去的主线代码**——装配与启动 →
主循环 drain → 退出结算；`runStep` / `SessionStep.attempt` / `advanceToStep` 这类大块
只写一个带下划线的名字，**Ctrl + 点击 / Ctrl + 右键 / 单击**在顶部新开一个页签，
看它的完整简化代码；支线里还能继续下钻。主线 2 屏左右读完，想深挖的人点进去。

生成：`scripts/render_spine.py`（数据驱动，**禁止手写 HTML / CSS / JS**）。
UI 框架：`assets/spine.css` · `assets/spine.js`（由脚本内联进片段）。
示例数据：`assets/spine-example.json`。

---

## 一、这一节在页面里的固定形状

以 `opencode-harness-atlas.html#trace` 为参照，`<article class="topic" id="trace">` 固定四块：

| 块 | 内容 | 作用 |
|---|---|---|
| 节首 | `.src-entry` 源码入口（5 条 `符号 — 文件:行号`） | 告诉读者从哪 5 个函数读起 |
| 1.1 主干流程 | `.flw` 流程条（带环号）→ 一句断言「主循环的骨架只有八行…」→ 八行主循环的 `pre.sx` 源码卡（带真实行号，`counter-reset:ln`） | 先看全貌与最小的那个循环 |
| **1.2 整体链路** | **`div.spine`：简化版主线 + 支线页签** | 把整条调用链写成一段能顺着读的代码 |
| 1.3 出口对照 | `table.cmp.wide`：出口 / 触发条件（代码位置）/ 终端事件 / 占用标记怎么办 | 对照「一轮什么时候结束」的全部出口 |

1.2 的小节导语固定交代四件事：主线三段是哪三段、哪些大块只写名字、
**Ctrl + 点击（或 Ctrl + 右键）**开页签、`★` 是 hook / `◆` 是 emit。
`.spine` 紧跟在导语后面，后面直接接 1.3 的表格；不要在中间再插别的图。

`lint_atlas.py` 的 `sx-chain` 检查已把 `.spine` 视为流程条环号对应的代码侧
（有 `.spine` 时不再强制另做一条 `.sxchain`）。

---

## 二、主线（`main`）：只留骨架

### 1. 三段，用 `act` 阶段横幅隔开

| 段 | 横幅写法（参照） | 主线必须交代的交接 |
|---|---|---|
| ① 装配与启动 | `① 装配与启动：读服务 → 准入消息 → 按门铃 → 执行 fiber 起跑　　runner/llm.ts · session.ts · run-coordinator.ts · execution.ts` | 装配闭包读到哪些服务 → 入口 `Session.prompt`（★ `session.prompt`、◆ `RevertEvent.Committed`、◆ `InboxEnqueued`）→ 按门铃 `execution.wake` → coordinator 起执行 fiber（◆ `Execution.Started` → `drain` → `settled` → `settle`） |
| ② 主循环 drain | `② 主循环 drain：拿到边界 → 调一次逻辑步 → 按返回值决定继续还是回到边界　　runner/llm.ts:91–249` | `plugins.awaitActivation` → `settleStaleCompactions` / `settleStaleToolCalls`（一行注释带过，xref 到 `settleStale`）→ **★ 主循环八行原样保留**：`advanceToStep()` 是 xref、非 `Ready` 就 `return`、`runStep(...)` 是 xref、`step++`、`at = Continue/BetweenTurns`、`entering = false` |
| ③ 退出结算 | `③ 退出结算：执行 fiber 退出 → terminal → settled → 发布终端事件　　execution.ts:56–60, 152–193, 226–237` | `terminal(exit, reason)` 三选一 → `shutdown` 分支保留占用（◆ `Execution.Interrupted`）→ `subagentReport.prepare` → `interrupted` 则 `jobs.cancel` → `publishTerminal`（◆ `Execution.Succeeded / Failed / Interrupted`）→ `settlement.deliver` |

横幅末尾写来源文件；正文里不再写文件段头，也不写「压缩」字样。

### 2. 主线只写「控制权怎么交出去」

- 大的函数**只写带下划线的名字**（`{{runStep}}`、`{{attempt}}`、`{{advanceToStep}}`、
  `{{promptPrepare}}`、`{{inboxOps}}`、`{{coordinator}}`、`{{execSettled}}`、`{{settleStale}}`），
  绝不把 `runStep` / `attempt` 内联到主线。主线里 xref 的个数就是「这一段交出去几次」。
- 装配段只列后面真正用到的服务（`bus` / `store` / `context` / `inbox` / `compaction` / `hooks` / `jobs` / `steps` / `mediaLimits` / `signatures` / `titles` …），
  其余用一行注释「其余 flags / title / cwd / pty / handoff / repl … 略」交代。
- 规模：参照实现 **91 行代码 + 3 条 act 横幅**（约 2.2 屏）。**超过 ~120 行说明支线没收干净**，
  继续把函数挪成 xref 或把分支收进注释。
- 主线里不逐行编号（`pre.sx.spine` 关掉了行号计数器）；真实位置靠 `src-entry`、xref 和支线头部的 `file · range` 回查。

---

## 三、支线（`branches`）：每个大块的完整简化代码

一条支线 = 一个函数 / 一个子流程的完整简化代码，字段固定：

| 字段 | 含义 |
|---|---|
| `title` | 页签与支线头部显示的名字（函数名 / 子流程名） |
| `file` | 真实文件路径（仓库相对路径，可多文件用 ` · ` 分隔） |
| `range` | 真实行区间（如 `L107–L239`；多段用逗号） |
| `note` | 一句职责说明（「`advanceToStep`：读边界 → Ready（或 Complete / Moved / Reloaded）」） |
| `rows` | 与 `main.rows` 同样写法：代码行 / `note` / `act` |

规则：

1. **文件中行区间必须真实**：读者点开页签第一眼就是 `.fn-head` 里的 `file · range`，会去仓库核对。
   一段支线可以合并同一函数的多段（如 `L107–L239` 与 `L488–L542` 分开写清）。
2. **支线只写该函数的主干 + 它交出去的下一跳**（写成 xref），不再嵌一套自己的页签框架。
3. 支线里的 xref 用来**下钻**；下钻关系是调用图，不是层级菜单：A 可以指回 B，同一个支线被多处指到只开一个页签。
4. 支线不编号、没有 `act` 横幅（`fn-head` 已定位）；`note` 仅用于「省略了什么」。
5. 参照实现共 **19 条支线**（opencode，行数为简化后的代码行）：

| id | 标题 | 文件 · 行区间 | 行数 | 指向的支线 |
|---|---|---|---|---|
| `promptPrepare` | SessionPrompt.prepare | `session/prompt.ts` · L34–L91 | 40 | inboxOps |
| `coordinator` | RunCoordinator | `session/run-coordinator.ts` · L43–L128, L146–L177 | 56 | — |
| `execSettled` | settled / terminal | `session/execution.ts` · L56–L60, L122–L193, L226–L237 | 57 | — |
| `inboxOps` | SessionInbox | `session/inbox.ts` · L192–L211, L555–L640 | 36 | — |
| `settleStale` | settleStale* | `session/runner/llm.ts` · L488–L542 | 31 | — |
| `advanceToStep` | advanceToStep | `session/runner/llm.ts` · L107–L239 | 79 | contextSelect, compactionCompact, inboxOps, titleGen |
| `contextSelect` | context.select / load | `session/context.ts` · L185–L297 | 54 | — |
| `titleGen` | title.generate | `session/title.ts` · L68–L158, L175–L300 | 34 | modelRequest |
| `compactionCompact` | compaction.compact | `session/compaction.ts` · L300–L355, L935–L990 | 31 | — |
| `modelRequest` | ModelRequest.prepare | `session/model-request.ts` · L459–L664 | 67 | toolsExecute, classifyToolExits |
| `runStep` | runStep | `session/runner/llm.ts` · L277–L486 | 61 | retry, compactionCompact, modelRequest, attempt, outcome |
| `attempt` | SessionStep.attempt | `session/runner/step.ts` · L83–L252 | 50 | attemptTail, streamPublisher, toolFiber, classifyToolExits |
| `outcome` | Outcome 七分支 | `session/runner/llm.ts` · L412–L485 | 36 | — |
| `attemptTail` | attempt 收尾 | `session/runner/step.ts` · L254–L436 | 93 | attempt, retry |
| `toolFiber` | tool fiber | `session/runner/step.ts` · L130–L193 | 36 | toolsExecute |
| `toolsExecute` | tools.execute | `tool.ts · permission.ts` · tool.ts L259–L335, L700–L735 · permission.ts L258, L337, L397 | 18 | attempt |
| `classifyToolExits` | classifyToolExits | `session/runner/step.ts` · L461–L483 | 15 | — |
| `streamPublisher` | StreamPublisher | `session/runner/publish-stream-event.ts` · L137–L170, L390–L450, L456–L592 | 25 | — |
| `retry` | RunnerRetry | `session/runner/retry.ts` · L30–L76 | 25 | outcome |

这张表同时是**覆盖面清单**：主线交给哪条支线，支线就把那个函数展开；
`promptPrepare` / `coordinator` / `execSettled` / `inboxOps` / `settleStale` 这些主线一笔带过的名字，
也都有自己的页签。

---

## 四、简化与保真：可以删边界，不能删链路和名字

这是最容易做错的部分，五条按顺序执行：

1. **名字逐字同源码。** 函数名（`SessionRunnerLLM.runStep`、`SessionStep.attempt`、
   `SessionInbox.promoteUnlocked`、`SessionRunCoordinator.settle`）、变量名（`policyModel`、
   `hasWebSearch`、`agentRunner`、`prepared`、`baseTranscript`、`outcome`）、
   事件名（`SessionEvent.InboxEnqueued`、`RevertEvent.Committed`、`Permission.Event.Asked`）、
   hook 名（`session.experimental.idle`、`tool.execute.before`）都**逐字一致**。
   禁止自造名（曾把 `SessionRunner.drain` 写成 `drainLoop`、`RevertEvent.Committed` 写成 `Revert.Committed`、
   `Permission.Event.Asked` 写成 `Permission.Asked`——都会被看成假代码）。每段先读源文件再写。
2. **只删冗余边界，不删控制流。** 每一步 `yield*` 交接、每个判断的出口、每个 `return` 都要在；
   非核心的校验 / 重试细节 / 阈值计算可以删，删掉的地方用一行 `note` 或上方注释写清省了什么
   （「其余 flags / title / cwd … 略」「stopTools 的实现略」「← 与切点无关的两个分支略」）。
3. **所有 hook（★）与事件（◆）必须出现且不被合并吞掉。** 参照实现里：
   - hook：`session.prompt`、`session.experimental.idle`、`session.context`、`session.model.request`、
     `session.http.request` / `http.response`（WebSocket 回退同路：`experimental.ws.handshake/send/receive`）、
     `session.retry`、`session.title`、`session.experimental.model.resolve`、
     `tool.execute.before` / `tool.execute.after`、`permission.evaluate`。
   - 事件：`RevertEvent.Committed`、`InboxEnqueued` / `InboxDelivered` / `InboxCancelled` / `InboxDeliveryChanged`、
     `Execution.Started` / `Succeeded` / `Failed` / `Interrupted`、`Compaction.Started` / `Delta` / `Ended` / `Failed`、
     `Moved`、`Synthetic`、`RetryScheduled`、`InstructionsUpdated`、`Renamed`、`UsageRecorded`、
     `Permission.Event.Asked` / `Replied`、`Tool.Durable`、`Step.Started` / `FirstToken` / `Streamed` / `Ended` / `Failed`、
     `Text.Started` / `Delta` / `Ended`、`Reasoning.Started` / `Delta` / `Ended`、
     `Tool.Input.Started` / `Delta` / `Ended`、`Tool.Called` / `Progress` / `Success` / `Failed`。
   - 写法：`// ★ hook session.prompt`、`// ◆ emit InboxEnqueued` 放在触发行 / 发事件行的**上一行**，
     `★` / `◆` 渲染成黄色。一个大函数（如 `publish-stream-event`）用支线单独展开成
     「流事件 → SessionEvent」映射表。
4. **允许的压缩手法**（只用这四种）：
   - 省略次要分支：`// …其余 3 个分支同构，略`
   - 大块用跳转代替：`// 见 {{advanceToStep}}`、`yield* {{compactionCompact|compaction.compact}}({...})`
   - 大块用一行注释带过：`// settleStale*：收掉上次进程死掉留下的 running 压缩 / 工具调用（◆ emit *.Failed）`
   - 拆成前后两条支线（`attempt` 前半段 L83–L252 + `attemptTail` 后半段 L254–L436），
     各自 50–93 行，避免一条 180 行的页签。
5. **注释遵守全局规则**：解释、原因、hook / 事件说明一律写在代码上方（同缩进）；
   行尾 `//` 只留给变量 / 赋值行的取值展示，例如
   `const next = yield* advanceToStep()  // Ready / Complete / Moved / Reloaded`、
   `const outcome = terminal(exit, reason)  // succeeded / interrupted(user|shutdown) / failed`。
   代码行宽 ≤ 118 字符（`render_spine.py` 超宽会告警）。

**可以砍的**：`stopTools` 实现体、content-filter / unknown finish 归一、OutputLimit 连续 3 次截断的判定、
`recoverMedia` / `recoverSignature` 的阈值细节、`settleStale*` 的 SQL、`loadContext` 的 repl 空提示分支、
`publish-stream-event.ts` / `retry.ts` 的完整实现（支线保留接口与事件）。
**不能砍的**：上面第 3 条的 hook 与事件、主循环八行、`terminal` 三选一、Outcome 七分支、
工具 fiber 的失败归类（`classifyToolExits`：失败通道只放行 `Permission.DeclinedError | QuestionTool.CancelledError`）。

---

## 五、标记与渲染

| 写法 | 渲染结果 | 用在哪 |
|---|---|---|
| `{{id}}` | `<a class="xref" role="button" tabindex="0" data-fn="id">id</a>` | 代码行里；`id` 必须在 `branches` 里 |
| `{{id\|显示文字}}` | 同上，文字换成 `显示文字` | `{{attempt\|SessionStep.attempt}}`、`{{inboxOps\|admission.admit}}` |
| `★` / `◆` | `<span class="p">★</span>` / `◆`（黄色） | 上一行注释里，hook / emit 标记 |
| `{"act": "…"}` | `<span class="l act">`（蓝色阶段横幅） | 主线三段 |
| `{"note": "…"}` | `<span class="l gp">`（灰色省略说明） | 主线 / 支线 |
| 字符串 / `{"code": "…"}` | `<span class="l">` + 语法高亮 | 代码行（含 `\n` 自动拆行） |

- `{{id}}` 写在代码和 `//` 注释里都有效；`note` 与 `act` 不解析 xref。
- 代码高亮覆盖：关键字 `.k`、字符串 `.s`、注释 `.c`、数字 `.n`、调用名 `.f`、`★/◆` `.p`。
- xref 未配对、id 不在 `branches` 里，`render_spine.py` 直接报错退出（不会产出坏页面）。

---

## 六、UI 框架：结构与交互

### 1. DOM 骨架（由脚本生成）

```html
<style id="spine-style"> …assets/spine.css… </style>
<div class="spine" data-spine>
  <div class="spine-bar" role="tablist" aria-label="整体链路：主要流程与支线">
    <button type="button" class="spine-tab main active" role="tab" aria-selected="true" data-pane="main">主要流程</button>
    <span class="spine-hint">Ctrl + 点击 <b>带下划线的名字</b> 展开支线（Ctrl + 右键 也可以）</span>
  </div>
  <div class="spine-body">
    <section class="spine-pane active" data-pane="main" role="tabpanel" aria-label="主要流程">
      <pre class="sx spine"> …主线 .l 行… </pre>
    </section>
  </div>
  <script type="application/json" class="spine-data">{ "id": {"title","file","range","html"} }</script>
</div>
<script id="spine-js"> …assets/spine.js… </script>
```

支线面板不进初始 DOM：`.spine-data` 里每条支线存 `html = .fn-head + <pre class="sx spine">`，
首次点开时由 JS `innerHTML` 写进新 `<section class="spine-pane" data-pane="id">`。

### 2. 样式要点（`assets/spine.css`）

- `.spine`：深色圆角容器（`--code-bg`、`--shot-bar`），和 `.shot` 同一套观感。
- `.spine-bar`：`overflow-x:auto` 横向滚动；`.spine-tab.active` 顶部蓝色 `inset` 描边；
  `.spine-hint` `margin-left:auto` 贴右；支线页签的 `×`（`.x`）hover 变红。
- `.spine-pane{display:none}` / `.spine-pane.active{display:block}`；`.fn-head` 灰底虚线底边，`<b>` 蓝、`<i>` 灰白。
- `pre.sx.spine`：继承 atlas 的 `.k/.s/.c/.n/.f/.p` 与 `white-space:pre-wrap`，覆盖掉行号与计数器；
  `.l.act` 蓝色阶段横幅，`.l.gp` 灰字，`a.xref` 蓝色虚线下划线、hover 高亮。
- 不引入新 CSS 变量；不重定义 `.flw-*` / `.ns-*` / `.viewer`。

### 3. 交互清单（`assets/spine.js`）

1. **初始化**：遍历每个 `.spine`，读各自根内的 `.spine-data`，`opened = {}`。
2. **点 xref → `open(id)`**：`main` 直接激活；未知 id 忽略；首次打开创建页签（`<span>标题</span><span class="x">×</span>`，
   插在 `.spine-hint` 之前）与面板，之后只激活。页签 `title` = `file · range`。
3. **三种触发方式**：`click`（含普通单击与 Ctrl+点击）、`contextmenu` 且 `ctrlKey`（`preventDefault` 后打开；
   **不按 Ctrl 的右键不拦截**，保留浏览器菜单）、`keydown` 的 `Enter` / `Space`（xref 带 `tabindex="0"`）。
4. **`activate(id)`**：切所有 `.spine-tab` 的 `.active` 与 `aria-selected`，切所有 `.spine-pane` 的 `.active`；
   把激活页签滚进页签栏可视区（比较 `getBoundingClientRect`，调 `bar.scrollLeft`）。
5. **`closeTab(id)`**：删面板、删页签、`delete opened[id]`；**只有关的是当前激活页签才 `activate("main")`**，
   关别的页签不动当前视图。
6. **页签点击用事件委托**（监听 `.spine-bar`，找 `.spine-tab`，`.x` 除外）。静态的「主要流程」按钮
   也走这条委托——逐个给动态页签绑 `addEventListener` 的写法会漏掉它，现象就是
   **点开过支线后点「主要流程」切不回去**（已踩过一次）。
7. **无全局依赖**：IIFE，`DOMContentLoaded` 时初始化（或脚本晚于 DOM 时立刻初始化）；
   同一页多个 `.spine` 互不干扰。

---

## 七、数据与生成

```json
{
  "aria_label": "整体链路：主要流程与支线",
  "main_label": "主要流程",
  "hint": "Ctrl + 点击 <b>带下划线的名字</b> 展开支线（Ctrl + 右键 也可以）",
  "main": {
    "rows": [
      {"act": "① 装配与启动：读服务 → 准入消息 → 按门铃 → 执行 fiber 起跑　　runner/llm.ts · session.ts"},
      "const bus = yield* Bus.Service",
      "// ★ hook session.prompt + 附件 / skill 物化（见 {{promptPrepare}}）",
      "// ◆ emit InboxEnqueued（写进 session_inbox 待办表）",
      "const admitted = yield* admission.admit({ id: messageID, sessionID: session.id, item })",
      {"note": "…其余服务略…"}
    ]
  },
  "branches": {
    "advanceToStep": {
      "title": "advanceToStep",
      "file": "packages/core/src/session/runner/llm.ts",
      "range": "L107–L239",
      "note": "advanceToStep：读边界 → Ready（或 Complete / Moved / Reloaded）",
      "rows": [
        "// 读边界：control / idle / promote → 交出可跑的上下文",
        "const next = yield* inbox.boundary(sessionID)",
        "// ★ hook session.experimental.idle：插件可以在这时再放输入进来",
        "const continuing = yield* {{runStep|runStep}} …"
      ]
    }
  }
}
```

```bash
python scripts/render_spine.py --in spine.json --out spine.html
# 输出片段 = <style id="spine-style"> + div.spine + .spine-data + <script id="spine-js">
# 同时打印主线代码行数 / 每条支线行数；超过 118 字符的行会告警
```

- 把片段贴进 `atlas.tpl.html` 的 1.2 说明段之后（`<!--@@inc:spine.html@@-->` 占位），
  用 `build_page.py` 注入 `atlas.css` / `atlas.js` 后即可离线打开。
- **改样式改 `assets/spine.css`、改交互改 `assets/spine.js`，改完重新生成片段**；不要在页面里另写
  `<style>` 覆盖 `.spine-*`，也不要手抄一份 JS。
- 老页面（如已生成的 `opencode-harness-atlas.html`）若用的是早期手写版
  （`#spine` + `#spine-data` + `<style id="spine-css">`），`lint_atlas.py` 也认；
  新页面一律用 `render_spine.py` 的产物。
- 快速自测：`python scripts/render_spine.py --in assets/spine-example.json --out /tmp/spine-example.html`。

---

## 八、验收

**结构（脚本）**

```bash
python scripts/render_spine.py --in spine.json --out spine.html     # 0 报错；看行数 / 超宽告警
python scripts/lint_atlas.py <页面.html>                              # spine-assets / spine-shape / spine-data
                                                                      # / spine-meta / spine-xref 全过
```

`lint_atlas.py` 对 `.spine` 的检查码：

| 检查码 | 拦什么 |
|---|---|
| `spine-assets` | 只贴了 `div.spine`，缺 `#spine-style` 或 `#spine-js`（页签点不开 / 没样式） |
| `spine-shape` | 缺静态「主要流程」页签或面板（切不回主线） |
| `spine-data` | 缺 `.spine-data`、不是合法 JSON、或没有任何支线 |
| `spine-meta` | 支线缺 `title / file / range / html`，或 `html` 里没有 `.fn-head` |
| `spine-xref` | `data-fn` 指向不存在的支线，或主线 / 支线里残留 `{{…}}` |
| `spine-links` (warn) | 主线里一个 xref 都没有：大块没交出去 |

**交互（无头浏览器或人工，逐条打勾）**

1. 初始只有「主要流程」一个页签，只显示主线。
2. 单击主线里的 xref → 顶部新增页签并激活；支线头部的 `file · range` 与 `note` 正确。
3. 在支线里点更深的 xref → 再开一层页签（下钻）；同一个 xref 再点只切换不重复开。
4. 点「主要流程」页签 → 切回主线，页签高亮同步（**回归项**）。
5. 关掉当前激活的支线页签 → 回落主要流程；关掉非激活页签 → 当前视图不变。
6. 无 Ctrl 的右键不被拦截；Ctrl + 右键拦截菜单并开页签；xref 上按 `Enter` / `Space` 也能开。
7. 页签多到溢出时页签栏可横向滚动，新激活的页签自动滚进视野。
8. 全部支线都打开无 JS 报错、无空面板、无残留 `{{`。
9. 截图看：act 横幅、xref 下划线、`.fn-head`、长行折行（`pre-wrap`）是否正常。

**内容（对照源码）**

- 随机挑一条支线的 `file · range` 去仓库核对：行区间存在，里面的函数名对得上。
- 主线 + 全部支线 grep 一遍 `★` / `◆`：hook 与事件清单无遗漏（见第四节第 3 条）。
- 主线 > 120 行 → 把还能挪的函数改成 xref；支线出现源码里没有的名字 → 全量改名。

---

## 九、常见错误

| 现象 | 原因 | 修法 |
|---|---|---|
| 点开过支线后点「主要流程」切不回去 | 静态页签没绑定点击（只给动态页签绑了监听） | 在 `.spine-bar` 上事件委托（`spine.js` 已处理） |
| 关掉别的支线页签，当前视图被踢回主线 | `closeTab` 无条件 `activate("main")` | 只在关的是激活页签时回落 |
| 点开页签后看不见（页签栏溢出） | 没把激活页签滚进可视区 | `activate()` 里比较 `getBoundingClientRect` 调 `scrollLeft` |
| 点 xref 没反应 | `data-fn` 拼错 / 支线 id 不一致 / 没贴 `#spine-js` | 用脚本生成；跑 `lint_atlas.py` 看 `spine-xref` / `spine-assets` |
| 页面上直接显示 `{{id}}` | 手写代码漏了替换，或用了不存在的 id | 用 `render_spine.py`；`lint_atlas.py` 的 `spine-xref` 会拦 |
| 主线越写越长，又变回长卷 | 把 `runStep` / `attempt` / `advanceToStep` 内联了 | 大块一律 `{{id}}` 跳转；主线守住 ~90 行 |
| 支线里出现源码没有的名字 / 事件名 | 凭记忆写（`drainLoop`、`Revert.Committed`、`Permission.Asked`） | 回源文件逐字核对；对照第四节第 1 条 |
| 删边界时把 hook / 事件一起删了 | 把「非核心」理解成「非主线」 | 链路、hook、事件三样不能删，只删分支细节与实现体 |
| 行尾又出现解释性注释 | 沿用旧习惯 | 解释搬到上一行；行尾只留 `// Ready / Complete / …` 这种值展示 |
| 支线少于主线交出去的大块 | 只展开了 `runStep` 一个 | 按第三节的 19 条覆盖清单补齐：prompt / coordinator / settled / inbox / settleStale / context / title / compaction / modelRequest / outcome / attemptTail / toolFiber / toolsExecute / classifyToolExits / streamPublisher / retry |
