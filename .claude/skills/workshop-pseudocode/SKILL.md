---
name: workshop-pseudocode
description: >
  Translate Overwatch Workshop (.ow) source code into readable event-driven pseudocode.
  Use this skill whenever the user asks to translate, convert, rewrite, or explain
  Workshop code into pseudocode, plain English logic, or conventional programming language style.
  Also trigger when the user mentions "地图工坊伪代码", "workshop 翻译", "把 .ow 转成代码",
  " explain this rule", "这段规则什么意思", or asks about how any hero mechanic or system
  is implemented in a Workshop project.
  This skill handles reading Workshop source files, querying the Workshop language reference
  in lang/docs/, and producing structured pseudocode output.
---

# Workshop Pseudocode Translator

Translate Overwatch Workshop (.ow) source code into event-driven pseudocode that reads like conventional programming.

## Core Philosophy

Workshop is a **low-level, constraint-heavy language**. Its Event-Condition-Action (E-C-A) architecture forces you to:
- Split one logical flow across multiple rules
- Use arrays to simulate structs, enums, and state machines
- Communicate between rules via shared counters (`sys_softirq`) and status pools
- Rely on global "last created entity" state instead of return values
- Write `wait(0.1)` polling loops instead of native `while`

**Your job is not to map these constraints 1:1.** You are translating from a low-level language to a high-level one. Be bold: merge rules, eliminate array indices, replace global state with return values, and express the underlying game mechanic—not the Workshop implementation.

Workshop is also an **overlay** on top of official game mechanics. Most rules add effects **in addition to** default behavior, not replacing it. Always preserve this distinction in the output.

## Step 1: Load Context

Before translating any code, load the necessary reference materials:

1. Read `CLAUDE.md` for project conventions
2. Read `lang/docs/actions-reference.md` for action definitions
3. Read `lang/docs/conditions-reference.md` for condition definitions
4. Read `lang/docs/engine-principles.md` for execution semantics (edge triggering, wait semantics, reevaluation)
5. Read the target `app.ow` or relevant code sections

For hero-specific translations, also read the hero's official data in `reference/heroes/<Hero>/`.

## Step 2: Identify and Declare Events

Every translated output must begin with an **Event Declaration** section. Workshop rules map to these events:

| Workshop Event | Pseudocode Event | Trigger Semantics |
|---|---|---|
| `持续 - 全局` | `init()` or semantic event (e.g. `onRoundStart()`) | Edge-triggered or one-shot initialization |
| `持续 - 每名玩家` | `onPlayerConditionMet(player)` or semantic event (e.g. `onPlayerStartPrimaryFire(player)`) | Edge-triggered: fires when condition transitions from false to true |
| `玩家造成伤害` | `onPlayerDealDamage(event)` | Event-driven: fires once per damage instance |
| `玩家受到伤害` | `onPlayerTakeDamage(event)` | Event-driven |
| `玩家按下按钮` | `onPlayerPressButton(player, button)` | Edge-triggered |
| `子程序` | `function name()` | Callable function |

**Critical**: For `持续 - 每名玩家` rules, the Workshop condition is **edge-triggered**, not polling. Translate as:
```dart
// When the player starts using primary fire
onPlayerStartPrimaryFire(player)
```
NOT as:
```dart
// Every frame while primary fire is held
if (player.isUsingPrimaryWeapon) { ... }
```

## Step 3: Translate Rules to Event Handlers

Merge rules that share the same logical flow into a single handler. Workshop often splits one concept across multiple rules due to its E-C-A constraints.

Example: A hero passive that triggers on primary fire AND modifies damage on hit should be merged into one coherent handler if they describe the same mechanic.

### Condition Translation

Workshop conditions become early-return guards in the event handler:

```dart
// Workshop:
// 条件 { 事件玩家.hero == 艾什; 正在使用主要武器(事件玩家) == 真; }

// Pseudocode:
if (player.hero != Ashe) return;
if (!player.isUsingPrimaryWeapon) return;
```

### Action Translation

