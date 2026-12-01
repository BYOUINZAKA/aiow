---
name: workshop-coding
description: Use when analyzing, writing, optimizing, reviewing, or discussing Overwatch Workshop `.ow` code, rules, conditions, actions, subroutines, HUDs, abilities, or game-mode logic.
---

# Workshop 编码

本 Skill 只规定项目工作方式；具体语法以仓库参考资料为准。

## 按需读取

| 资料 | 用途 |
|---|---|
| `lang/docs/syntax-basics.md` | 处理 `.ow` 前确认基础语法 |
| `lang/docs/engine-principles.md` | 触发、等待、重新求值、线程和类型语义 |
| `lang/docs/actions-reference.md` | 动作签名、参数、默认值和副作用 |
| `lang/docs/conditions-reference.md` | 条件与值函数 |
| `lang/docs/constants-reference.md` | 英雄、地图、按钮、状态等常量 |
| `lang/docs/patterns-and-templates.md` | 项目惯用模式 |
| `lang/overwatch-workshop/src/web/model.ts` | 文档无法回答时的权威数据模型 |

只读当前任务需要的部分；遇到不确定函数时即时反查，不凭其他语言经验猜测。

## 项目约定

- 使用中文关键字，并匹配目标文件的命名、变量和结构风格。
- 优先直接赋值：`全局.变量 = 值;`、`事件玩家.变量 = 值;`；需要时使用 `+=`、`-=`。
- 控制流、循环、等待和子程序严格按文档参数数量书写。
- 字符串占位符使用 `{0}`、`{1}`。
- 创建实体、HUD 或持续效果后，按项目现有模式保存对应 ID，并明确清理条件。
- Workshop 默认叠加官方行为；需要替换官方机制时，必须有明确的禁用、清除或覆盖逻辑。

## 自查

- 动作和条件的签名、参数顺序、百分比基准、单位是否经过核对。
- 持续规则是否按边沿触发理解；是否错误地把条件块当作每帧循环。
- 最后参数的 Reevaluation、可见对象和目标是否符合预期。
- 循环是否包含步长，`等待直到` 是否包含超时，语句分号与块结构是否完整。
- 临时效果、伤害调整、生命池、文本和实体是否有生命周期与清理路径。
- 修改是否破坏官方叠加行为，相关注释和文档是否仍准确。
- 已运行项目现有检查；未实际导入 Overwatch 时，不声称游戏内验证通过。
