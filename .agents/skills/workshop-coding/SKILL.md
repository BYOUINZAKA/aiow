---
name: workshop-coding
description: Use when reading, analyzing, debugging, writing, optimizing, or reviewing Overwatch Workshop projects and `.ow` code under projects/, including rules, conditions, actions, subroutines, HUDs, abilities, and numerical balance logic.
---

# Workshop 读写与编码

通用仓库原则见根 `AGENTS.md`，此处只列 `.ow` 项目读写、定位、编码与自查流程。

## 1. 上下文与定位

1. 若目标位于 `projects/<项目>/`，先读 `projects/<项目>/AGENTS.md`（若存在），再直接检索 `app.ow` 相关规则、变量声明、系统设置与清理规则；不要为“完整加载”通读整个仓库或 `docs/archive/`。
2. 搜索未命中时尝试中英文、常用别名与大小写变体，并用内容关键字反向定位；避免凭一次空结果断言规则不存在。
3. 核对官方英雄血量/技能/威能时运行 `python scripts/ow_wiki.py <英雄名>`（具体用法见 `reference/wiki_guide.md`）。

## 2. 按需查阅语言资料

| 资料 | 用途 |
|---|---|
| `lang/docs/syntax-basics.md` | 基础语法 |
| `lang/docs/engine-principles.md` | 边沿触发、等待、重新求值、线程与类型语义 |
| `lang/docs/actions-reference.md` | 动作签名、参数顺序、默认值与副作用 |
| `lang/docs/conditions-reference.md` | 条件与值函数 |
| `lang/docs/constants-reference.md` | 英雄、地图、按钮、状态等常量 |
| `lang/docs/patterns-and-templates.md` | 项目惯用模式 |
| `lang/overwatch-workshop/src/web/model.ts` | 文档未覆盖时的权威定义 |

不确定的动作/条件必须即时反查，不凭注释、变量名或其他编程语言习惯猜测。

## 3. 编码约定与数值核对

- 使用中文关键字，匹配目标文件的命名、变量与注释风格；优先直接赋值（`全局.变量 = 值;`、`事件玩家.变量 = 值;`）及 `+=` / `-=`。
- 字符串占位符使用 `{0}`、`{1}`；控制流、循环、等待和子程序严格按文档参数数量书写。
- 涉及“秒杀、打残、阈值、溢出”等数值结论时，确认来源、公式与项目数值框架，列出算式与目标血量做明确减法，并检查边界与反例。
- 得出“死代码”“永不触发”结论前，先复核动态求值、跨规则信号、延迟执行与事件绑定。

## 4. 修改前自查

- 动作/条件的签名、参数顺序、百分比基准与单位是否已核对。
- 持续规则是否按边沿触发理解，而非当作每帧循环。
- 末位参数的 Reevaluation、可见对象与目标是否符合预期。
- 循环是否带步长与 `等待` 让出，`等待直到` 是否带超时，分号与块结构是否完整。
- 临时效果、HUD、伤害/治疗调整、生命池、按钮禁用是否接入项目生命周期清理路径。
- 官方行为是保留叠加还是显式替换；仅按项目 `AGENTS.md` 边界更新受影响的架构文档或注释。
