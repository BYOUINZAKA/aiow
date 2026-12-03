---
name: ngow-hero-design-summary
description: Use when summarizing, analyzing, or updating one NGOW hero's design in projects/NGOW/docs/design/heroes_overview.md from its app.ow implementation.
---

# NGOW 英雄设计总结

每次只处理**一个英雄**，以 `projects/NGOW/app.ow` 为唯一实现真相，先确认官方行为是否保留，再整理 NGOW 的叠加或替换改动。

## 1. 读取规范与核对资料

1. 阅读本技能下 `references/task-spec.md`（命名、标注与措辞规则）和 `references/examples.md`（格式范例）。
2. 运行 `python scripts/ow_wiki.py <英雄名>` 获取当前官方 5v5 **开放职责（Open Queue）** 基础血量、技能英文原名、按键与机制（切勿混用 6v6 或 Stadium 数值）。无法可靠确认官方资料时先询问用户，不凭记忆填充。
3. 在 `projects/NGOW/app.ow` 中同时核查该英雄的：
   - 顶部 `英雄 / 综合` 设置微调
   - `ca_sys_global_hp`、`a_sys_herotype`、`a_sys_init_count` 及职责被动规则的**当前数值**
   - 所有英雄专属规则、关联变量、状态机与清理路径（AI 规则无需写入设计文档）

## 2. 血量计算口径

按 `全局.ca_sys_global_hp` 与官方 Open Queue 基础血量计算最终值（重装取开放职责基础值，不含 5v5 职责限定 +150 补偿；多形态英雄分别列出）：

`最终血量 = Open Queue 基础值 × (1 + 百分比偏移) + ca_sys_global_hp 额外生命/护甲/护盾池`

文档中**只放最终结果表格**，不写推导过程。

## 3. 输出结构

写入 `projects/NGOW/docs/design/heroes_overview.md` 对应职责（`## 重装` / `## 输出` / `## 辅助`）下，并更新顶部目录：

```markdown
### 中文名（EnglishName）

#### 血量基础设计
<!-- compact 表格：仅列生命值、护甲、护盾、总血量；多形态分行 -->

#### 核心机制与设计思路
<!-- 改动意图、奖励行为、优势窗口与风险/代价 -->

#### 技能或机制标题
<!-- 四级标题，详见 references/task-spec.md 命名与标注规范 -->

#### 唯一职责：XX
<!-- 仅在存在对应职责被动时保留，数值必须回查 app.ow -->

#### 环境与强度分析
TODO
```

## 4. 写入前核查

- 所有数值已回查当前 `app.ow` 与动作文档（如治疗调整百分比、当前/最大生命值基准），无模糊形容词。
- 不暴露变量名、数组槽位、规则名或系统架构术语；`环境与强度分析` 正文仅保留 `TODO`。
- 官方未改动技能不列出；无重复英雄标题，顶部目录链接有效，格式与 `references/examples.md` 一致。
- 关键命名或机制意图不确定时先向用户提问，不擅自推测。
