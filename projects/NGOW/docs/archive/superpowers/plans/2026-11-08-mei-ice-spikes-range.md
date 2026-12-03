# 美 E 冰刺墙范围增强 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将美 E 冰刺墙的触发半径从 3.5 米扩大到 4.5 米，同步放大冰刺视觉并标明实际判定边界。

**Architecture:** 保留现有 `mei_ice_pos` 状态数组和 INIT 动态效果，只调整判定常量、五根冰刺的尺寸与位置，并在同一资源池管理下新增一个边界环，不改动技能伤害、冷却、持续时间或控制逻辑。

**Tech Stack:** Overwatch Workshop 单文件脚本（中文关键字）、Markdown 设计文档。

## Global Constraints

- 仅修改 `projects/NGOW/app.ow` 中美相关的既有规则与 `projects/NGOW/docs/design/heroes_overview.md` 的美 E 小节。
- 施放距离保持 25 米，持续 6 秒、冷却 16 秒，伤害、自疗、冰冻层数、推力和 Shift 冷却缩减均保持不变。
- 新增边界环必须注册到 `sys_default_status_pool`，标签为 `INIT`，英雄过滤为 `英雄(美)`。
- 项目没有自动化测试或构建系统，不新增测试脚手架；完成后执行静态引用与差异检查，游戏内视觉由用户导入验证。

---

### Task 1: 扩大冰刺判定并同步视觉

**Files:**
- Modify: `projects/NGOW/app.ow:2427-2440`
- Modify: `projects/NGOW/app.ow:3147-3176`
- Modify: `projects/NGOW/docs/design/heroes_overview.md:1220-1227`

**Interfaces:**
- Consumes: `事件玩家.mei_ice_pos[0]` 作为激活标记，`[1]` 作为地面中心，`[2]` 作为冰刺尺寸增幅。
- Produces: 4.5 米触发半径、0.30 最终冰刺尺寸、0.15 中间尺寸，以及由 INIT 资源池管理的 4.5 米边界环。

- [ ] **Step 1: 记录改动前静态检查**

使用 Grep 搜索 `mei_ice_pos`、两处 `<= 3.5` 和五条 `创建弹道效果`，确认所有目标均位于美 E 与其 INIT 视觉中，没有遗漏其他引用。

- [ ] **Step 2: 修改冰刺视觉与判定**

将五根冰刺的最终尺寸从 `0.23` 调整为 `0.30`，生长中间尺寸从 `0.115` 调整为 `0.15`；中央高度偏移从 `1.8` 调整为 `2.3`，四周水平/垂直偏移从 `1.27` 调整为 `1.63`，方向保持不变。

在五条 `创建弹道效果` 后加入：

```ow
创建效果(事件玩家.mei_ice_pos[0] != 空 ? 所有玩家(所有队伍) : 空, 环, 所在队伍(事件玩家), 事件玩家.mei_ice_pos[1], 4.5, 可见，位置和半径);
事件玩家.sys_default_status_pool[数量(事件玩家.sys_default_status_pool)] = 数组(全局.t_enum_effect, 最后创建的实体, 总计消耗时间, -1, 英雄(美), 自定义字符串("INIT"));
```

将 `美-E:冰刺墙-反弹敌人` 条件和来源选择中的两处 `相距距离(...) <= 3.5` 同步改为 `<= 4.5`。

- [ ] **Step 3: 同步美 E 设计文档**

在 Ice Spikes 小节明确写出：施放距离 25 米、触发半径 4.5 米、冰刺最终尺寸增幅 0.30，以及显示 4.5 米边界环；保留原有伤害、持续时间和冷却说明。

- [ ] **Step 4: 静态验证**

使用 Grep 确认旧的 `<= 3.5`、`0.115`、`0.23` 和冰刺偏移 `1.27` 不再残留于目标代码，确认两处新判定均为 `4.5`，边界环使用 `最后创建的实体` 注册资源池。使用 `git diff --check` 和 `git diff -- projects/NGOW/app.ow projects/NGOW/docs/design/heroes_overview.md` 检查空白错误和实际差异。

预期：只有美 E 的半径、视觉参数、边界环和对应文档发生变化；无法进行游戏内自动化验证，需用户导入 `app.ow` 检查冰刺大小、边界环和推离范围。
