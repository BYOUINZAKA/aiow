# 指向性技能目标验证项目 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 创建可导入游戏的 `app.ow`，自动执行布丽吉塔 E 多轮机器人测试并以治疗事件记录实际目标。

**Architecture:** 单条全局主控规则驱动轮次状态机；生成、施法、日志和清理分别由子程序承担。两条玩家规则分别采集技能施放与布丽吉塔 E 治疗真值，当前以候选 K 输出预测目标，并对照 H/I/J/K/L/M/N 准确率。

**Tech Stack:** Overwatch Workshop 单文件脚本，中文关键字，无外部依赖。

## Global Constraints

- 实施代码仅创建 `projects/target_test/app.ow`；不引入构建系统、依赖或测试脚手架。
- 默认 100 轮、4 个随机英雄目标，轮次上限 500；目标 1 血；使用官方布丽吉塔 E，不添加替代治疗。
- 每条 `自定义字符串` 仅使用 `{0}`–`{2}`，更多信息用嵌套字符串。
- 每轮必须有超时、日志、击杀和机器人移除；最终显示静态完成 HUD。
- 不执行 Git 提交；当前环境不能宣称完成游戏内验证。

## 实施修订

当前交付以 `projects/target_test/app.ow` 为准。游戏内反馈后，实施已改为：按队伍 1 空余栏位限制目标数；从安全原点生成并等待实体句柄就绪；部分生成失败时记录警告并继续，只有施法者缺失或目标少于 2 个才跳过当前轮次；初始化与每轮清理均覆盖未登记机器人；新增 `SLOTS`、`SPAWN_OK` 和详细 `SPAWN_FAIL` 日志。后续日志确认 `For` 终止值不包含在循环内，已修正轮次与数组遍历终点；每次施法前重新置 1 血并记录 `PRIME`，等待全部目标非满血后才允许施法；布丽吉塔治疗真值保留 `事件技能 == 按钮(技能2)` 过滤。当前另已接入 `identify_target`，用 `CAND_A`–`CAND_E` 对照视角、准星、射线、纯夹角及距离×夹角正弦五种候选，并加入直接目标、空中目标和重叠目标场景。第二轮将识别移至按键指令前并记录 `VIEW_RAW`。第三轮依据对照结果将暂定预测器改为候选 C（射线），并加入逐目标 `METRIC` 日志。随后按需求改为真正的随机场景：每个目标在施法者视野锥形内随机角度、距离和高度，每轮随机瞄准对象并加入小幅扰动；不再把双方均为空计为匹配。随机日志随后证明 B/C 均会误判，T1/T2 因此改为角度接近、距离不同的随机重叠目标。30 轮对照结果为 C 28/30、E 19/30、B 18/30、D 17/30，当前暂定预测器改回从 `眼睛位置` 发射的 C，额外脚部原点候选已撤销。后续加入 8 个预设轮次：R1–R4 复现原 R20 及瞄准衍生场景，R5–R8 复现原 R25 及衍生场景，R9 起继续随机近远重叠场景，以集中分析 C 的剩余误判。预设结果表明中心射线存在漏判和优先级误判，因此新增候选 F：从眼睛位置发射中心及上下左右共 9 条射线，按目标命中次数排序并以距离打破平局，记录 `MULTI` 与 `CAND_F`。F 证明命中计数与全零最近目标回退均不可靠后，新增 G：C 有命中时使用 C，否则回退到 B，并将 G 作为暂定预测器，记录 `CAND_G`。为排除框架时序问题，识别已移回 `正在使用技能 2` 事件；瞄准后必须等待角度差不超过 0.05°，并新增 `AIM_READY` 与 `FACES`，分别记录按键、实际施法和治疗生效时的朝向。随后延长各阶段稳定等待：整批就位 1 秒、瞄准后稳定 0.5 秒、日志后 0.3 秒、击杀后 0.5 秒、轮次间隔 0.75 秒；技能按键仍保持 0.2 秒，避免额外施放；单体生成后的 0.5 秒等待用于让强制位置先生效，避免后续机器人叠在同一原点，已恢复。新增 H/I/J 三种“锁定范围内最近目标”方案：H 合并中心与多射线命中集合，I 使用原始集合，J 要求至少两次命中，空集合均回退到 G；H 为暂定预测器。新增 K：有多射线命中集合时取最近目标，空集合时回退到 E，并将 K 作为暂定预测器，记录 `CAND_K`，用于解决空集合时 G 的误判。准确率汇总曾扩展为 A–K。最新三批历史结果共 89 次有效施法：A 0/89、B 59/89、C 70/89、D 36/89、E 50/89、F 62/89、G 75/89、H 86/89、I 81/89、J 83/89；K 仅参加最近一批，为 30/30。现淘汰 A–G，仅保留 H/I/J/K，H/I/J 的空集合回退统一从 G 改为原 E 的距离×夹角正弦排序，K 继续作为暂定预测器。A–G 的变量、计算、日志与计分全部移除，`MULTI`、`UNION` 和中心射线仍保留用于 H/K。默认轮次改为 100、上限改为 500；目标英雄改为 `数组随机取值(从数组中移除(全部英雄, 所用英雄(全局.caster)))`，施法者与治疗真值仍限定布丽吉塔。test1 的 90 轮随机英雄实测为 H/K 76/90、I 74/90、J 75/90，90 次治疗与清理均正常；T2 真值仍为 0。基于该日志离线回放，新增 L（`UNION > 0 && eyeAngle <= 3°`）、M（`MULTI > 0 && eyeAngle <= 3°`）、N（`UNION > 0 && angle <= 15°`），三者集合内均取最近目标、空集合回退到原 E，回放分别为 84/90、83/90、83/90。回放只用于筛选，K 继续作为 `PRED` 基线，汇总扩展为 H/I/J/K/L/M/N。下文 Task 1 的代码块保留初始实施快照，不再作为当前交付物复制来源。

