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
├── reference/         # 在线资料访问指南与英雄索引
│   ├── wiki_guide.md  # Overwatch Wiki 与官方补丁访问指南
│   ├── heroes/index.txt # 中英文英雄名与 overwatch.wiki 页面映射
│   ├── mechanics/     # 通用机制参考
│   └── patchs/        # 补丁索引
│
├── lang/              # 地图工坊语言文档
│   ├── docs/          # 语法、动作、条件、常量等参考文档
│   └── overwatch-workshop/  # VS Code Workshop 插件源码（子项目，语法权威来源）
│
├── tasks/             # 全局 AI 任务提示归档
├── scripts/           # 零依赖辅助脚本（ow_wiki.py、element_counter.py 等）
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

### 查询英雄数据（Overwatch Wiki API + 懒缓存）

```bash
# 查看英雄基础血量、技能与威能（支持中英文/别名，7 天懒缓存到 .cache/ow_wiki/）
python scripts/ow_wiki.py 死神
python scripts/ow_wiki.py D.Va --fresh

# 查看英雄改动日志或通用机制页
python scripts/ow_wiki.py 秩序之光 --section changelog --limit 8
python scripts/ow_wiki.py Movement_speed --section all

# 核对最新英雄列表
python scripts/ow_wiki.py --sync-index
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

本项目提供以下精简、正交的专用 Skill（可在对话中自动触发或直接调用）：

| Skill | 用途 | 调用示例 |
|---|---|---|
| `workshop-coding` | 阅读、分析、调试、编写与审查 `projects/` 下的 Workshop 项目及 `.ow` 代码 | `/workshop-coding 分析 NGOW 艾什的被动机制` |
| `workshop-pseudocode` | 将 `.ow` 规则转换为事件驱动伪代码或机制说明 | `/workshop-pseudocode 解释死神 E 技能规则` |
| `ngow-hero-design-summary` | 按 `app.ow` 实现整理 NGOW 单英雄设计文档到 `heroes_overview.md` | `/ngow-hero-design-summary 整理死神` |

日常查询英雄数值、技能和机制优先使用 `python scripts/ow_wiki.py`，核对 Blizzard 官网最新补丁公告时再使用浏览器；详见 [`reference/wiki_guide.md`](reference/wiki_guide.md)。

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

欢迎提交 Issue 或 Pull Request。新英雄上线后可通过 `python scripts/ow_wiki.py --sync-index` 检查并补充 `reference/heroes/index.txt` 映射条目。

## 许可证

[LICENSE](LICENSE)