Translate Workshop actions into natural-language effect descriptions:

| Workshop Action | Pseudocode |
|---|---|
| `创建弹道(...)` | `createProjectile(...)` |
| `开始伤害调整(...)` | `startDamageAdjustment(...)` |
| `开始持续伤害(...)` | `startDamageOverTime(...)` |
| `开始持续治疗(...)` | `startHealOverTime(...)` |
| `为玩家添加生命池(...)` | `player.addHealthPool(...)` |
| `设置移动速度(...)` | `player.moveSpeedPercent = ...` |
| `等待(X)` | `wait(X)` |
| `等待直到(条件, 超时)` | `waitUntil(() => condition, timeout: X)` |
| `If / Else If / Else / End` | `if / else if / else` |
| `While / End` | `while` |
| `For 全局变量 / For 玩家变量` | `for` |
| `添加至数组` | `add` |
| `从数组中移除` | `remove` or `removeWhere` |

## Step 4: Workshop Design Patterns → Pseudocode Abstractions

Workshop has a small set of recurring design patterns. Recognize them and translate to the corresponding high-level abstraction. **Do not map the implementation—map the intent.**

### Pattern 1: "Create + Last Entity ID" → Function Return Value

Workshop creates an entity, then immediately queries `上一个XXX` to get its ID. This is a language-level workaround for missing return values.

```dart
// Workshop pattern:
//   开始持续治疗(事件玩家, 事件玩家, 100, 持续治疗, 对方队伍)
//   事件玩家.sys_default_status_pool[...] = 数组(..., 上一个持续治疗效果ID, ...)

// Pseudocode:
var healId = startHealOverTime(
    healer: player,
    target: player,
    rate: 100.0,
    duration: 4.0,
);
player.registerTempEffect(effectId: healId, ...);
```

Applies to: `上一个弹道`, `上一个创建的实体`, `上一个伤害调整ID`, `上一个持续治疗效果ID`, `上一个持续伤害效果ID`, `上一项效果`, `上一项光束效果`, `上一项图标`, `上一项地图文本`, `上一项进度条`, etc.

### Pattern 2: Array-as-Struct → Named Parameters

Workshop encodes records as arrays because it lacks structs. Infer the field semantics and translate to named parameters.

```dart
// Workshop pattern:
//   事件玩家.status_pool[数量(...)] = 数组(全局.t_enum_damage_adjust, 上个伤害调整ID, 总计消耗时间, 4.0, 空, "Tag")

// Pseudocode:
player.registerTempEffect(
    type: DamageAdjust,
    effectId: lastDamageAdjustId,
    startTime: totalTimeElapsed,
    duration: 4.0,
    target: null,
    tag: "Tag",
);
```

### Pattern 3: Array-as-State-Counter → Semantic Property

Workshop uses numeric array slots as counters/flags because it lacks boolean and typed state variables.

```dart
// Workshop pattern:
//   事件玩家.a_sys_user_status[7] += 1   // some status counter

// Pseudocode: give it a name based on what it represents
player.goldenArmorCount += 1;
// or abstract the entire operation:
applyGoldenArmor(player);
```

### Pattern 4: Cross-Rule Signaling (softirq / pulse counters) → Direct Event Call

When Workshop splits a trigger and a handler into two rules, it often uses a shared counter (like `sys_softirq[n]`) as a signaling mechanism.

```dart
// Workshop pattern (two rules):
//   Rule A: ally.sys_softirq[4] += 1
//   Rule B: if (ally.sys_softirq[4] > 0) { applyGoldenArmor(); reset counter; }

// Pseudocode: eliminate the indirection
//   In Rule A's trigger logic, directly call:
applyGoldenArmor(ally);

// Or express the event flow explicitly:
onApplyGoldenArmor(player) {
    player.goldenArmorCount += 1;
    player.registerTempEffect(type: StatusGolden, ...);
}
```

### Pattern 5: Entity ID Arrays → Semantic Decomposition

Workshop sometimes packs multiple values into a single "entity ID" array because parameters are limited.