---

### Task 1: 创建完整 Workshop 验证脚本

**Files:**
- Create: `projects/target_test/app.ow`
- Reference: `projects/target_test/docs/superpowers/specs/2026-10-28-target-test-design.md`
- Reference: `lang/docs/actions-reference.md`
- Reference: `lang/docs/conditions-reference.md`

**Interfaces:**
- Consumes: `生成机器人(...)`、`玩家受到治疗`、`正在使用技能 2(...)`、`地图工坊设置整数(...)`、`地图工坊设置实数(...)`。
- Produces: 全局子程序 `spawn_caster`、`spawn_targets`、`cast_skill`、`log_round`、`cleanup_round`；日志字段 `actual`、`id`、`PRED`、`MATCH`、`CAST`、位置和眼睛位置。

- [ ] **Step 1: 运行前置静态契约，确认因交付物不存在而失败**

Run:

```bash
py - <<'PY'
from pathlib import Path
p = Path('projects/target_test/app.ow')
s = p.read_text(encoding='utf-8')
required = ['规则("主控-轮次编排")', '规则("真值-布丽吉塔E治疗")', '生成机器人(英雄(布丽吉塔)', '设置玩家生命值(全局.current_bot, 1)', '记入查看器(', '移除机器人(']
missing = [token for token in required if token not in s]
assert not missing, f'missing: {missing}'
PY
```

Expected: FAIL，`FileNotFoundError`，因为 `app.ow` 尚未创建。

- [ ] **Step 2: 写入完整实现**

Create `projects/target_test/app.ow` with:

