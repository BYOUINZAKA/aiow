# OWX 标准库与内置 API 参考（v0.5）

OWX 的游戏原生 API **不手工硬编码**，后续由 Schema 抽取器直接从 `../overwatch-workshop/src/web/model.ts` 自动生成类型声明（`ow_builtin.d.ts`），并叠加语义纠偏覆写层（如修正 `标量积` 返回 `number`）。

---

## 1. 反应式事件、协程组合子与时间原语

所有 `Event` 构造子均为普通按值求值函数（零新增关键字）；需要延迟求值的条件或分支一律使用非逃逸箭头 `() =>`。

| API | 签名与说明 |
|---|---|
| `rising` | `rising(cond: () => boolean): Event` / `rising(cond: (self: Player) => boolean): PlayerEvent<void>` —— 布尔条件由 `false → true` 的上升沿 |
| `falling` | `falling(cond: () => boolean): Event` / `falling(cond: (self: Player) => boolean): PlayerEvent<void>` —— 布尔条件由 `true → false` 的下降沿 |
| `delay` | `delay(seconds: number): Event` —— 自等待开始经过 `seconds` 秒 |
| `timer` | `timer(interval: number): Event` —— 周期脉冲事件（编译器自动合并同频率心跳） |
| `never` | `const never: Event` —— 永不触发事件常量，`anyOf` 的代数单位元（`anyOf(e, never) === e`） |
| `anyOf` | `anyOf(...events: Event[]): Event` / `anyOf(...events: PlayerEvent<void>[]): PlayerEvent<void>` —— 多事件合取（同帧去重） |
| `latch` | `latch(set: () => boolean, reset: () => boolean): boolean` —— 迟滞记忆开关（同帧冲突时 `reset` 优先） |
| `changed` | `changed<T>(expr: () => T): Event` —— **有状态语法糖**（隐式保存 `prev` 槽位，首帧不触发） |
| `abortWhen` | `abortWhen(event: Event, body: () => Task<void>): Task<void>` —— `event` 触发时立即取消 `body` 并逆序执行其 `using`/`finally` |
| `race` | `race(...branches: (() => Task<void>)[]): Task<void>` —— 单线程协作竞争，先完者取消其余分支 |
| `select` | `select<K extends string>(arms: Record<K, Event>): Task<K>` —— 多事件等待并返回最先就绪的分支名（同刻按源码顺序优先） |
| `onExit` | `onExit(cleanup: () => void): Disposable` —— 配合 TS 5.2 `using _ = onExit(() => ...)` 注册退出清理（`cleanup` 限 L1，禁 `await`） |
| `yieldTick` / `yieldEvery` | `yieldTick(): Task<void>` / `yieldEvery(n: number): Task<void>` —— 循环内协作让出（对应原生 `等待(0, 无视条件)`） |
| `totalTime` | `totalTime(): number` —— 游戏已经过总时间（`Total Time Elapsed`） |
| `serverLoad` / `serverLoadAvg` | `serverLoad(): number` / `serverLoadAvg(): number` —— 服务器瞬时 / 平均负载百分比 |

### `Task<T>`（`async function` 返回的可取消任务句柄）
- `await task`：等待任务完成并取回 `T`；
- `task.cancel(): void`：幂等取消后台任务（立即逆序执行其内部 `using` 与 `finally`；已结束或已取消时为空操作）。

### 内置 `Countdown` 倒计时类型（零轮询、无 `chase` 陷阱）
底层映射单一截止时间戳 `number`（无后台规则、可直接进条件）：
- `Countdown.zero(): Countdown`：构造初始为 0 的倒计时；
- `add(duration: number): void`：在 `Math.max(remaining(), 0)` 基础上顺延 `duration` 秒；
- `set(duration: number): void`：重置剩余时间为 `duration` 秒；
- `remaining(): number`：当前剩余秒数（≥ 0）；
- `isActive(): boolean`：`remaining() > 0`；
- `reset(): void`：清零。