```dart
// Workshop pattern:
//   entityId: [player, 1]   // packed meaning: "this player at level 1"

// Pseudocode: decompose into what it actually represents
player: player,
level: 1,
```

### Pattern 6: Wait-Loop Polling → Native while + wait

Workshop simulates loops with `While(...)` containing `等待(0.1)` or `等待直到(...)`.

```dart
// Workshop pattern:
//   While (player.isUsingAbility2) {
//       等待(0.1, 无视条件);
//       创建弹道(...);
//   }

// Pseudocode:
while (player.isUsingAbility2) {
    await wait(0.1);
    createProjectile(...);
}
```

### Pattern 7: Rule Splitting → Single Coherent Handler

Workshop splits one logical mechanic across multiple rules due to E-C-A constraints (e.g., trigger rule + effect rule + cleanup rule). Merge them.

```dart
// Workshop: Rule A triggers, Rule B applies effect, Rule C cleans up
// Pseudocode: one event handler with while + wait for the lifecycle
onOrisaStartTerraSurge(player) {
    // setup
    var healId = startHealOverTime(...);
    player.registerTempEffect(effectId: healId, ...);

    // periodic effect during ultimate
    while (player.isUsingUltimate) {
        await wait(0.8);
        applyGoldenArmorToAlliesInRange(player, radius: 8.5);
    }

    // cleanup when ultimate ends
    player.clearTempEffects(tag: "OrisaHeal");
}
```

## Step 5: Variable Refactoring

### Temporary Variables → Local Variables

Eliminate `sys_temp` and other scratch variables by introducing local variables:

```dart
// Workshop:
//   事件玩家.sys_temp = 相距距离(事件玩家, 目标)
//   If (事件玩家.sys_temp < 5): ...

// Pseudocode:
var distToTarget = distance(player, target);
if (distToTarget < 5) {
    ...
}
```

### Hero Parameter Arrays → Named Constants

Arrays like `args_junkerqueen[3]` should be translated to named configuration values based on project documentation or inferred semantics:

```dart
// Workshop:
//   全局.args_junkerqueen[3]  // 屠戮荆棘值

// Pseudocode:
JunkerQueenConfig.carnageThorns
```

## Step 6: Function Call Style

Use **Dart named argument style** for all function calls with 3+ parameters or where parameter semantics matter:

```dart
// Good - named style for complex calls
createProjectile(
    type: Pharah_Rocket,
    owner: player,
    direction: player.facingDirection + randomVector(-0.01, 0.01),
    collision: ToMap,
    damageType: Damage,
    targetTeam: player.enemyTeam,
    damage: 20
);

// Good - positional for simple calls
wait(0.15);
abs(x - y);
random(0.3, 0.75);
```

## Step 7: Data Structure Expansion

Translate Workshop arrays into appropriate data structures:

| Workshop Pattern | Pseudocode |
|---|---|
| Array as record/struct | Object with named properties |
| Array as list/queue | List with add/remove operations |
| Array as map/dict | Map with key-value pairs |
| Array as stack | Stack with push/pop operations |
| Array as set | Set with add/remove operations |

## Step 8: Output Format

For each translation task, produce output in this structure:

```dart
// External Systems
//   Natural-language definitions of external functions or shared systems
//   referenced by the pseudocode. These are interface contracts.

// onEventName(args)
//   Semantic definition of when this event fires and what args represent.
//   Declares the event contract right above its implementation.
//   Reference Workshop event/condition mapping for precision.
//
//   Event declarations live directly above their handler body. The function
//   name is the signature; the comment above it is the definition.

eventName(args) {
    // Guards — early returns for edge-triggered conditions
    if (condition) return;

    // Logic
    ...
}
```

### Comment Discipline

- **Above a function**: event contract / external interface definition only.
  No logic description. No "触发时机". No "叠加关系".
- **Inside a function**: local logic comments are allowed where non-obvious.
- **Section headers** (`===`, `---`, `Hero:`, `Mechanic:`): do not use.

