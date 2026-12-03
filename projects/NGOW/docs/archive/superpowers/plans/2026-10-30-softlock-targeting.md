# NGOW 通用软锁定目标识别 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用固定 9 次射线检测实现 N 目标识别方案，并将 `zarya_e_target` 的全部现有引用迁移到通用的 `do_softlock_target` / `softlock_args` 接口。

**Architecture:** 新增同步子程序，在调用者玩家线程内执行。`softlock_args` 先保存 `[队伍, 最大距离]`，`[2]`–`[7]` 原地保存全部临时值，最后统一将整个变量覆盖为目标玩家，不使用 `sys_temp` 或其他临时变量。

**Tech Stack:** Overwatch Workshop 单文件脚本，中文关键字，无外部依赖。

## Global Constraints

- 仅修改 `projects/NGOW/app.ow` 与相关项目文档，不引入构建系统、依赖或测试脚手架。
- 保留调用方原有 30 米距离和技能效果；只改变共享目标识别及其现有引用。
- 每次调用固定 9 次射线检测，不保存逐目标命中计数。
- 不执行 Git 提交；当前环境不能宣称完成游戏内验证。

---

### Task 1: 实现通用目标识别并迁移调用方

**Files:**
- Modify: `projects/NGOW/app.ow`
- Modify: `projects/NGOW/docs/variable-reference.md`

**Interfaces:**
- Consumes: `事件玩家.softlock_args = 数组(所在队伍(事件玩家), 30)`。
- Produces: 子程序 `do_softlock_target`；返回后的 `事件玩家.softlock_args` 为目标玩家或 `空`。

- [ ] **Step 1: 运行失败静态契约**

Run:

```bash
PYTHONIOENCODING=utf-8 py - <<'PY'
from pathlib import Path
s = Path('projects/NGOW/app.ow').read_text(encoding='utf-8')
required = [
    '68: softlock_args', '6: do_softlock_target',
    '规则("系统-软锁定目标识别")',
    'While(事件玩家.softlock_args[6] < 8);',
    '事件玩家.mei_e_pos[0] = 事件玩家.softlock_args;',
    '事件玩家.brigitte_demage_record[2].sys_softirq[17] += 15;',
    '事件玩家.softlock_args.sys_softirq[22] = 数组(事件玩家);'
]
missing = [x for x in required if x not in s]
assert not missing, f'missing: {missing}'
assert s.count('调用子程序(do_softlock_target);') == 4
assert 'zarya_e_target' not in s
PY
```

Expected: FAIL，提示缺少子程序、变量和调用方适配。

- [ ] **Step 2: 声明变量和子程序**

将玩家变量 68 改为 `softlock_args`，在子程序列表增加 `6: do_softlock_target`，并新增：

