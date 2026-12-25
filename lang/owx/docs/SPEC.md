# OWX 语言规范与编译器架构设计（v0.5）

本文档从形式化自洽出发，定义 OWX 的 **5 组最小不可约单位（公理层）**、**衍生单位**、6 条编译期硬约束、Workshop 4 类底层降级契约与全程序优化管线。

---

## 一、语言的 5 组最小单位（Core Axioms）

### 1. 值与类型系统（标准 TS 子集，纯值语义）
- **基础值**：`number`（32 位 IEEE-754 浮点，24 位整数精确表示）、`boolean`、`string`、`Vec3`、`Hero`、`Team`、`Ability`、`Button`、`Color`、`Player`（实体引用值）、`Countdown`、`void`。
- **不透明资源与任务句柄**：
  - 原生资源句柄：`PoolId`、`EffectId`、`HudId`、`WorldTextId`、`BeamId`、`HotId`、`DotId`、`DmgModId`、`HealModId`、`AssistId`（均实现 `Disposable`，可配 `using`，也可由对应 1:1 原生释放函数手动释放）；
  - 通用销毁守卫：`Disposable`（由 `onExit(() => ...)` 返回）；
  - 异步任务句柄：`Task<T>`（`async function` 返回值，支持幂等 `task.cancel()`）。
- **复合类型**：
  - `interface` / `type` 对象结构（无继承与原型，值语义）；
  - `enum`（编译期擦除为整数，`switch` 强制穷举检查）；
  - `T[]`（同构动态数组）、`T | null`（可空类型，映射 Workshop `Null`）；
  - `Map<K, V>`（按键归属的状态表，支持 `Player`、`Team`、`Hero`、`number` 或定长键元组 `[Player, Player]`）；
  - `[T1, T2, ...]`（定长元组，主要用于复合键或隔离 FFI 边界）。
- **核心公理**：
  - **无堆对象别名与逃逸闭包**：普通函数不是一等运行期值；箭头函数 `() => ...` 仅允许出现在静态已知的**非逃逸参数位**（如 `rising`、`onExit`、`abortWhen`、`race`、集合算子 `filter`/`map`/`find`/`removeWhere` 等），且只能捕获外层 `const` 值快照与顶层状态，**严禁捕获可变 `let`**，严禁赋给变量、返回或存入容器。
  - **离线实体语义**：玩家离线后句柄不变为 `null`，须用 `exists(p)` 判定存活性；对实体读取 `Vec3` 分量时由编译器自动补 `所选位置(...)`。

### 2. 状态归属（纯业务数据建模，无 `@player` 存储注解）
- **世界 / 对局级**：普通顶层 `let score = 0;`；
- **队伍 / 玩家 / 关系级**：标准 `Map<K, V>`（如 `Map<Team, TeamState>`、`Map<Player, AnranState>`、`Map<[Player, Player], BurnState>`）；
- **场景动态对象级**：顶层同构数组 `Zone[]`；
- **局部过程级**：函数/协程块内 `let` / `const`（编译器自动推导生命周期与跨 `await` 活跃度）。
- **可变字段原地更新语义**：通过 `const st = map.get(key); st.field += 1;` 修改 `Map` 内部结构字段时，只要 `st` 不跨 `await` 且不逃逸，编译器按原地更新语义直接编译为底层变量写入（零结构体拷贝）。
- **重置边界**：Workshop 变量默认在回合间保留；需要玩法级自动重置时，在顶层状态上加可选 `@resetOn("match" | "round" | "respawn" | "heroChange")`。

### 3. 三级效应分层（Effect Stratification）
所有代码静态归属三档嵌套效应（由编译器自动推导，可选 `@pure` 显式断言）：

| 层级 | 允许 | 禁止 |
|---|---|---|
| **L0: Pure** | 读参数、读状态、纯计算、构造值与 `Event` | 写状态、调副作用动作、`await` |
| **L1: Sync** | L0 + 写状态 + 调原生同步动作 + 启动后台 `Task` + `task.cancel()` | `await` |
| **L2: Async** | L1 + `await`（`Event` / `Task<T>`）+ `abortWhen` + `race` + `select` | 不可被 L0/L1 同步等待 |

- **单线程协作原子公理**（依据 `lang/docs/engine-principles.md`）：运行时为 `1` 全局线程 + `N` 玩家线程；L1 全程及 L2 中任意两个 `await` 之间严格原子执行、绝不抢占。

