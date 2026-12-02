# Excalidraw 场景结构

生成 `.excalidraw` 时按下述结构组织。**顶层字段保持 Excalidraw 原生 schema，不要自造字段。**

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [],
  "appState": {
    "viewBackgroundColor": "#ffffff",
    "gridSize": null
  },
  "files": {}
}
```

## 元素清单

| 元素 | type | 关键字段 |
|---|---|---|
| 代码卡 | `image` | `fileId`、`status:"saved"`、`scale:[1,1]`、`roundness:null` |
| 批注 | `text` | `fontFamily:1`、`fontSize`、`strokeColor:"#e03131"` |
| 箭头 | `arrow` | `strokeColor:"#e03131"`、`strokeWidth:1`、`roughness:1`、`endArrowhead:"arrow"` |
| 起点圆 | `ellipse` | `backgroundColor:"transparent"`、`strokeColor:"#e03131"` |
| 分组框 | `rectangle` | `backgroundColor:"#fff9f0"`、`strokeColor:"#f08c00"`、`roundness:{"type":3}` |

## 图片挂载二进制

```json
"files": {
  "<fileId>": {
    "id": "<fileId>",
    "mimeType": "image/png",
    "dataURL": "data:image/png;base64,...",
    "created": 1700000000000
  }
}
```

同时 `image` 元素要满足：

```json
{
  "type": "image",
  "fileId": "<fileId>",
  "status": "saved",
  "scale": [1, 1],
  "roundness": null,
  "crop": null
}
```

## 排版计算

- 卡片位置用 `x` / `y` 表示左上角，`width` / `height` 为原始像素。
- 箭头绑定用 `startBinding` / `endBinding`，其中 `elementId` 指向目标元素 `id`，并带 `focus: 0, gap: 4~8`。
- 绑定时**必须双向登记**：箭头记 `startBinding/endBinding`，被连的元素记 `boundElements: [{type:"arrow", id:"<arrowId>"}]`，否则拖动元素时箭头不会跟随。
- 文本批注的 `x` / `y` 是左上角；要让文字垂直居中于某点时，`y -= fontSize * 1.25 / 2`。

## 文本元素必填字段

漏字段会导致文本在部分 Excalidraw 版本里**完全不渲染**（只剩空白或纯黑）。每一条 `text` 元素必须带齐：

```json
{
  "type": "text",
  "text": "...",
  "originalText": "...",
  "fontSize": 19,
  "fontFamily": 1,
  "textAlign": "left",
  "verticalAlign": "top",
  "lineHeight": 1.25,
  "baseline": 17,
  "width": 200,
  "height": 48
}
```

`width` / `height` 不能为 0 或省略。这是最常见的「图打开是空的」根因。

## 箭头绑定文本（批注挂在箭头上）

要让批注跟随箭头移动：

1. 创建 `text` 元素，带 `containerId: "<arrowId>"`。
2. 箭头元素的 `boundElements` 里加 `{type:"text", id:"<textId>"}`。
3. `text` 的 `x`/`y` 设为箭头中点偏移，Excalidraw 会自行重算。

注意：绑定到容器的 text 不能再被 `verify` 当作独立批注去检查压卡，脚本已排除这类。

## 背景色与描边的关系

- `appState.viewBackgroundColor` 为白底时，代码卡不要再加描边。
- 为黑底（`#000000`）时，代码卡必须加 `#3A4048` 1px 描边，否则卡片边界消失。

## 导出

- PNG：`exportWithBackground: true`，`scale: 1`。
- 文件名：`<主题>-<序号或关键词>-<yyyymmddhhmmss>.png`，例如 `useEffect原理.excalidraw-20250316125438.png`。
- 同时保留 `.excalidraw` 场景文件。**这是硬要求**：只留 PNG 会导致后续无法编辑，只能重画。
