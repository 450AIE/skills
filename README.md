# Skills

个人 Agent Skills 集合，遵循 [Agent Skills](https://agentskills.io) 规范，可直接通过 skills CLI 安装。

## 安装

```bash
# 安装全部
npx skills add 450AIE/skills -g

# 只装某一个
npx skills add 450AIE/skills --skill excalidraw-source-map -g
```

## 技能列表

| 技能 | 用途 |
|---|---|
| [`excalidraw-source-map`](skills/excalidraw-source-map) | 用 Excalidraw 制作源码链路图：真实代码作为证据块，红色手写批注 + 细线箭头串成一条能顺着读完的调用链。产出 `.excalidraw` 场景与 PNG。 |

## 仓库结构

```
skills/
└── <skill-name>/
    ├── SKILL.md        必需：元数据 + 玩法主文件
    ├── references/     按需加载的细节文档
    ├── scripts/        独立可运行的校验/生成脚本
    └── assets/         模板与静态资源
```

## 设计约定

- `SKILL.md` 只写判断框架与红线，细节放 `references/`，避免一次性塞满上下文。
- 校验逻辑一律做成独立脚本，模型只运行、读输出，不把断言代码读进上下文。
- 每个技能自带 README，写清触发场景、产物、目录与许可。

## License

MIT
