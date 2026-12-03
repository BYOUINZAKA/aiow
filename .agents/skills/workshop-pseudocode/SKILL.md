---
name: workshop-pseudocode
description: Use when translating Overwatch Workshop `.ow` into event-driven pseudocode, conventional programming style, or plain-language logic, including explanations of rules and hero mechanics.
---

# Workshop 伪代码转换

目标是表达**游戏机制意图**，不是逐行翻译低层实现。输出必须清晰区分“官方行为仍保留（叠加）”与“官方行为被显式替换”。

## 1. 读取上下文

读取目标规则、关联变量、系统契约和清理路径；不确定的动作、等待或重求值语义查 `lang/docs/`，官方英雄机制用 `python scripts/ow_wiki.py <英雄名>` 核对。

## 2. 声明事件契约

每个处理器上方注明事件语义。持续规则是条件由假变真时触发，不得翻译成“条件为真期间每帧执行”。

| Workshop | 伪代码表达 |
|---|---|
| `持续 - 全局` | `init()` 或语义化全局事件 |
| `持续 - 每名玩家` | `onPlayerStartX(player)` 等边沿事件 |
| `玩家造成伤害 / 受到伤害` | `onPlayerDealDamage(event)` / `onPlayerTakeDamage(event)` |
| `玩家按下按钮` | `onPlayerPressButton(player, button)` |
| `子程序` | 带语义名称与参数的函数 |

规则条件通常转为处理器开头的 early-return guard。

## 3. 抽象低层模式

| Workshop 模式 | 伪代码表达 |
|---|---|
| 创建后读取 `上一个XXX` | 创建函数直接返回 ID |
| 数组模拟记录 / 槽位状态 | 命名对象、具名字段或属性 |
| 跨规则计数器 / softirq 信号 | 直接事件调用或显式事件流 |
| 临时变量 / 配置数组 | 局部变量 / 命名常量 |
| 同机制的触发、执行、清理规则 | 合并为完整生命周期处理器 |
| `While` + `等待` | `while` + `await wait(...)`，保留实际条件 |
| ID 打包多义字段 | 拆分为独立字段 |

抽象不得改变触发时机、目标、数值、求值方式、持续时间与清理条件；语义不确定时保留原义并标出，不编造含义。

## 4. 风格与示例

- 3 个及以上参数或含义易混时使用 Dart 风格命名参数；简单调用可用位置参数（`wait(0.15)`、`abs(x)`）。
- 函数上方注释只写事件或外部契约，不添加 `Hero:`、`Mechanic:` 等装饰性分节，不逐行解释原码。

```dart
// Starts when the player begins charging the ability.
onAbilityChargeStart(player) {
    if (player.hero != Ashe) return;

    var effectId = startDamageAdjustment(
        owner: player,
        target: player,
        percent: 140,
    );
    player.trackEffect(effectId: effectId, tag: "ChargedShot");
}
```

## 5. 完成前核对

- 保留边沿触发与事件驱动差异，未误删官方机制或把附加伤害写成替换伤害。
- 未遗漏跨规则初始化、终止条件和资源清理；未残留无意义数组下标、`sys_temp` 或“最后创建 ID”。
- 数值、单位、目标和持续时间与源码一致。
