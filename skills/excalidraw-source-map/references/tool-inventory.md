# 工具清单卡：内置工具分类及其数目

> 读者判断一个 harness 的工具面，第一个问题不是「审批几层」，而是
> **给了模型哪些工具、各几个、默认开哪几个**。这一节回答它。
> 产物是一张 `figure.tinv`，用 `scripts/render_tools.py` 从 JSON 生成，不手写数字。

---

## 1. 为什么单列一节

3.2 的主线讲「一次工具调用要过几道关」。关卡的数目、审批的松紧，全都挂在
「有哪些工具」这件事上：不知道它默认给了 29 个还是 4 个，权限矩阵就只能停在抽象层。

更常见的情况是作者用一句「支持很多工具」带过。读者数不出来，
于是整章都变成了印象。**能数的东西就要数出来**，而且数法要写在卡片里（口径），
让人能对照源码复核。

---

## 2. 两种 harness，两种数法

| 类型 | 代表 | default 口径 | 模式 / 条件 | `from` 写什么 |
|---|---|---|---|---|
| **一切即插件** | dsh | 官方默认装配（`dsh-base` bundle）里启用的 `tool-*` 行 | 默认关的行（`disabled: true`）、按模式开的行（PTC / Team / 预设）放 `modes` | 插件行 id（`tool-fs`） |
| **内建工具集** | pi | 源码里的内置工具全集（`allToolNames` 一类常量） | 默认启动集合（`DEFAULT_TOOL_NAMES`）、只读 / 全量预设、扩展工具，放 `modes` | 源文件（`core/tools/read.ts`） |

插件型 harness 有一个必须说清的点：**「内置」不是一个集合，而是「官方默认装配了哪些行」**。
同一个仓库里 `tool-registry-ptc`、`tool-plugin-manager` 这类行往往写着 `disabled: true`，
它们算「存在」不算「默认开」——混进总数，数字就对不上任何人实际看到的工具面。

取数时看三个地方（dsh 为例）：

- `packages/bundle/base/cordis.patch.yml`：`tool-*` 行、`disabled:` 标记、`toolName` 配置；
- `docs/tool-catalog.md`（自动生成）：每个包注册了哪些工具名；
- 各 `tool-*/README.md`：「The tools」表格，写明默认开关与条件（例如 `read_image` 要有附件存储才注册）。

模式怎么数：

- **标准（native）**：模型直接看到每个工具一份 schema，入口数 = 工具数；
- **PTC（code mode）**：模型只看到 `run_code` 一个入口，工具变成脚本里的 `tools.xxx()` 绑定——
  入口数是 1，不是 29；不要把绑定数当入口数；
- **Team / 预设**：在默认集合上加减，写清单列里，不进默认合计。

---

## 3. JSON 字段

```json
{
  "title": "`dsh` 默认装配：29 个内置工具，分 13 类",
  "caption": "口径：`dsh-base` 装配，`process.platform` 非 `win32`。29 个来自 13 行插件；默认关的、按模式开的都放在下表。",
  "source": "packages/bundle/base/cordis.patch.yml 的 tool-* 行 + docs/tool-catalog.md",
  "groups": [
    {"cat": "文件读写", "tools": ["read", "read_image", "write", "edit", "apply_patch"], "from": "tool-fs"},
    {"cat": "终端", "tools": ["bash"], "from": "tool-bash", "cond": "`win32` 下这一格换成 `pwsh`"}
  ],
  "modes": [
    {"name": "标准（默认）", "entry": "29 个工具直接可调", "count": 29, "note": "`tool-registry-native`"},
    {"name": "`PTC` / `code`", "entry": "只有 `run_code` 一个入口", "count": 1, "note": "29 个工具折成 `tools.xxx()` 绑定"}
  ]
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `title` | 是 | 卡片标题：直接写「N 个工具，分 M 类」，N 与表里合计一致 |
| `caption` | 否 | 口径：统计的是哪套装配 / 哪个常量、平台、什么不算在内 |
| `source` | 否 | 取数出处（文件路径 + 行号），渲染成底部一行小字 |
| `groups[].cat` | 是 | 分类名，必须含中文；标识符 / 缩写包进反引号 |
| `groups[].tools` | 是 | 工具名数组，源码标识符原样、小写开头；全文不得重名 |
| `groups[].from` | 是 | 装配来源：插件行 id 或源文件路径，多个用 `·` 隔开 |
| `groups[].cond` | 否 | 条件：平台二选一、依赖某服务才注册、默认不开 |
| `modes[].name` | 是 | 模式名（标准 / PTC / Team / 只读预设 …） |
| `modes[].entry` | 是 | 模型**直接看到**的东西（工具列表，或「只有 `run_code` 一个入口」） |
| `modes[].count` | 是 | 入口数：PTC 填 1，不是绑定数；默认关填 0 |
| `modes[].note` | 否 | 怎么来的（哪一行插件 / 哪个常量） |

文字规则与字段卡同一把尺子：**讲解文字只用中文**；标识符、缩写、命令包进反引号
（`` `PTC` ``、`` `run_code` ``），脚本渲染成 `<code>`，校验时去掉反引号就查有没有英文单词。

---

## 4. 生成与校验

```bash
python scripts/render_tools.py --in tools.json --out tools.html
python scripts/render_tools.py --in tools.json --check
```

脚本在生成期就拦：重名（会把总数算大）、分类名没中文、`from` 缺失、少于 3 类或少于 5 个工具、
`caption` / `cond` / `note` 夹带英文。**每行个数与合计都由工具名个数算出**，JSON 里不写数字，
只写工具名——手写数字是这类卡片唯一会过期的东西。

页面侧由 `lint_atlas.py --harness` 的 `tools-inventory` 复算一遍：
`figure.tinv` 在不在 3.2 节、行内个数是否等于该行 `<code>` 个数、合计是否等于各行之和、
模式对照的入口数是不是数字。

---

## 5. 验收四问

1. 把每行的工具名数一遍，和行尾的「个数」对得上吗？对不上回 `--check`。
2. 卡片里写清「默认装配」是哪一套了吗（base bundle / preset / 常量名）？
3. 默认关的行、按模式才开的行，是单列在 `modes` 里，还是被混进了合计？
4. `PTC` 模式那一行：入口数写的是 1 还是 29？写 29 就是把绑定数当入口数了。

---

## 6. 反例

- 「支持 30 多种工具」——没有分类、没有名字、没有来源，读者没法复核。
- 把 `disabled: true` 的 `plugin_manager` 算进默认 29 个：默认装配里它根本没启用。
- 把 `read_image` 当无条件工具：它要挂了附件存储才注册，`cond` 里要写出来。
- 给 pi 写「10 个工具」——把扩展工具（`codemode`、MCP）和内建 8 个混在了一起；
  扩展工具写进 `modes`，标题只数内建。
- 把 `modes` 做成第三张表、又漏了入口数：模式与默认集合的关系只写一句话，不如三列写清
  「模型直接看到 / 入口数 / 怎么来的」。