```ow
规则("系统-软锁定目标识别")
{
    事件
    {
        子程序;
        do_softlock_target;
    }

    动作
    {
        事件玩家.softlock_args[2] = 事件玩家.softlock_args[1];
        事件玩家.softlock_args[3] = 已过滤的数组(所有存活玩家(事件玩家.softlock_args[0]), 事件玩家 != 当前数组元素 && 相距距离(眼睛位置(事件玩家), 当前数组元素) <= 事件玩家.softlock_args[2]);
        事件玩家.softlock_args[4] = 数组(射线命中玩家(眼睛位置(事件玩家), 眼睛位置(事件玩家) + 面朝方向(事件玩家) * 事件玩家.softlock_args[2], 事件玩家.softlock_args[3], 事件玩家, 假));
        事件玩家.softlock_args[6] = 0;
        While(事件玩家.softlock_args[6] < 8);
            事件玩家.softlock_args[5] = 地图矢量(数组(矢量(角度的正切值(-0.5), 0, 1), 矢量(角度的正切值(0.5), 0, 1), 矢量(角度的正切值(-1), 0, 1), 矢量(角度的正切值(1), 0, 1), 矢量(0, 角度的正切值(0.5), 1), 矢量(0, 角度的正切值(-0.5), 1), 矢量(0, 角度的正切值(1), 1), 矢量(0, 角度的正切值(-1), 1))[事件玩家.softlock_args[6]], 事件玩家, 旋转);
            事件玩家.softlock_args[4] = 添加至数组(事件玩家.softlock_args[4], 射线命中玩家(眼睛位置(事件玩家), 眼睛位置(事件玩家) + 事件玩家.softlock_args[5] * 事件玩家.softlock_args[2], 事件玩家.softlock_args[3], 事件玩家, 假));
            事件玩家.softlock_args[6] += 1;
        End;
        事件玩家.softlock_args[7] = 已过滤的数组(事件玩家.softlock_args[3], 数组包含(事件玩家.softlock_args[4], 当前数组元素) && 矢量间夹角(面朝方向(事件玩家), 方向(眼睛位置(事件玩家), 当前数组元素)) <= 15);
        If(数量(事件玩家.softlock_args[7]) > 0);
            事件玩家.softlock_args = 首个(已排序的数组(事件玩家.softlock_args[7], 相距距离(眼睛位置(事件玩家), 当前数组元素)));
        Else;
            事件玩家.softlock_args = 首个(已排序的数组(事件玩家.softlock_args[3], 相距距离(眼睛位置(事件玩家), 当前数组元素) * 角度的正弦值(矢量间夹角(面朝方向(事件玩家), 方向(眼睛位置(事件玩家), 当前数组元素)))));
        End;
    }
}
```

- [ ] **Step 3: 迁移全部现有引用**

四个调用方均先执行：

```ow
事件玩家.softlock_args = 数组(所在队伍(事件玩家), 30);
调用子程序(do_softlock_target);
```

随后：美立即使用 `事件玩家.mei_e_pos[0] = 事件玩家.softlock_args;` 转存目标；布丽吉塔立即写入 `brigitte_demage_record[2]`，对该专有位置执行空值/存活检查，等待后通过 `brigitte_demage_record[2].sys_softirq[17] += 15;` 标记，不再跨等待读取共享返回值；查莉娅无等待，继续执行原无敌目标回退及 `sys_softirq[22]` 标记；禅雅塔效果位置直接读取 `softlock_args`。清除全部 `zarya_e_target` 引用，并在 `variable-reference.md` 更新变量与子程序表。血律 E 在目标存活时立即为队友增加 `0.25` 的 `t_enum_drain` 和最终伤害 `110%` 的伤害调整，两项均在血律本人资源池中登记 2.5 秒，不跨等待使用共享返回值。

- [ ] **Step 4: 重跑契约和结构检查**

重跑 Step 1，Expected: PASS。检查括号、控制流、变量与子程序引用，确认子程序内无 `等待`，运行 `git diff --check -- projects/NGOW` 和 `git status --short --untracked-files=all -- projects/NGOW`，不得生成临时测试文件。

### Task 2: 游戏内端到端验收

**Files:**
- Verify: `projects/NGOW/app.ow`

**Interfaces:**
- Consumes: Task 1 的通用目标识别脚本。
- Produces: 美、布丽吉塔、查莉娅、血律的目标选择与原有技能效果验证结果，以及血律 E 的 2.5 秒吸血和增伤。

- [ ] **Step 1: 检查近远重叠和 15° 边界**

分别使用四个英雄，在近远重叠队友之间瞄准较远目标，再瞄准偏离视线中心但处于 15° 内外的队友。预期 N 门控内取最近命中目标，空集合使用原 E 回退；布丽吉塔护甲标记和查莉娅无敌目标回退仍生效。

- [ ] **Step 2: 检查空目标和其他机制**

在没有可识别队友时确认不会引入新增报错或持续效果；检查美寒冰盾、布丽吉塔发甲、查莉娅 E 的既有治疗、效果、助攻和软中断行为未被修改。血律 E 只给存活队友添加 0.25 吸血和最终伤害 110%，两项均在 2.5 秒后由资源池回收，原“被动:生命易伤”不再触发。当前环境无法启动守望先锋，此任务需用户在游戏内完成。
