# 美 S 冰晶风暴重构 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 保留美的官方急冻，在持续期间附加从 4 米扩张到 8 米的范围伤害、冰冻累积与渐进减速，完整替换旧寒冰盾。

**Architecture:** 美玩家规则以 0.2 秒为结算周期，将 `数组(美本人, 当前 Index)` 写入敌人的 `sys_softirq[8]`，以快照避免异步处理时读到已变化的计数。受击玩家规则直接结算明文伤害与冰冻，通过快照 `% 5` 判断是否新增减速层，通过快照 `% 3` 生成动态标签并轮转刷新三条独立记录。判定半径和范围环共用 `4 + Index × 0.2`，随 Index 从 4 米扩张到 8 米。

**Tech Stack:** Overwatch Workshop 单文件脚本（中文关键字）、Markdown 设计文档。

## Global Constraints

- 官方急冻无敌、回血、回弹药和持续时间保持不变，玩家主动取消不由 Workshop 禁止；冷却按实际持续时长返还。
- `args_mei` 全部弃用并删除，Q、E、S 和 AI 中的数值均直接写明文。
- 初始半径为 4 米，每跳增加 0.2 米，即每秒扩张 1 米，4 秒达到 8 米；视线检测为 `关闭`，中心为 `眼睛位置(事件玩家)`。
- 每 0.2 秒造成 14 点伤害并增加 1 冰冻点，即 70 DPS、5 点/秒。
- 最终冷却为 `8 + 实际持续秒数`，最多返还 4 秒，完整 4 秒保持 12 秒；冷却下限通过两层 `较大(0, ...)` 防止负数。
- 仅使用 `mei_s_timer[2]` 保存原始结算 Index，不再单独维护轮转索引；`Index % 5 == 0` 时新增一层减速，最多三层共 30%。
- 通过快照 `Index % 3` 生成 `Mei Cryo Storm Slow {0}` 动态标签，刷新对应记录的 1.25 秒持续时间；每条记录每 0.6 秒轮到一次。
- `i_sys_speed` 只在新增独立减速层时扣除 10，刷新记录不重复修改；资源回收按各条记录的 -10 逐层恢复。
- 不修改既有其他英雄和系统改动，不创建提交；项目无自动化测试，执行静态检查，游戏内效果由用户验证。

---

### Task 1: 替换美 S 机制并同步文档

**Files:**
- Modify: `projects/NGOW/app.ow` 的美变量声明、INIT、Q、E、S、清理与 AI 规则
- Modify: `projects/NGOW/docs/design/heroes_overview.md` 的美核心机制、E 联动和 S 小节
- Modify: `projects/NGOW/docs/variable-reference.md` 的美参数与变量说明

**Interfaces:**
- Consumes: `sys_softirq[8] = 数组(美玩家, 当前 Index)`，其中 `[0]` 为伤害与冰冻来源，`[1]` 为发送时的跳数快照。
- Produces: 最多三条 `Mei Cryo Storm Slow {0}` 移速记录，每条负载为 `数组(目标玩家, -10)`。

- [ ] **Step 1: 展开全部美参数**

删除 `args_mei` 的声明和初始化，将 Q、E、S 和 AI 中的参数引用全部展开为明文。

- [ ] **Step 2: 用冰晶风暴替换旧 S 规则组**

主规则先将 `mei_s_timer[2]` 清零，再创建跟随玩家的范围环，以 `Mei Cryo Storm` 标签注册到资源池。范围环使用 `位置和半径` 重估，每跳判定与视觉共用：

```ow
4 + 事件玩家.mei_s_timer[2] * 0.2
```

每跳按当前半径发送：

```ow
已过滤的数组(范围内玩家(眼睛位置(事件玩家), 4 + 事件玩家.mei_s_timer[2] * 0.2, 对方队伍(所在队伍(事件玩家)), 关闭), 存活(当前数组元素)).sys_softirq[8] = 数组(事件玩家, 事件玩家.mei_s_timer[2]);
```

随后递增 `mei_s_timer[2]` 并等待 0.2 秒。循环内使用 `等待(0.2, 无视条件)`，确保提前结束急冻也会退出循环并执行后续清理。循环结束后通过 `do_refresh_status_pool` 将范围环标记为待回收。

命中规则直接造成 14 伤害、增加 1 冰冻点。通过快照 `[1] % 5 == 0` 判断是否新增层，通过 `[1] % 3` 生成动态标签；不足三层时扣除 10 点 `i_sys_speed` 并新增记录，每跳仅刷新对应编号的 1.25 秒持续时间。

- [ ] **Step 3: 清理旧状态并更新 AI**

删除旧 `mei_e_pos`，不引入额外临时变量；英雄清理规则只保留 `mei_ice_pos` 清理。`美-AI-冰晶风暴-取消` 只处理提前取消：AI 正在急冻、标准化生命值大于 0.9、当前弹药大于最大弹药的 75%，且 `全局.random < 0.8` 时执行 `取消主要动作`，不再负责自动开启 S。

- [ ] **Step 4: 同步文档**

将美核心描述改为“官方急冻保留并叠加冰晶风暴”；S 小节记录 4→8 米扩张、范围伤害、冰冻累积、三条独立减速记录及快照轮转刷新方式。变量说明删除 `args_mei`，并补充 `mei_s_timer[2]` 的用途。

- [ ] **Step 5: 静态验证**

确认 `args_mei`、旧寒冰盾、临时变量和 `mei_s_timer[3]` 无残留；确认软中断包含来源与 Index 快照，命中规则不再读取来源玩家的实时计数；确认判定和范围环均使用 `4 + Index × 0.2`，第 0/5/10/20 跳分别为 4/5/6/8 米。运行 `git diff --check`，预期退出码 0。游戏内重点验证提前取消 S 后伤害停止、范围环与命中半径同步扩张、后进场敌人从 10% 开始减速、三条记录到期后移速逐层恢复，以及完整 S 累积 20 冰冻点。