### 4. 统一异步模型（结构化协程 + 可取消 `Task<T>`）
整门语言只有**唯一一套异步模型（协程）**，不额外引入回调订阅系统（无 `once` / `SubId` / `@task` / `spawn`）：

- **静态常驻拓扑（编译期先展开的顶层注解）**：
  1. **`@on(event, { when?, mode? })`**：贴在顶层 `function` / `async function` 上（玩家域事件显式传 `(self: Player, e: Payload)`，世界域事件无 `self` 参数，无隐式 `self` 魔法）。无 `await` 自动同步；`async` 可选 `mode: "drop"`（默认）或 `"restart"`（取消旧执行并触发其 `using`/`finally` 后重跑）。
  2. **`@bind(condition)`**：贴在顶层无 `await`/`while` 的 `function` 上。编译期展开为：**初始或变为 `true` 时挂载函数体 → 等待条件变 `false` → 逆序执行所有 `using` 释放（含 `onExit`）**。
- **动态 0～N 份并发任务（纯 TS `Task<T>` 模型）**：
  - 任意 `async function foo(...): Task<T>` 在调用点有且仅有三种合法消费方式：
    1. `await foo(...)`：串行内联等待完成（零额外任务开销）；
    2. `const task = foo(...)`：不阻塞调用者，后台启动并返回可取消的 `Task<T>`（`task.cancel()` 幂等，立刻触发内部 `using`/`finally` 收尾）；
    3. `void foo(...)`：显式声明后台启动且无需取消句柄；
  - 既不 `await`、不接收 `Task<T>`、也不加 `void` 的裸调 → **编译报错**（彻底杜绝忘写 `await`）。
- **反应式事件代数（全部为普通按值求值内建函数，零新增关键字）**：
  - 引擎原子事件（`dealtDamage`、`matchStarted` 等）；
  - `rising(cond: () => boolean): Event`（`cond` 为非逃逸 L0 箭头，仅捕获 `const` 快照与持久状态）；
  - `delay(seconds: number): Event`（按值求值延时）；
  - `never: Event`（永不触发常量，`anyOf` 的代数单位元：`anyOf(e, never) === e`，用于 0～N 个可选条件零组合爆炸）；
  - `anyOf(...events: Event[]): Event`（多事件合取，同帧去重）。
- **确定性清理（100% 原生 TS）**：
  - `using h = createEffect(...)` / `using _ = onExit(() => ...)`（TS 5.2 原生 `using`，离开词法作用域、被 `abortWhen` 打断、`task.cancel()`、`@on` `restart` 或 `@bind` 变假时，保证逆序执行）；
  - `try { ... } finally { ... }`（标准 TS，无异常系统因此不含 `catch`；`finally` 与 `onExit` 回调内均限 L1，禁止 `await`）。

### 5. 执行域与原生 1:1 封装公理
- **执行域**：由入口签名显式确定——带 `(self: Player, ...)` 的 `@on` / `@bind` 为 **Player 域**；无 `Player` 参数的为 **World 单例域**；`localPlayer()` 仅允许出现在 Client-Local 动态 `reeval` 表达式中。
- **原生 API 1:1 最薄封装（OS Syscall 层）**：原生动作仅做位置参数 → 具名对象、隐式全局寄存器 → 强类型句柄返回值、可选 `reeval` 自动推导最小掩码；**不**向原生动作添加不存在的业务参数（如 `duration`），释放动作严格 1:1 对应原生（`removeHealthPool`、`destroyEffect`、`stopHealOverTime` 等）。

---

## 二、衍生单位（Derived Units）

| 衍生单位 | 精确由来 | 说明 |
|---|---|---|
| `falling(cond)` | `rising(() => !cond())` | 下降沿语法糖 |
| `abortWhen(evt, body)` | 词法抢占协程组合子（事件触发则取消 `body` 并逆序触发其 `using`/`finally`） | 内建高阶函数，非关键字 |
| `race(...bodies)` / `select(arms)` | 单线程协作多分支竞争 / 多事件选择（同刻按源码顺序优先） | 内建高阶函数，非关键字 |
| `latch(set, reset)` | 带 1 位记忆状态的信号组合子（`reset` 优先） | 迟滞开关标准件 |
| `timer(interval)` | 周期脉冲事件源 | 替代手写周期循环 |
| `changed(expr)` | **显式有状态糖**（隐式保存 `prev` + `rising` + 更新 `prev`，首帧不触发） | 不伪装成无状态纯函数 |
| `yieldTick()` / `yieldEvery(n)` | 循环内协作让出（对应原生 `等待(0, 无视条件)`） | 普通 `async` 内建 |
| 集合非逃逸算子（`filter`/`find`/`map`/`removeWhere`/`any`/`all`/`sortBy`/`sumBy`） | 接收非逃逸内联 `x => expr`，直接映射原生数组操作 | 消灭手写索引循环 |
| `@comptime` / `comptimeAssert` | 编译期阶段求值与常量折叠（运行期不存在） | 零开销元编程 |
| 项目库 / 标准库（`Countdown`、`pool_module`、`std/*`） | 纯 OWX 组合上述单位编写 | 业务与策略层 |

