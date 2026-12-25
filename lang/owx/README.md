# OWX

面向守望先锋地图工坊（Overwatch Workshop）的**强静态类型、单向高阶编译语言**与全程序优化编译器设计项目，编译输出单文件中文/英文 `.ow`。

当前处于**语言规范、文档与样例定型阶段**（不含编译器实现代码）。

## 核心设计原则

1. **99% 标准 TypeScript 严格子集 + 1% 顶层编译期注解**：
   - 流程控制、类型系统与资源管理 100% 沿用原生 TS（`let` / `const` / `function` / `async` / `await` / `using` / `try` / `finally` / `void` / `interface` / `type` / `enum` / `switch` / `while` / `Map<K, V>` / `===` / `() =>`），**零新增流程控制关键字**；
   - 唯一语法扩展：允许顶层 `function` / `const` / `let` 使用 `@on`、`@bind`、`@comptime`、`@test` 等编译期注解（避免为了迁就原生 `tsc` 硬包一层无意义的 `class` 壳）。
2. **形式化自洽（5 组最小公理 → 衍生单位）**：
   - 彻底区分普通按值求值表达式与受限非逃逸 `() =>`（仅允许捕获 `const` 值快照与持久状态，禁止逃逸与可变 `let` 捕获）；
   - 统一使用**单一异步模型（结构化协程 + 可取消 `Task<T>`）**，取消 `once`/`SubId`/`@task`/`spawn`/`defer`/`signal` 等多余概念。
3. **业务数据结构归业务，物理存储归编译器**：
   - 取消 `@player` 等带底层味的存储注解；世界级状态用普通 `let`，队伍/玩家/点对点关系等均用标准 **`Map<K, V>`**，场景动态实体用 **`T[]`**；
   - 底层物理分配（全局变量 / 玩家变量 / 互斥槽位复用 / `Vec3` 打包 / SoA 展开 / 常量折叠）100% 由编译器自动决定。
4. **原生 API 1:1 最薄封装（OS Syscall 层）**：
   - 仅做位置参数 → 具名对象、隐式全局寄存器 → 强类型句柄返回值（如 `PoolId` / `EffectId`）与自动最小 `Reeval` 掩码推导；
   - 释放动作严格 1:1 对应地图工坊原生（`removeHealthPool`、`destroyEffect`、`stopHealOverTime` 等），不凭空往原生动作添加业务参数；定时清理、换英雄回收、上限淘汰等策略由项目公共模块或未来 `std/*` 实现。
5. **三层界面分离**：日常业务层 / 调优提示层（`@pack` / `@layout` / `@inline` / `@opt` / `@budget`） / 底层逃生舱层（`@extern` / `@unsafeNoYield` / `@allow` / `rawOw`，仅限 FFI 适配模块）。
6. **词表数据驱动**：从 `../overwatch-workshop/src/web/model.ts` 自动抽取游戏动作、值与英雄词表，并叠加语义纠偏覆写层。

## 文档索引

| 文件 | 内容 |
|---|---|
| [docs/SPEC.md](docs/SPEC.md) | 架构设计（v0.5）：5 组最小公理、衍生单位、统一协程与 `Task<T>` 模型、6 条硬约束、Workshop 4 类异步降级策略与优化管线 |
| [docs/GRAMMAR.md](docs/GRAMMAR.md) | 完整语法书（v0.5）：标准 TS 严格子集、顶层注解扩展、非逃逸 `() =>` 规则与禁用 JS 特性清单 |
| [docs/COMPTIME.md](docs/COMPTIME.md) | 编译期原语规范（v0.5）：三档 `@` 注解、`@comptime` 元编程、隔离式存量 `.ow` 适配模式 |
| [docs/API.md](docs/API.md) | 标准库与内置 API 参考（v0.5）：`Event`/`never`/`Task<T>`/`onExit`/`Countdown`、`Map<K, V>`、1:1 原生创建与释放 API |

## 样例索引

| 文件 | 对照来源 | 展示重点 |
|---|---|---|
| [examples/pool_module.owx](examples/pool_module.owx) | 抽象 `projects/NGOW/app.ow` `do_add_pool` | 纯协程定时生命池模块：普通 `async function` + `using _ = onExit(...)` + `never` + `Task<void>.cancel()`，零轮询、零回调表 |
| [examples/ngow_anran.owx](examples/ngow_anran.owx) | `projects/NGOW/app.ow` (L11917–11971) | 安燃被动“燃尽了”：`Map<Player, AnranState>`、`Countdown`、`anyOf`、调用 `addTimedHealthPool`、`@test` |
| [examples/das2_emote_and_jinyu.owx](examples/das2_emote_and_jinyu.owx) | `projects/DAS2.0/app.ow` | 金驭过热约束 + 禅雅塔/天使/D.Va 表情技能（`Map<Player, ...>`、`@bind`、`using`、`onExit`、`abortWhen`） |
| [examples/comptime_and_pool.owx](examples/comptime_and_pool.owx) | 综合机制 | `@comptime` 查表、世界单例 `@bind(() => true)` + 自动 `Reeval`、`Map<Player, PoolEntry>`、`@test` |