```ow
变量
{
	全局:
		0: phase
		1: round
		2: round_limit
		3: target_count
		4: heal_timeout
		5: origin
		6: yaw
		7: caster
		8: targets
		9: actors
		10: actual_target
		11: predicted_target
		12: heal_amount
		13: heal_skill
		14: cast_observed
		15: command_time
		16: cast_time
		17: heal_time
		18: index
		19: spawn_pos
		20: current_bot
		21: layout
		22: status_hud
		23: actual_id
		24: cleanup_remaining

	玩家:
		0: test_role
		1: test_id
}

子程序
{
	0: spawn_caster
	1: spawn_targets
	2: cast_skill
	3: log_round
	4: cleanup_round
}

规则("主控-轮次编排")
{
	事件
	{
		持续 - 全局;
	}

	条件
	{
		游戏正在进行中 == 真;
	}

	动作
	{
		全局.phase = 0;
		全局.round_limit = 地图工坊设置整数(自定义字符串("目标选择测试"), 自定义字符串("轮次数"), 6, 1, 10, 0);
		全局.target_count = 地图工坊设置整数(自定义字符串("目标选择测试"), 自定义字符串("队友机器人数"), 4, 2, 4, 1);
		全局.heal_timeout = 地图工坊设置实数(自定义字符串("目标选择测试"), 自定义字符串("治疗等待超时秒数"), 4, 1, 10, 2);
		全局.layout = 数组(矢量(0, 0, 8), 矢量(-1.5, 0, 9), 矢量(1.5, 0, 10), 矢量(0.75, 3.5, 11));
		启用查看器录制;
		消除所有HUD文本;
		创建HUD文本(所有玩家(所有队伍), 自定义字符串("目标选择测试"), 空, 全局.phase == 99 ? 自定义字符串("全部测试结束，请导出查看器日志") : 自定义字符串("轮次 {0}/{1} 阶段 {2}", 全局.round, 全局.round_limit, 全局.phase), 顶部, 0, 颜色(白色), 颜色(白色), 颜色(白色), 可见和字符串, 始终可见);
		全局.status_hud = 上一个文本ID;
		记入查看器(自定义字符串("START rounds={0} targets={1} timeout={2}", 全局.round_limit, 全局.target_count, 全局.heal_timeout));
		等待(2, 无视条件);
		For 全局变量(round, 1, 全局.round_limit, 1);
			全局.phase = 1;
			全局.caster = 空;
			全局.targets = 空数组;
			全局.actors = 空数组;
			全局.actual_target = 空;
			全局.predicted_target = 空;
			全局.actual_id = -1;
			全局.heal_amount = -1;
			全局.heal_skill = 空;
			全局.cast_observed = 假;
			全局.command_time = -1;
			全局.cast_time = -1;
			全局.heal_time = -1;
			全局.origin = 最近的可行走位置(首个(重生点(队伍1))) + 矢量(0, 0.5, 0);
			全局.yaw = 随机实数(0, 360);
			调用子程序(spawn_caster);
			调用子程序(spawn_targets);
			If(!实体存在(全局.caster) || 数量(全局.targets) != 全局.target_count);
				记入查看器(自定义字符串("R{0} SETUP_FAIL caster={1} targets={2}", 全局.round, 实体存在(全局.caster), 数量(全局.targets)));
				全局.phase = 4;
				调用子程序(cleanup_round);
				中断;
			End;
			等待(0.5, 无视条件);
			全局.phase = 2;
			全局.command_time = 总计消耗时间;
			调用子程序(cast_skill);
			等待直到(全局.phase == 3, 全局.heal_timeout);
			If(全局.phase != 3);
				全局.phase = 3;
			End;
			调用子程序(log_round);
			全局.phase = 4;
			调用子程序(cleanup_round);
			等待(0.25, 无视条件);
		End;
		全局.phase = 99;
		记入查看器(自定义字符串("DONE t={0}", 总计消耗时间));
		消除HUD文本(全局.status_hud);
		创建HUD文本(所有玩家(所有队伍), 自定义字符串("目标选择测试"), 空, 自定义字符串("全部测试结束，请导出查看器日志"), 顶部, 0, 颜色(白色), 颜色(白色), 颜色(绿色), 全部禁用, 始终可见);
	}
}

规则("插件-生成施法者")
{
	事件
	{
		子程序;
		spawn_caster;
	}

	动作
	{
		生成机器人(英雄(布丽吉塔), 队伍1, -1, 全局.origin, 与此角度的相对方向(全局.yaw, 0));
		全局.caster = 最后创建的实体;
		If(实体存在(全局.caster));
			全局.caster.test_role = 0;
			全局.caster.test_id = 0;
			全局.actors = 数组(全局.caster);
			开始为机器人强制设置名称(全局.caster, 自定义字符串("CASTER"));
			隐藏消灭提示(全局.caster);
			开始强制设置玩家位置(全局.caster, 全局.origin, 假);
			设置朝向(全局.caster, 与此角度的相对方向(全局.yaw, 0), 至地图);
			设置引力(全局.caster, 0);
			设置状态(全局.caster, 空, 定身, 9999);
			设置技能冷却(全局.caster, 按钮(技能2), 0);
			等待直到(存活(全局.caster), 1);
			等待(0.1, 无视条件);
		End;
	}
}

规则("插件-生成目标")
{
	事件
	{
		子程序;
		spawn_targets;
	}

	动作
	{
		For 全局变量(index, 0, 全局.target_count - 1, 1);
			If(实体存在(全局.caster));
				全局.spawn_pos = 地图矢量(全局.layout[全局.index], 全局.caster, 旋转并转换);
				生成机器人(英雄(卡西迪), 队伍1, -1, 全局.spawn_pos, 方向(全局.spawn_pos, 全局.origin));
				全局.current_bot = 最后创建的实体;
				If(实体存在(全局.current_bot) && !数组包含(全局.actors, 全局.current_bot));
					全局.current_bot.test_role = 1;
					全局.current_bot.test_id = 全局.index + 1;
					全局.targets = 添加至数组(全局.targets, 全局.current_bot);
					全局.actors = 添加至数组(全局.actors, 全局.current_bot);
					开始为机器人强制设置名称(全局.current_bot, 自定义字符串("T{0}", 全局.current_bot.test_id));
					隐藏消灭提示(全局.current_bot);
					开始强制设置玩家位置(全局.current_bot, 全局.spawn_pos, 假);
					设置引力(全局.current_bot, 0);
					设置状态(全局.current_bot, 空, 定身, 9999);
					等待直到(存活(全局.current_bot), 1);
					设置玩家生命值(全局.current_bot, 1);
					等待(0.1, 无视条件);
				Else;
					记入查看器(自定义字符串("R{0} SPAWN_FAIL target={1}", 全局.round, 全局.index + 1));
				End;
			End;
		End;
	}
}

规则("插件-释放技能")
{
	事件
	{
		子程序;
		cast_skill;
	}

	动作
	{
		开始按下按钮(全局.caster, 按钮(技能2));
		等待(0.2, 无视条件);
		停止按下按钮(全局.caster, 按钮(技能2));
	}
}

规则("采集-技能释放与预测预留")
{
	事件
	{
		持续 - 每名玩家;
		双方;
		布丽吉塔;
	}

	条件
	{
		全局.phase == 2;
		事件玩家 == 全局.caster;
		全局.cast_observed != 真;
		正在使用技能 2(事件玩家) == 真;
	}

	动作
	{
		全局.cast_observed = 真;
		全局.cast_time = 总计消耗时间;
		全局.predicted_target = 空;
	}
}

规则("真值-布丽吉塔E治疗")
{
	事件
	{
		玩家受到治疗;
		双方;
		全部;
	}

	条件
	{
		全局.phase == 2;
		治疗者 == 全局.caster;
		事件玩家.test_role == 1;
		所用英雄(治疗者) == 英雄(布丽吉塔);
		事件技能 == 按钮(技能2);
	}

	动作
	{
		全局.actual_target = 事件玩家;
		全局.actual_id = 事件玩家.test_id;
		全局.heal_amount = 事件治疗;
		全局.heal_skill = 事件技能;
		全局.heal_time = 总计消耗时间;
		全局.phase = 3;
	}
}

规则("插件-写入轮次日志")
{
	事件
	{
		子程序;
		log_round;
	}

	动作
	{
		记入查看器(自定义字符串("R{0} RESULT {1} {2}", 全局.round, 实体存在(全局.actual_target) ? 自定义字符串("HEAL") : 自定义字符串("TIMEOUT"), 自定义字符串("actual={0} id={1} amount={2}", 全局.actual_target, 全局.actual_id, 全局.heal_amount)));
		记入查看器(自定义字符串("R{0} SKILL={1} HEAL_TIME={2}", 全局.round, 全局.heal_skill, 全局.heal_time));
		记入查看器(自定义字符串("R{0} PRED={1} MATCH={2}", 全局.round, 实体存在(全局.predicted_target) ? 全局.predicted_target : 自定义字符串("N/A"), 实体存在(全局.predicted_target) && 全局.predicted_target == 全局.actual_target));
		记入查看器(自定义字符串("R{0} CAST={1} YAW={2}", 全局.round, 全局.cast_observed, 全局.yaw));
		记入查看器(自定义字符串("R{0} TIMES {1} {2}", 全局.round, 自定义字符串("command={0} cast={1}", 全局.command_time, 全局.cast_time), 总计消耗时间));
		For 全局变量(index, 0, 数量(全局.actors) - 1, 1);
			全局.current_bot = 全局.actors[全局.index];
			记入查看器(自定义字符串("R{0} BOT={1} {2}", 全局.round, 全局.current_bot.test_id, 自定义字符串("hero={0} hp={1} role={2}", 所用英雄(全局.current_bot), 生命值(全局.current_bot), 全局.current_bot.test_role)));
			记入查看器(自定义字符串("R{0} BOT={1} {2}", 全局.round, 全局.current_bot.test_id, 自定义字符串("pos={0} eye={1} t={2}", 所选位置(全局.current_bot), 眼睛位置(全局.current_bot), 总计消耗时间)));
		End;
	}
}

规则("插件-清理轮次")
{
	事件
	{
		子程序;
		cleanup_round;
	}

	动作
	{
		If(实体存在(全局.caster));
			停止按下按钮(全局.caster, 按钮(技能2));
		End;
		For 全局变量(index, 0, 数量(全局.actors) - 1, 1);
			全局.current_bot = 全局.actors[全局.index];
			If(实体存在(全局.current_bot));
				停止强制设置玩家位置(全局.current_bot);
				清除状态(全局.current_bot, 定身);
				击杀(全局.current_bot, 空);
			End;
		End;
		等待(0.2, 无视条件);
		For 全局变量(index, 0, 数量(全局.actors) - 1, 1);
			全局.current_bot = 全局.actors[全局.index];
			If(实体存在(全局.current_bot));
				移除机器人(所在队伍(全局.current_bot), 栏位(全局.current_bot));
			End;
		End;
		等待直到(数量(已过滤的数组(所有玩家(队伍1), 是否是机器人(当前数组元素))) == 0, 2);
		全局.cleanup_remaining = 数量(已过滤的数组(所有玩家(队伍1), 是否是机器人(当前数组元素)));
		记入查看器(自定义字符串("R{0} CLEAN remaining={1} t={2}", 全局.round, 全局.cleanup_remaining, 总计消耗时间));
		全局.caster = 空;
		全局.targets = 空数组;
		全局.actors = 空数组;
		全局.actual_target = 空;
		全局.predicted_target = 空;
		全局.current_bot = 空;
	}
}
```