### 底层数值插值（主要供标准库使用）
受 `SPEC.md` §3 约束 6 审计（锁定独立标量、禁止直接进规则条件）：
- `chase(target: number, opts: { to: number; rate: number; reeval?: ChaseReeval }): void`
- `chaseContinuous(target: number, opts: { to: number; rate: number; reeval?: ChaseReeval }): void`
- `stopChase(target: number): void`

---

## 2. 引擎事件（配合 `@on(event, { when?, mode? })`）

### 玩家域事件（处理函数显式接收 `(self: Player, e)`）
| 事件 | 载荷类型 `e` | 关键字段 |
|---|---|---|
| `dealtDamage` | `DamageEvent` | `victim: Player`, `amount: number`, `ability: Ability`, `wasCrit: boolean` |
| `tookDamage` | `DamageEvent` | `attacker: Player`, `amount: number`, `ability: Ability`, `wasCrit: boolean` |
| `dealtHealing` | `HealEvent` | `healee: Player`, `amount: number`, `ability: Ability` |
| `dealtKnockback` / `tookKnockback` | `KnockbackEvent` | `attacker: Player`, `victim: Player`, `direction: Vec3` |
| `dealtFinalBlow` / `eliminated` | `EliminationEvent` | `attacker: Player`, `victim: Player`, `ability: Ability` |
| `playerJoined` / `playerLeft` | 无 | 处理函数签名 `(self: Player)` |

### 世界（全局）域事件（处理函数签名 `()`，无 `self`）
- `matchStarted` / `matchEnded` / `roundStarted` / `betweenRounds` / `setupPhase` / `assemblingHeroes` / `waitingForPlayers`

---

## 3. 状态集合 `Map<K, V>` 与数组 `Array<T>`

### `Map<K, V>`（替代所有 `@player` / `@team` 存储注解）
- 构造：
  - `new Map<K, V>()`：`.get(key)` 返回 `V | null`；
  - `new Map<K, V>(defaultFactory: () => V)`：带默认工厂，`.get(key)` 始终返回 `V`（编译器按需零成本初始化）。
- 方法：`get(key: K)`、`set(key: K, value: V): void`、`has(key: K): boolean`、`delete(key: K): void`、`clear(): void`。

### `Array<T>`
- 属性：`length: number`
- 查询：`contains(value: T): boolean`、`indexOf(value: T): number`、`first(): T | null`、`last(): T | null`、`slice(start: number, count: number): T[]`
- 修改：`push(value: T): void`、`remove(value: T): void`、`removeAt(index: number): void`、`removeWhere(pred: (item: T) => boolean): void`
- 高阶（非逃逸内联箭头，映射原生数组算子）：`find`、`filter`、`map`、`any`、`all`、`sortBy`、`sumBy`

---

## 4. 玩家查询与 1:1 原生资源 API（OS Syscall 层）

### 群体与环境查询
- `allPlayers(team?: Team): Player[]`、`livingPlayers(team?: Team): Player[]`
- `enemiesInRadius(center: Vec3, radius: number, los?: LosCheck): Player[]`
- `alliesInRadius(center: Vec3, radius: number, los?: LosCheck): Player[]`
- `exists(entity: Player | Entity): boolean`、`localPlayer(): Player`（仅限 Client-Local `reeval`）