## Translation Principles Summary

1. **Semantic over syntactic**: Say what the effect is, not what Workshop action was called
2. **Edge-triggering explicit**: Make "when X starts" vs "while X is true" clear
3. **Variable intent recovery**: Infer true meaning from usage patterns and rename accordingly
4. **Temp vars eliminated**: Introduce local variables for intermediate calculations
5. **Arrays decomposed**: Convert indexed arrays to structured objects with named fields
6. **Common systems abstracted**: Use high-level APIs for resource pools, HP systems, etc.
7. **Rules merged by logic**: Combine related Workshop rules into coherent handlers
8. **Named args for complex calls**: Use `name: value` for functions with many parameters
9. **Overlay principle preserved**: Code semantics must reflect whether a rule adds to or replaces official mechanics. Do not use comments to state this; express it through function naming and structure.
10. **Patterns over instances**: Recognize recurring Workshop idioms ("create + last ID", array-as-struct, softirq signaling) and apply the corresponding abstraction. Don't memorize one-off translations.
11. **Return values over global state**: Workshop's `上一个XXX` pattern is a language-level workaround. Translate it as function return values.
12. **Don't preserve low-level constructs**: `sys_softirq`, `a_sys_user_status[n]`, `entityId: [player, 1]` are implementation artifacts of a constraint-heavy language. Abstract them away into semantic operations and direct event calls.

## Workshop-to-Pseudocode Quick Reference

### Events
| Workshop | Pseudocode |
|---|---|
| `事件玩家` | `player` |
| `攻击方` | `event.attacker` |
| `被攻击方` | `event.victim` |
| `所在队伍` | `player.team` |
| `对方队伍` | `player.enemyTeam` |
| `所有玩家(所有队伍)` | `allPlayers()` |
| `所有存活玩家(队伍)` | `allAlivePlayers(team)` |
| `范围内玩家(位置, 半径, 队伍, 视线)` | `playersInRadius(center, radius, team, lineOfSight)` |

### Conditions
| Workshop | Pseudocode |
|---|---|
| `正在使用主要武器` | `player.isUsingPrimaryWeapon` |
| `正在使用辅助武器` | `player.isUsingSecondaryWeapon` |
| `正在使用技能 1` | `player.isUsingAbilityS` |
| `正在使用技能 2` | `player.isUsingAbilityE` |
| `正在使用终极技能` | `player.isUsingUltimate` |
| `存活` | `player.isAlive` |
| `正在装填` | `player.isReloading` |
| `事件技能 == 按钮(主要攻击模式)` | `event.ability == PrimaryAttack` |

### Actions
| Workshop | Pseudocode |
|---|---|
| `设置变量 = 值` | `variable = value` |
| `修改全局变量` / `修改玩家变量` | `variable +=/-= value` |
| `添加至数组` | `list.add(item)` |
| `从数组中移除` | `list.remove(item)` or `list.removeWhere(condition)` |
| `数组(元素1, 元素2, ...)` | `[element1, element2, ...]` |
| `数量(数组)` | `list.length` |
| `已过滤的数组` | `list.where(condition).toList()` |
| `映射的数组` | `list.map(transform).toList()` |
| `排序的数组` | `list.toList()..sort((a, b) => ...)` |
| `相距距离` | `distance(a, b)` |
| `矢量(X, Y, Z)` | `Vector(x, y, z)` |
| `本地矢量` | `localVector(direction, player, rotation)` |
| `面朝方向` | `player.facingDirection` |
| `眼睛位置` | `player.eyePosition` |
| `水平朝向` | `player.horizontalFacing` |
| `归一化` | `normalize(vector)` |
| `随机实数` | `random(min, max)` |
| `随机整数` | `randint(min, max)` |
| `向下取整` | `floor(x)` |
| `向上取整` | `ceil(x)` |
| `绝对值` | `abs(x)` |
| `较小` | `min(a, b)` |
| `较大` | `max(a, b)` |
| `向下` | `Vector.down` |
