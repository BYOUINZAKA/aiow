# NGOW 技能冷却系统合并 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 NGOW 五条技能冷却规则合并为一条总规则，新增蹲下按钮，以 `args_system[7]=0.2` 驱动整体周期缩放，并保持方案 C 的冷却时间缩减语义。

**Architecture:** 保留 `d_sys_cd` 与资源池接口不变，仅替换冷却执行器。每轮等待 `Δ×(1-较小(d,1))`、额外缩减 `Δ×较小(d,1)`，六个按钮共享一次等待并分别判断、写入；100% 及以上自然形成零等待的近似无冷却。

**Tech Stack:** Overwatch Workshop 中文 `.ow`、Markdown 文档、Git 静态 diff、Python 数值验算（不新增文件）。

## Global Constraints

- 总规则处理六个按钮：技能1、技能2、主要攻击模式、辅助攻击模式、跳跃、蹲下。
- `0<d<1` 时实际冷却倍率必须保持 `1-d`；`d>=1` 时为近似无冷却。
- 单轮结算基数只从 `全局.args_system[7]` 读取，默认 `0.2` 秒。
- 保留现有未提交改动，不做无关重构，不运行 git commit。
- 项目无测试框架，不创建测试或脚手架文件；静态检查不能表述为游戏内实测。

---

### Task 1: 合并冷却执行器并加入系统配置

**Files:**
- Modify: `projects/NGOW/app.ow:305-312`
- Modify: `projects/NGOW/app.ow:1108-1150`

**Interfaces:**
- Consumes: `事件玩家.d_sys_cd`、`技能冷却时间(玩家,按钮)`、`设置技能冷却(玩家,按钮,秒)`。
- Produces: `全局.args_system[7]=0.2`；唯一现役规则 `系统-技能冷却`。

- [ ] **Step 1: 记录改造前静态基线**

确认原五条规则存在，总规则和 `args_system[7]` 尚不存在。

- [ ] **Step 2: 添加唯一结算基数**

```ow
全局.args_system[7] = 0.2;
```

- [ ] **Step 3: 用一条六按钮总规则替换五条规则**

```ow
规则("系统-技能冷却")
{
	事件
	{
		持续 - 每名玩家;
		双方;
		全部;
	}

	条件
	{
		事件玩家.d_sys_cd > 0;
		技能冷却时间(事件玩家, 按钮(技能1)) + 技能冷却时间(事件玩家, 按钮(技能2)) + 技能冷却时间(事件玩家, 按钮(主要攻击模式)) + 技能冷却时间(事件玩家, 按钮(辅助攻击模式)) + 技能冷却时间(事件玩家, 按钮(跳跃)) + 技能冷却时间(事件玩家, 按钮(蹲下)) > 0;
	}

	动作
	{
		While(真);
			等待(全局.args_system[7] * (1 - 较小(事件玩家.d_sys_cd, 1)), 当为“假”时中止);
			If(技能冷却时间(事件玩家, 按钮(技能1)) > 0);
				设置技能冷却(事件玩家, 按钮(技能1), 较大(0, 技能冷却时间(事件玩家, 按钮(技能1)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
			If(技能冷却时间(事件玩家, 按钮(技能2)) > 0);
				设置技能冷却(事件玩家, 按钮(技能2), 较大(0, 技能冷却时间(事件玩家, 按钮(技能2)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
			If(技能冷却时间(事件玩家, 按钮(主要攻击模式)) > 0);
				设置技能冷却(事件玩家, 按钮(主要攻击模式), 较大(0, 技能冷却时间(事件玩家, 按钮(主要攻击模式)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
			If(技能冷却时间(事件玩家, 按钮(辅助攻击模式)) > 0);
				设置技能冷却(事件玩家, 按钮(辅助攻击模式), 较大(0, 技能冷却时间(事件玩家, 按钮(辅助攻击模式)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
			If(技能冷却时间(事件玩家, 按钮(跳跃)) > 0);
				设置技能冷却(事件玩家, 按钮(跳跃), 较大(0, 技能冷却时间(事件玩家, 按钮(跳跃)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
			If(技能冷却时间(事件玩家, 按钮(蹲下)) > 0);
				设置技能冷却(事件玩家, 按钮(蹲下), 较大(0, 技能冷却时间(事件玩家, 按钮(蹲下)) - 全局.args_system[7] * 较小(事件玩家.d_sys_cd, 1)));
			End;
		End;
		如条件为“真”则循环;
	}
}
```

- [ ] **Step 4: 静态验证合并结果**

检查只有一条总规则；六个按钮均在总条件与循环中处理；含六次写入和六个正值判断；等待与六次缩减均引用 `args_system[7]`；不存在 `d/(1-d)` 或独立 100% 清零分支。

### Task 2: 同步冷却系统文档

**Files:**
- Modify: `projects/NGOW/docs/system-framework.md`
- Modify: `projects/NGOW/docs/variable-reference.md`
- Modify: `projects/NGOW/docs/hero-dev-guide.md`
- Modify: `projects/NGOW/docs/superpowers/specs/2026-11-01-cooldown-system-design.md`

**Interfaces:**
- Consumes: Task 1 的 `args_system[7]` 与六按钮总规则。
- Produces: 与实际代码一致的冷却语义、配置和资源池说明。

- [ ] **Step 1: 更新系统框架与变量说明**

记录六个按钮、`args_system[7]` 的单轮结算基数含义，以及 `Δ×(1-较小(d,1))` 等待和 `Δ×较小(d,1)` 缩减公式。

- [ ] **Step 2: 检查过时说明**

现役文档不得再将冷却执行器描述为五条独立规则、固定等待 0.2 秒或 `d/(1-d)` 公式；资源池名称统一为技能冷却时间缩减。

### Task 3: 数值与交付验证

**Files:**
- Verify: `projects/NGOW/app.ow`
- Verify: `projects/NGOW/docs/system-framework.md`
- Verify: `projects/NGOW/docs/variable-reference.md`
- Verify: `projects/NGOW/docs/hero-dev-guide.md`

**Interfaces:**
- Consumes: Task 1–2 的全部改动。
- Produces: 可审阅的最终 diff 与数值验证结果。

- [ ] **Step 1: 验算普通区间与100%区间**

对 `d=0.1/0.15/0.3/0.5`、`Δ=0.2` 验算 `等待=Δ×(1-d)`、`额外=Δ×d`、`总减少=Δ`，实际冷却倍率依次为 `0.9/0.85/0.7/0.5`。对 `d=1/1.5` 验算等待为 0、额外缩减为 0.2，无除法。

- [ ] **Step 2: 检查最终差异与工作区**

运行 `git diff --check` 和 `git status --short`，检查六按钮结构、括号配对及用户原有未提交改动是否保留。

- [ ] **Step 3: 记录验证边界**

最终说明合并规则、配置、语义和文档检查结果，并明确未进行 Overwatch 游戏内实测。不要创建提交，除非用户另行要求。