- [ ] **Step 3: 重跑静态契约并增加结构与引用检查**

Run the Step 1 command, then run:

```bash
py - <<'PY'
from pathlib import Path
import re
s = Path('projects/target_test/app.ow').read_text(encoding='utf-8')
clean = []
for line in s.splitlines():
    line = re.sub(r'//.*', '', line)
    line = re.sub(r'"[^"]*"', '""', line)
    clean.append(line)
t = '\n'.join(clean)
for left, right in [('(', ')'), ('{', '}'), ('[', ']')]:
    depth = 0
    for ch in t:
        if ch == left:
            depth += 1
        elif ch == right:
            depth -= 1
            assert depth >= 0, f'unexpected {right}'
    assert depth == 0, f'unbalanced {left}{right}: {depth}'
controls = []
for line in t.splitlines():
    token = line.strip()
    if re.match(r'^(If|While|For 全局变量|For 玩家变量)\s*\(', token):
        controls.append(token)
    elif token == 'End;':
        assert controls, 'unexpected End'
        controls.pop()
assert not controls, f'unclosed controls: {controls}'
for match in re.finditer(r'自定义字符串\("([^"]*)"\)', s):
    placeholders = set(re.findall(r'\{(\d+)\}', match.group(1)))
    assert placeholders <= {'0', '1', '2'}, match.group(0)
required_actions = ['生成机器人', '开始强制设置玩家位置', '设置玩家生命值', '开始按下按钮', '停止按下按钮', '记入查看器', '击杀', '移除机器人', '创建HUD文本']
for name in required_actions:
    assert re.search(rf'(?<![\w]){re.escape(name)}\s*\(', s), name
print('PASS: static Workshop contract, delimiters, control flow, placeholders')
PY
```