### `Player` 只读属性与动作
- 属性：`pos: Vec3`、`eyePos: Vec3`、`facing: Vec3`、`hp: number`、`maxHp: number`、`hpRatio: number`（0–1）、`ultCharge: number`（0–100）、`isAlive: boolean`、`isEmoting: boolean`、`isReloading: boolean`、`isInAltForm: boolean`、`isBot: boolean`、`activeHero: Hero`（兼容回声复制）、`baseHero: Hero`、`team: Team`
- 方法：`isUsing(ab: Ability): boolean`、`isHolding(btn: Button): boolean`、`cooldown(btn: Button): number`、`hasStatus(st: Status): boolean`、`heroStat(hero: Hero, stat: HeroStat): number | null`、`damage({ amount, attacker? })`、`heal({ amount, healer? })`、`applyImpulse({ dir, speed, rel?, motion? })`、`setAbilityEnabled(ab, enabled)`、`disableAbility(ab)`（`@bind` 内自动恢复）、`cancelPrimaryAction()`

### 1:1 原生创建与释放（全部实现 `Disposable` 可配 `using`，可选 `reeval` 默认自动推导）

| 创建 API | 返回句柄 | 1:1 原生释放 API |
|---|---|---|
| `player.addHealthPool({ type?, max, recoverable?, reeval? })` | `PoolId` | `removeHealthPool(id: PoolId): void` |
| `createEffect({ visibleTo?, type, pos, radius, color?, reeval? })` | `EffectId` | `destroyEffect(id: EffectId): void` |
| `createBeam({ visibleTo?, type, start, end, color?, reeval? })` | `BeamId` | `destroyEffect(id: BeamId): void` |
| `createHud({ visibleTo?, header?, subheader?, text?, location?, sortOrder?, headerColor?, reeval? })` | `HudId` | `destroyHud(id: HudId): void` |
| `createWorldText({ visibleTo?, text, pos, scale?, clip?, color?, reeval? })` | `WorldTextId` | `destroyWorldText(id: WorldTextId): void` |
| `healOverTime({ target, healer?, duration?, rate })` | `HotId` | `stopHealOverTime(id: HotId): void` |
| `damageOverTime({ target, damager?, duration?, rate })` | `DotId` | `stopDamageOverTime(id: DotId): void` |
| `damageMod({ receivers, damagers, percent, reeval? })` | `DmgModId` | `stopDamageMod(id: DmgModId): void` |
| `healingMod({ receivers, healers, percent, reeval? })` | `HealModId` | `stopHealingMod(id: HealModId): void` |
| `startAssist({ assisters, target, reeval? })` | `AssistId` | `stopAssist(id: AssistId): void` |

消息提示：`smallMessage(visibleTo, text)`、`bigMessage(visibleTo, text)`。

---

## 5. 数学、区间、空间查询与断言

- 区间与时间辅助：`range(start: number, end: number): number[]`（半开区间 `[start, end)`）、`sec(n: number): number`、`ms(n: number): number`。
- 数学：`Math.clamp`、`Math.lerp`、`Math.min`、`Math.max`、`Math.abs`、`Math.round`、`Math.floor`、`Math.ceil`、`Math.sqrt`、`Math.sin`、`Math.cos`、`Math.atan2`。
- 向量与射线：`vec(x, y, z)`、`v.x/y/z`、`v.normalize()`、`v.dot(u)`、`v.cross(u)`、`v.dist(u)`、`raycastPos`、`raycastPlayer`、`isInLos`。
- 断言：`assert(cond, message?)`、`assertEq<T>(actual, expected, message?)`、`comptimeAssert(cond, message)`。

---

## 6. 标准库规划（`std/*`，纯 OWX 编写）

| 模块 | 能力 |
|---|---|
| `std/pool`（候补） | 定时生命池/特效/修饰器的到期、绑定英雄与上限淘汰公共模块（示范见 [../examples/pool_module.owx](../examples/pool_module.owx)） |
| `std/time` | `Charges`（多层充能）、`Throttle`/`Debounce`、`SlidingWindow`、`Accumulator` |
| `std/status` | 策略级 Buff/Debuff 注册表（叠层、刷新、强覆盖、按组驱散） |
| `std/math` / `std/algo` / `std/codec` / `std/test` | 缓动与空间计算、环形缓冲与分帧 BFS、位打包与战报编解码、离线时间推进测试 |
