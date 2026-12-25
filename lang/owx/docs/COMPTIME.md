# OWX 编译期原语与注解规范（v0.5）

OWX 将所有静态入口声明、编译期求值、预算审计与底层逃生舱统一收口为 **`@` 注解**，严格分为三档。日常业务代码只需使用第 1 档。

---

## 1. 注解分层总览

### 1.1 日常业务档（静态入口与语义契约）
| 注解 | 适用目标 | 作用 |
|---|---|---|
| `@on(event, { when?, mode? })` | 顶层 `function` / `async function` | 编译期展开的静态事件入口；玩家事件显式接 `(self: Player, e)`，世界事件无 `self`；无 `await` 自动同步，`async` 可选 `mode: "drop"`（默认）/ `"restart"` |
| `@bind(cond)` | 顶层无 `await`/`while` 的 `function` | 编译期展开的声明式开关：初始或变为 `true` 时挂载，变为 `false` 时自动逆序执行所有 `using` 释放（含 `onExit`） |
| `@resetOn(phase)` | 顶层状态 `let` / `const Map` | 玩法级重置边界：`"match"` / `"round"` / `"respawn"` / `"heroChange"` / `"never"`（默认保守跨回合保留） |
| `@phase("pre" \| "main" \| "post")` | `@on` 入口 | 同事件合并时的确定性执行阶段（玩法语义） |
| `@priority(n)` | `@on` 入口 | 同 `@phase` 内的细粒度先后顺序（数值小的先执行） |
| `@pure` | 普通 `function` | 可选断言：强制校验函数为 L0 Pure（平时自动推导） |
| `@comptime` | 顶层 `function` | 仅在本地编译期求值，不生成 `.ow` 代码 |
| `@cfg(expr)` | 任意顶层声明 | 条件编译（如 `@cfg(profile === "debug")`），未命中则彻底裁除 |
| `@test` | 无参顶层 `function` | 本地离线单元测试（调用 L0 Pure 函数并按 32 位浮点精度执行断言） |

### 1.2 调优提示档（业务不写，仅压上限时可选使用）
| 注解 | 适用目标 | 作用 |
|---|---|---|
| `@budget({ maxElements?, maxRules? })` | 函数或模块 | 编译期审计元素数/规则数，超限直接报错 |
| `@inline("always" \| "never" \| "auto")` | 普通 `function` | 覆盖编译器默认的元素成本自动内联决策 |
| `@pack("vector")` | 3 浮点 `interface` / `type` | 显式提示打包进单个 `Vec3` |
| `@layout("soa")` | `interface` / `type` | 显式提示展开为平行扁平数组（SoA） |
| `@opt("safe" \| "aggressive")` | 函数或模块 | `safe` 严格无损（默认）；`aggressive` 仅在已验证安全上下文做 `0→假`/`1→真`/`矢量(0,0,0)→空` 替换（禁止作用于格式化字符串与数值运算） |

### 1.3 底层逃生舱档（仅限隔离的 FFI 适配模块）
| 注解 | 适用目标 | 作用 |
|---|---|---|
| `@unsafeNoYield` | 动态 `while` / `for` | 豁免“强制循环让出”检查（仅用于极小确定上界循环） |
| `@allow("unusedHandle")` | 函数或语句 | 显式允许在适配层或永久特效场景不保存释放句柄 |
| `@extern` / `@extern("name")` | 顶层声明 | 绑定存量 `.ow` 中已有的物理变量或子程序 |

---

## 2. 编译期求值与常量折叠（`@comptime`）

在本地编译期算出结果并折叠进常量，运行时零计算、零额外变量，完全使用标准 TS 语法：

```ts
const MAX_STACKS = 10;

@comptime
function buildDecayTable(n: number): number[] {
  const out: number[] = [];
  for (const i of range(0, n)) {
    out.push(Math.round(100 * (0.85 ** i)));
  }
  return out;
}

const DECAY_TABLE = buildDecayTable(MAX_STACKS);
comptimeAssert(DECAY_TABLE.length === MAX_STACKS, "衰减表长度异常");
```

### 编译期内置函数
- `comptimeAssert(cond: boolean, message: string)`：编译期断言，不成立立即中止编译。
- `comptimePackTable(data)`：自动评估并压缩大型静态查表，仅在确有元素收益时启用。
- `comptimeElementCost(target)`：编译期查询表达式或函数的预估元素数。
- `rawOw(code: string)`：极少数未封装新动作的透传逃生舱（仅限底层适配模块）。

---

## 3. 隔离式存量 `.ow` 迁移模式（FFI 适配器）

渐进迁移存量 `.ow`（如 NGOW 的 `do_add_pool` + `a_sys_pool_args`）时，将 `@extern` 与隐式传参严格隔离在薄适配模块内，对外暴露与纯 OWX 模块完全一致的强类型函数签名：

```ts
// adapters/legacy_pool.owx —— 唯一允许出现 @extern 与 a_sys_pool_args 的边界文件
@extern("t_enum_hp_pool") const legacyEnumHpPool: number;
@extern("a_sys_pool_args") const legacyPoolArgs: Map<Player, [number, number, string]>;
@extern("do_add_pool") function legacyDoAddPool(self: Player): void;

@allow("unusedHandle")
export function addLegacyTimedPool(opts: {
  target: Player;
  max: number;
  duration: number;
  tag: string;
  upsert?: boolean;
  recoverable?: boolean;
}): void {
  opts.target.addHealthPool({
    type: PoolType.Health,
    max: opts.max,
    recoverable: opts.recoverable ?? false,
  });
  const kind = (opts.upsert ?? false) ? -legacyEnumHpPool : legacyEnumHpPool;
  legacyPoolArgs.set(opts.target, [kind, opts.duration, opts.tag]);
  legacyDoAddPool(opts.target);
}
```

纯 OWX 新项目无需这套适配层，直接使用纯协程公共模块（见 [../examples/pool_module.owx](../examples/pool_module.owx)），底层由编译器自动分配存储与规则。
