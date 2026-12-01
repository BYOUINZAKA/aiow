# AIOW — AI Based Overwatch

AIOW 是一个面向《守望先锋》地图工坊（Workshop）的 AI 辅助开发工作区，旨在通过结构化数据、语法参考与 AI 能力，降低地图工坊项目的分析、理解与开发门槛。

> **核心前提：地图工坊的改动默认是叠加在官方机制之上的，而非替换。**
>
> 分析任何代码时，必须先确认官方行为是否被保留，再评估 Workshop 附加层效果。

## 项目状态

本项目处于早期建设阶段。基础数据目录与语法文档已就绪，编译工具链和代码检查工具尚未实现。

## 目录结构

```
aiow/
├── projects/          # 地图工坊项目
│   ├── hello_world/   # Hello World 示例
│   └── NGOW/          # 一个实际的地图工坊项目
│       ├── app.ow     # 可直接导入游戏的可执行脚本（单文件）
│       ├── src/       # 项目源码（计划支持多文件编译为 app.ow）
│       ├── include/   # 公共逻辑模块
│       ├── docs/      # 项目文档
│       ├── data/      # 项目数据
│       └── tasks/     # 项目级 AI 提示归档
│
├── reference/heroes/             # 英雄原始数据（来自 Overwatch Wiki）
│   ├── index.txt      # 英雄列表与 Wiki 链接索引
│   └── Tracer/        # 示例：猎空
│       ├── info.md           # 基础属性、技能、威能
│       ├── changelog.md      # 英雄改动历史
│       ├── strategy.md       # 使用策略与价值
│       ├── map_strategies.md # 地图适配性
│       ├── synergy.md        # 队友/敌方相性
│       └── reference.md      # 参考资料
│
├── lang/              # 地图工坊语言文档
│   ├── docs/          # 语法、动作、条件、常量等参考文档
│   └── overwatch-workshop/  # VS Code Workshop 插件源码（子项目，语法权威来源）
│
├── tasks/             # 全局 AI 任务提示归档
├── scripts/           # 构建工具与脚本（待建设）
└── temp/              # 临时文件
```

## 快速开始

### 查看项目

```bash
# 查看所有 Workshop 项目
ls projects/

# 查看示例项目代码
cat projects/hello_world/app.ow
```

### 查看英雄数据

```bash
# 查看英雄索引
cat reference/heroes/index.txt

# 查看具体英雄信息
cat reference/heroes/Tracer/info.md
```

### 查看语法参考

```bash
# 地图工坊语言规范（词法、语法、运算符优先级）
cat lang/docs/language-specification.md

# 引擎执行原理（边沿触发、等待语义、重新赋值、类型系统）
cat lang/docs/engine-principles.md

# 动作指令参考 — 每个动作包含：描述、签名、参数表格（名称/类型/默认值/描述）
cat lang/docs/actions-reference.md

# 条件函数参考 — 每个条件包含：描述、返回类型、签名、参数表格
cat lang/docs/conditions-reference.md

# 预定义常量速查（英雄、地图、颜色、按钮、状态等）
cat lang/docs/constants-reference.md
```

> **文档格式说明**：`actions-reference.md` 与 `conditions-reference.md` 均按功能分类，条目使用 `### 名称` 作为标题。直接用编辑器搜索目标名称即可快速定位完整定义。例如搜索 `### 伤害` 可直达「伤害」动作的参数说明与交互语义注意事项。

## Agent Skills

本项目提供以下专用 Skill（Kimi Code、Claude Code 等可在对话中直接调用）：

| Skill | 用途 | 调用示例 |
|---|---|---|
| `load-project` | 阅读、分析、修改 `projects/` 下的 Workshop 项目 | `/load-project NGOW 分析艾什的被动机制` |
| `workshop-coding` | 分析、编写、优化、审查 `.ow` 代码 | `/workshop-coding 帮我写一条持续伤害规则` |
| `update-hero-list` | 按需同步 Overwatch Wiki 英雄列表与本地目录 | `/update-hero-list` |
| `update-hero-detail` | 按需同步指定英雄的技能、威能、策略和改动到本地 | `/update-hero-detail Tracer` |
| `web-access` | 浏览器优先的联网访问约束，静态抓取和 CDP 按需备用 | `/web-access 查看最新的守望先锋补丁说明` |

日常查询英雄、补丁和机制时，优先用 Agent Browser 或侧边浏览器在线访问，不默认抓取并保存到本地。入口、搜索方法和来源优先级见 [`reference/wiki_guide.md`](reference/wiki_guide.md)。

Skill 定义文件位于 `.agents/skills/` 目录下，`.claude/skills` 是指向它的 Claude 兼容符号链接。

## 核心设计原则

1. **叠加而非替换**：Workshop 规则默认在官方机制之上附加效果。除非显式禁用默认技能或清除官方弹道，否则原版行为完整保留。
2. **单文件可执行**：每个项目的 `app.ow` 是可直接复制到游戏中使用的完整脚本。
3. **源码可拆分**：`src/` 与 `include/` 目录用于存放可维护的多文件源码，未来通过编译工具合并为 `app.ow`。

## 计划中的功能

- [ ] **编译工具链**：将 `src/` 与 `include/` 中的多文件源码编译为单文件 `app.ow`
- [ ] **代码检查工具**：静态检查 Workshop 脚本中的常见错误
- [ ] **版本分析助手**：从竞技性与娱乐性角度分析地图工坊项目的改动价值

## 参与贡献

欢迎提交 Issue 或 Pull Request。在新增英雄数据时，请遵循 `reference/heroes/` 目录下的文件命名与格式规范。

## 许可证

[LICENSE](LICENSE)