Expected: `PASS: static Workshop contract, delimiters, control flow, placeholders`。

- [ ] **Step 4: 检查最终差异和新增文件**

Run:

```bash
git status --short -- projects/target_test
```

Expected: 仅需求文件、设计/计划文档和新建的 `app.ow` 属于本任务目录；不得出现临时日志、测试缓存或编译输出。

### Task 2: 新增 L/M/N 角度门控候选

**Files:**
- Modify: `projects/target_test/app.ow`
- Reference: `projects/target_test/docs/superpowers/specs/2026-10-28-target-test-design.md`

**Interfaces:**
- Consumes: `eligible_targets`、`test_score`、`test_score_union`、`candidate_perp`、施法者与目标的眼睛位置。
- Produces: 全局变量 `candidate_l`、`candidate_m`、`candidate_n`；日志 `CAND_L`、`CAND_M`、`CAND_N`；`scoreboard[4]`–`scoreboard[6]`；七项 `SUMMARY`。

- [ ] **Step 1: 运行失败静态契约**

Run:

```bash
PYTHONIOENCODING=utf-8 py - <<'PY'
from pathlib import Path
s = Path('projects/target_test/app.ow').read_text(encoding='utf-8')
required = [
    '56: candidate_l', '57: candidate_m', '58: candidate_n',
    '全局.predicted_target = 全局.candidate_k;',
    'For 全局变量(index, 0, 7, 1);',
    '全局.scoreboard = 数组(0, 0, 0, 0, 0, 0, 0);',
    'CAND_L', 'CAND_M', 'CAND_N',
    '当前数组元素.test_score_union > 0 && 矢量间夹角',
    '当前数组元素.test_score > 0 && 矢量间夹角'
]
missing = [x for x in required if x not in s]
assert not missing, f'missing: {missing}'
PY
```

