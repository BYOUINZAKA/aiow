# AGENTS.md

本文件是仓库中所有 Agent 的唯一约定来源。`CLAUDE.md` 仅保留指向本文件和 Claude 符号链接的说明。

## 项目概览

AIOW（AI Based Overwatch）用于开发和分析 Overwatch Workshop（地图工坊）项目。

- 主要语言：使用**中文关键字**的 `.ow`，除非用户明确要求其他语言。
- 运行目标：游戏内 Workshop 导入器；每个项目的 `app.ow` 是完整单文件输出。
- 权威语法来源：`lang/overwatch-workshop/`（VS Code 插件源码）；常用说明位于 `lang/docs/`。
- 当前没有统一构建、测试或 lint 工具链；不要为了运行简单检查而引入第三方依赖。

## 核心原则

### Workshop 是叠加层

Workshop 默认在官方机制之上附加效果，而不是替换官方机制。除非代码显式禁用技能、清除弹道或覆盖官方属性，否则分析时必须保留原版行为。例如额外调用 `创建弹道` 或 `伤害`，不代表官方攻击失效。

### 官方资料访问：轻量 API 脚本优先，浏览器按需

访问英雄数值、技能、威能、机制和补丁说明时：

1. **默认运行轻量脚本**：
   - 查暴雪官方补丁列表与补丁原文：运行 `python scripts/ow_patch.py --list` / `latest` / `YYYY-MM-DD`（直连 `overwatch.blizzard.com` SSR 页面，按月缓存到 `.cache/ow_patch/`，支持 `--toc` / `--section` / `--hero` / `--fresh`）。
   - 查英雄基础数值、技能、威能与机制：运行 `python scripts/ow_wiki.py <英雄名或页面名>`（直连 `overwatch.wiki` MediaWiki API，7 天懒缓存到 `.cache/ow_wiki/`，需要实时刷新时加 `--fresh`）。
2. **需要交互式页面浏览或脚本覆盖不到的页面时**：再用 Agent Browser / 侧边浏览器直接打开页面，只在当前任务所需范围内阅读。
3. **区分来源**：Blizzard 页面是官方公告；Overwatch Wiki 与灰机 Wiki 是社区资料，不称为 Blizzard 官方来源。
4. 详细用法、搜索与模式区分（Open Queue / 5v5 / 6v6 / Stadium）见 [`reference/wiki_guide.md`](reference/wiki_guide.md)。

### 代码即真相，文档按契约分层更新

- 项目的具体数值、英雄名单和规则实现**以 `app.ow` 为唯一真相**，不得把 `docs/` 中可能过时的数值当作当前实现。
- 日常英雄数值微调或机制改动**无需同步更新设计总览文档**，保持代码内注释准确即可；只有修改底层架构契约或用户显式要求时，才更新对应文档。
- 忽略各项目 `docs/archive/` 下的历史过程稿，除非用户明确追问历史背景。

## 目录约定

| 路径 | 用途 |
|---|---|
| `projects/<name>/` | Workshop 项目；通常含 `AGENTS.md`、`app.ow`、`docs/`（历史文档归档在 `docs/archive/`） |
| `reference/heroes/index.txt` | 中英文英雄名与 `overwatch.wiki` 页面映射索引 |
| `reference/mechanics/` | 通用机制参考资料 |
| `reference/patchs/` | 补丁索引 |
| `lang/docs/` | Workshop 语法、动作、条件、常量和引擎语义 |
| `lang/overwatch-workshop/` | 权威语法插件源码 |
| `scripts/` | 项目工具（如 `ow_patch.py`、`ow_wiki.py`、`element_counter.py`） |
| `tasks/` | 全局任务提示词 |
| `temp/` | 临时文件，不作为长期文档位置 |

读取项目子目录前，先检查并遵循其中的 `AGENTS.md`。

## Workshop 工作约定

- 先读目标项目的 `AGENTS.md` 和相关规则代码，再修改；不确定的动作签名、参数单位和重求值行为必须查 `lang/docs/` 或插件源码。
- 不要用其他编程语言的执行模型套用到 Workshop。持续规则的边沿触发、等待语义和重新求值以 `lang/docs/engine-principles.md` 为准。
- 数值结论要先确认参数语义和项目数值框架，再计算并与官方基准或目标血量比较；不要凭变量名、注释或“感觉”推断。
- 设计或调试时同时检查事件、状态、资源 ID 和清理边界，并确认 `app.ow` 自包含。
- 静态检查不等于游戏内验证；未在 Overwatch 中实际运行，不得声称完成游戏内验证。

## Git 提交约定

只有用户要求时才提交。

- 按逻辑改动拆分提交，不混合无关项目或文档、实现、测试等独立变更。
- 使用 Conventional Commits 和**具体中文标题**：`type(scope): 说明对象、机制与关键数值`。
- 标题避免“优化 AI”“同步文档”“更新代码”等空泛表述；重要数值尽量写成 `旧值 → 新值`。
- 非简单提交的正文按模块分节，说明实际触发方式、目标、持续时间、冷却、公式、清理条件、变量/子程序契约及删除或迁移内容。
- 文档提交指出具体章节和语义变化；测试提交说明场景、输入、预期、实际结果和失败处理。
- 提交前检查 `git status`、相关 diff 和近期历史；提交后检查 `git show --stat --oneline HEAD` 与工作区状态。

参考提交：`3b70a084cd67a72f4f2f4a0a74088e9d06a40e45`。

## 多 Agent 文件布局

| 路径 | 用途 |
|---|---|
| `AGENTS.md` | 全局唯一约定来源 |
| `.agents/skills/` | Agent Skill 的真实目录，只在这里编辑 |
| `.claude/skills` | 指向 `.agents/skills/` 的 Claude 兼容链接，不创建真实文件 |

新增全局约定时更新本文件；工具特有细节放在对应文件中，避免复制同一份规则。
