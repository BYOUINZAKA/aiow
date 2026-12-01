---
name: workshop-pseudocode
description: Use when translating Overwatch Workshop `.ow` into event-driven pseudocode, conventional programming style, or plain-language logic, including explanations of rules and hero mechanics.
---

# Workshop 伪代码转换

目标是表达**游戏机制意图**，不是逐行翻译低层实现。Workshop 是官方机制上的叠加层，输出必须保留“官方行为仍生效”或“已被显式替换”的区别。

## 1. 读取上下文

读取目标代码及相关变量、系统规则；按需查询：

- `lang/docs/engine-principles.md`：边沿触发、等待和重新求值
- `lang/docs/actions-reference.md`、`conditions-reference.md`：动作与条件语义
- 项目文档：资源池、生命系统和跨规则契约
- 英雄官方机制：按 `reference/wiki_guide.md` 在线核对，本地英雄文件仅为快照

## 2. 声明事件

每个处理器上方声明事件契约。持续规则是条件由假变真时触发，不得翻译成“条件为真期间每帧执行”。

| Workshop | 伪代码表达 |
|---|---|
| `持续 - 全局` | `init()` 或语义化全局事件 |
| `持续 - 每名玩家` | `onPlayerStartX(player)` 等边沿事件 |
| `玩家造成伤害 / 受到伤害` | `onPlayerDealDamage(event)` / `onPlayerTakeDamage(event)` |
| `玩家按下按钮` | `onPlayerPressButton(player, button)` |
| `子程序` | 有名称和参数的函数 |

规则条件通常转成处理器开头的 early-return guard。

## 3. 抽象实现细节

| Workshop 模式 | 伪代码表达 |
|---|---|
| 创建后读取 `上一个XXX` | 让创建函数直接返回 ID |
| 数组模拟记录 | 命名对象或命名参数 |
| 数组槽位作为计数器/状态 | 有语义的属性或方法 |
| 跨规则计数器、softirq 信号 | 直接事件调用或明确事件流 |
| 临时变量 | 局部变量 |
| 配置数组 | 命名常量 |
| 同一机制的触发、执行、清理规则 | 合并为一个完整生命周期处理器 |
| `While` + `等待` | `while` + `await wait(...)`，保留实际等待条件 |
| ID 中打包多个含义 | 拆成独立字段 |

抽象不能改变触发时机、目标、数值、求值方式、持续时间和清理条件。无法确认数组字段或变量含义时，保留原义并标出不确定性，不编造语义。

## 4. 编写风格

- 使用语义化函数、变量和事件名，直接描述效果。
- 3 个及以上参数或参数含义容易混淆时，使用 Dart 风格命名参数：`damage: 20`、`target: player`。
- 简单调用可使用位置参数：`wait(0.15)`、`abs(x)`。
- 函数上方注释只写事件或外部接口契约；局部非显然逻辑可在函数内注释。
- 不添加 `Hero:`、`Mechanic:` 等装饰性分节，也不逐行解释原 Workshop 代码。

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

- 事件是否保留边沿与事件驱动差异。
- 是否误把官方机制删除，或把附加伤害写成替换伤害。
- 是否遗漏跨规则初始化、结束条件和资源清理。
- 是否仍有无意义的数组下标、临时变量和全局“最后创建 ID”。
- 数值、单位、目标和效果持续时间是否与原代码一致。