Expected: FAIL，提示缺少 L/M/N 变量、日志和七项汇总。

- [ ] **Step 2: 声明并计算三个候选**

在全局变量 55 后增加 `56: candidate_l`、`57: candidate_m`、`58: candidate_n`，每轮初始化为 `空`。保留 `全局.predicted_target = 全局.candidate_k;`，并在其前加入：

```ow
If(数量(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score_union > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 眼睛位置(当前数组元素))) <= 3)) > 0);
    全局.candidate_l = 首个(已排序的数组(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score_union > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 眼睛位置(当前数组元素))) <= 3), 相距距离(眼睛位置(全局.caster), 当前数组元素)));
Else;
    全局.candidate_l = 全局.candidate_perp;
End;
If(数量(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 眼睛位置(当前数组元素))) <= 3)) > 0);
    全局.candidate_m = 首个(已排序的数组(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 眼睛位置(当前数组元素))) <= 3), 相距距离(眼睛位置(全局.caster), 当前数组元素)));
Else;
    全局.candidate_m = 全局.candidate_perp;
End;
If(数量(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score_union > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 当前数组元素)) <= 15)) > 0);
    全局.candidate_n = 首个(已排序的数组(已过滤的数组(全局.eligible_targets, 当前数组元素.test_score_union > 0 && 矢量间夹角(面朝方向(全局.caster), 方向(眼睛位置(全局.caster), 当前数组元素)) <= 15), 相距距离(眼睛位置(全局.caster), 当前数组元素)));
Else;
    全局.candidate_n = 全局.candidate_perp;
End;
```

