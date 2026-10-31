# 战线拉锯加时修复 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复优势方反推时计时无法恢复，并保证暂停/继续不可重入调用严格配对。

**Architecture:** 在现有单规则状态机内统一加时保持表达式，继续使用 `sys_tug[15]` 作为边沿守卫，不新增变量或子系统。开局清空运行时数组，主循环保留大于 2 秒的边界以抢先执行自定义结算。

**Tech Stack:** Overwatch Workshop 中文 `.ow`；项目无构建与测试框架，使用内联 Bash 整数状态测试和源码差异检查。

## Global Constraints

- 只修改 `projects/NGOW/app.ow` 的战线拉锯主循环。
- 保留每次重新进入加时设置为 10 秒的现有设计。
- 不重复执行 `比赛时间暂停` 或 `比赛时间继续`。
- 不创建永久测试文件，不提交 Git。

---

### Task 1: 统一加时状态机并验证

**Files:**
- Modify: `projects/NGOW/app.ow:1908-1979`

**Interfaces:**
- Consumes: `sys_tug[7]/[8]` 总分、`[13]` 池差、`[14]` 争夺状态、`[15]` 暂停标记。
- Produces: 加时保持表达式 `D×P < 0 || (C && D×P == 0)`；开局空数组重置；循环条件 `比赛时间 > 2.0`。

- [ ] **Step 1: 运行修复前失败测试**

用 Bash 整数状态 `D=-100, P=-40, C=1, paused=1` 计算旧恢复条件 `paused && !C && D*P>=0`，断言它应当为真；预期测试以 `旧逻辑拒绝恢复` 失败，证明覆盖实测缺陷。

- [ ] **Step 2: 修改主循环**

开局在参数初始化后执行：

```ow
全局.sys_tug = 空数组;
```

将循环和加时分支改为：

```ow
While(比赛时间 > 2.0);
    // 保留原计分采样
    If(比赛时间 <= 10.0 && 全局.sys_tug[15] == 0 && ((全局.sys_tug[7] - 全局.sys_tug[8]) * 全局.sys_tug[13] < 0 || (全局.sys_tug[14] == 1 && (全局.sys_tug[7] - 全局.sys_tug[8]) * 全局.sys_tug[13] == 0)));
        全局.sys_tug[15] = 1;
        大字体信息(所有玩家(所有队伍), 自定义字符串("加时！"));
        设置比赛时间(10.0);
        比赛时间暂停;
    Else If(全局.sys_tug[15] == 1 && !((全局.sys_tug[7] - 全局.sys_tug[8]) * 全局.sys_tug[13] < 0 || (全局.sys_tug[14] == 1 && (全局.sys_tug[7] - 全局.sys_tug[8]) * 全局.sys_tug[13] == 0)));
        全局.sys_tug[15] = 0;
        比赛时间继续;
    End;
    // 保留原计分、胜利判定和等待
End;
```

同步更新附近注释，使注释描述优势方推进可退出加时及不可重入守卫。

- [ ] **Step 3: 运行修复后状态回归**

用 Bash 对以下整数场景断言新保持条件与边沿动作：劣势推进暂停、优势反推恢复、争夺僵持保持、非争夺空池恢复、追平后恢复、连续两拍不重复继续。循环条件静态检查为剩余时间大于 2 秒时继续，到达 2 秒时退出并执行自定义结算。

- [ ] **Step 4: 检查最终差异**

运行 `git diff --check -- projects/NGOW/app.ow` 与目标区域 `git diff`，确认无空白错误、无其他战线拉锯逻辑被改动，并记录仍需游戏内实测的项目。