---

## 三、6 条编译期硬约束（静态护栏）

| 约束 | 静态检查内容 | 拦截的真实故障 |
|---|---|---|
| **1. 效应与 `Task` 染色** | L0/L1/L2 分层 + 非逃逸 `() =>` 仅捕 `const` + `Task<T>` 必须消费 | 禁止在 L0/L1、`@bind`、`onExit`/`finally`、`reeval` 中 `await`；杜绝忘写 `await` 与闭包逃逸 |
| **2. 执行域与客户端隔离** | World / Player / Client-Local | World 入口无 `self` 参数；`localPlayer()` 禁止进条件与状态写 |
| **3. 强制循环让出** | 动态长度 `while` / `for ... of` 是否必经 `await`（如 `await yieldEvery(n)`） | 防止无 `Wait(0)` 循环锁死单线程事件循环（逃生舱 `@unsafeNoYield` 仅用于极小有界循环） |
| **4. `reeval` 捕获安全** | 动态属性及模板字符串插值 `${expr}` 的变量生命周期 | 禁止捕获短命寄存器或仅事件期有效载荷 |
| **5. 资源句柄防泄漏** | 原生创建 API 返回句柄是否由 `using` 托管或由对应原生释放函数回收 | 拦住特效、HUD、生命池、持续治疗 ID 泄漏，并禁 `using` 句柄逃逸 |
| **6. `Chase` 陷阱拦截** | 被 `chase()` / `chaseContinuous()` 追踪的变量 | ① 锁定独立标量；② 禁止直接进条件与边沿触发（纯倒计时统一用 `Countdown`） |

---

## 四、底层降级策略（Workshop 4 类异步实现）与优化管线

编译器后端按成本自动选用 4 种 Workshop 原生异步降级策略：
1. **永久循环按种类展开（Tick Loop）**：合并同频率 `timer` 与批量周期任务；
2. **条件触发规则 + 数据数组**：承接动态 0～N 份并发 `Task<T>`（如多个独立到期 `managePool`，按 `总计消耗时间 >= 最小到期时刻` 零轮询唤醒，或按事件条件数组分发）；
3. **`开始规则` + 子程序 `等待直到`**：承接单实例可重入异步入口（`@on(..., { mode: "drop" | "restart" })`）；
4. **父结构展开为循环 / 状态机拍平**：承接 `select`、`race`、多阶段 `abortWhen`（仅当无 `using`/`finally` 且条件对齐时降级为原生 `等待(d, 当为"假"时中止)`，否则用 `等待直到` 保证清理 100% 执行）以及同变量单调 `@bind` 零轮询阶梯。

全程序优化管线：
1. **Frontend & Guardrails**：TS AST 解析（含顶层注解扩展）→ 类型/效应/非逃逸检查 → 6 条硬约束审计 → `@comptime` 求值展开。
2. **Storage Synthesis**：`Map<Player, T>` / `Map<Team, T>` / 顶层 `let` 自动归属与字段拆解 → 通用谓词域互斥推导（不特化“英雄”）+ `@resetOn` 与定值到达分析 → 加权冲突图着色（128 物理标量 → `Vec3` 打包 → 扁平数组）。
3. **Rule Synthesis**：跨文件合并同步事件分发器（`If/Else If`、`Skip If`、跳表选优，按 `@phase`/`@priority` 保序）、单调 `@bind` 阶梯、上述 4 类异步降级、语义等价时下推原生事件槽。
4. **Peephole & Emit**：常量折叠、代数化简、分级体积优化（`safe` 默认 / `aggressive` 可选且限安全上下文）、输出单文件中文/英文 `.ow` + 预算与变量布局报告（持续审计 128 全局 / 128 玩家 / 128 子程序 / 32,768 元素硬限）。