- [ ] **Step 3: 扩展日志和计分**

按现有 K 日志形式新增 `CAND_L`、`CAND_M`、`CAND_N`，分别读取 `candidate_l`、`candidate_m`、`candidate_n`。在实际治疗目标存在时，将 L/M/N 匹配分别累加到 `scoreboard[4]`、`scoreboard[5]`、`scoreboard[6]`。初始化改为：

```ow
全局.scoreboard = 数组(0, 0, 0, 0, 0, 0, 0);
```

汇总改为：

```ow
For 全局变量(index, 0, 7, 1);
    记入查看器(自定义字符串("SUMMARY {0} {1}", 数组(自定义字符串("H"), 自定义字符串("I"), 自定义字符串("J"), 自定义字符串("K"), 自定义字符串("L"), 自定义字符串("M"), 自定义字符串("N"))[全局.index], 自定义字符串("{0}/{1}", 全局.scoreboard[全局.index], 全局.rounds_scored)));
End;
```

- [ ] **Step 4: 重跑契约和结构检查**

重跑 Step 1，Expected: PASS。另检查括号和控制流配对、变量与子程序声明、每条自定义字符串的占位符不超过 `{0}`–`{2}`，并运行：

```bash
git diff --check -- projects/target_test
git status --short --untracked-files=all -- projects/target_test
```

Expected: `git diff --check` 无输出；状态仅含本项目既有交付文件和用户日志，不产生测试缓存或临时脚本。

### Task 3: 游戏内端到端验收

**Files:**
- Verify: `projects/target_test/app.ow`
- Analyze: 用户新导出的查看器日志

**Interfaces:**
- Consumes: Task 2 的七候选 Workshop 脚本。
- Produces: H/I/J/K/L/M/N 分项准确率、误判轮次和 T2 真值覆盖情况。

- [ ] **Step 1: 导入并运行**

在无模式地图工坊空地、关闭自动回血的房间中，以旁观者导入 `app.ow`。保持默认 100 轮与 4 个随机英雄目标；需要延长测试时可将轮次上限调整至 500。

Expected: 每轮生成布丽吉塔 CASTER、随机英雄 T1–T4，E 被释放，治疗事件完成轮次；若未命中则约 4 秒后记录 `TIMEOUT` 并继续。

- [ ] **Step 2: 核对日志与清理**

Expected: 每轮都有 `RESULT`、`SKILL`、`PRED`、`CAND_H`–`CAND_N`、`CAST`、`TIMES`、每个 BOT 的英雄和坐标以及 `CLEAN`；`PRED` 仍为候选 K。`CLEAN remaining=0`，最终输出 H/I/J/K/L/M/N 七项 `SUMMARY` 和 `DONE`。离线回放的 L 84/90、M 83/90、N 83/90 不是本轮预期值，不得用于宣称新实测准确率。

当前执行环境无法启动守望先锋，此任务需用户在游戏内完成，不能由静态检查替代。
