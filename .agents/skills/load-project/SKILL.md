---
name: load-project
description: Use when reading, analyzing, or modifying Overwatch Workshop projects under projects/, including mechanics, bugs, rules, and project documentation. Invoke as /load-project <项目名称> <目标描述>。
---

# 加载 Workshop 项目

围绕用户目标读取必要上下文，不要为了“完整加载”通读整个仓库。

## 工作流程

### 1. 建立上下文

1. 读取根 `AGENTS.md`，再检查 `projects/<项目>/AGENTS.md`。
2. 阅读 `projects/<项目>/app.ow` 中与目标相关的规则，以及相关 `docs/`、`tasks/`。
3. 按需查阅语言资料：
   - `lang/docs/syntax-basics.md`：基础语法
   - `lang/docs/engine-principles.md`：边沿触发、等待、求值与类型语义
   - `lang/docs/actions-reference.md`、`conditions-reference.md`、`constants-reference.md`：函数与常量
   - `lang/docs/patterns-and-templates.md`：常见模式
   - `lang/overwatch-workshop/`：文档不足时的权威定义
4. 涉及英雄官方机制时，按 `reference/wiki_guide.md` 在线核对；本地 `reference/heroes/<英雄>/` 仅作为快照。不要为分析任务自动同步本地资料。

文件查找未命中时，尝试中英文、别名、大小写等合理命名变体，并用内容搜索反向定位；不要凭一次空结果断言文件或规则不存在。

### 2. 阅读代码

- 按规则名、事件、条件、动作定位逻辑，并同时读取相关变量定义、系统设置和清理规则。
- Workshop 是官方机制上的叠加层；先判断官方行为是否保留，再描述附加效果。
- 不确定的动作必须核对签名、参数顺序、单位、目标、求值方式和生命周期。注释与变量名只表达作者意图，不能替代定义。
- 持续规则是边沿触发，不是每帧循环；事件调度、等待和 Reevaluation 以引擎文档为准。
- 涉及生命值、伤害或治疗时，先读项目数值框架，确认官方默认值、缩放和自定义生命池的关系。
- 得出“死代码”“永不触发”等结论前，重新检查动态求值、跨规则信号、延迟执行和事件绑定。

### 3. 核对数值

1. 确认每个数值的来源、类型和公式。
2. 列出必要算式，区分直击/范围、固定值/百分比、多段叠加/替换。
3. 涉及“秒杀、打残、阈值、溢出”时，与目标血量做明确减法，并检查反例和边界。
4. 血量或官方基准不确定时在线查证，不凭记忆补齐。

### 4. 执行与交付

- 查找：给出准确文件和行号。
- 分析：区分代码事实、推算和未验证假设。
- 修改：使用中文 `.ow` 关键字，并同步受影响文档和注释。
- 设计：说明官方机制与附加层的关系，以及关键取舍。
- 验证：完成项目已有的检查；静态检查不能表述为游戏内验证。

进度说明保持简短，最终回答直接对应用户目标。
