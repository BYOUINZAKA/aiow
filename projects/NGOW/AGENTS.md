# NGOW 项目约定

本文件补充根 [`AGENTS.md`](../../AGENTS.md)，是阅读或修改 `projects/NGOW/` 时的首要入口。

## 1. 代码即唯一真相（SSOT）

- **`projects/NGOW/app.ow` 是英雄机制、数值、名单和变量槽位的唯一真相**。
- `docs/` 下任何文档（包括 `docs/design/heroes_overview.md`）中的数值、英雄列表或规则细节都可能落后于代码，**禁止直接当作当前实现依据**。
- 官方英雄基础血量、技能与威能默认运行 `python scripts/ow_wiki.py <英雄名>` 核对（NGOW 基于 **5v5 开放职责 Open Queue** 环境，切勿混用 6v6 或 Stadium 数值）。
- `docs/archive/` 为历史过程稿与旧任务文档，**默认不检索、不读取**，除非用户明确追问历史背景。

## 2. 快速定位 `app.ow`

`app.ow` 为单文件完整脚本，自上而下分层排列：

1. 顶部注释区：`英雄 / 综合` 面板参数微调、扩展开关
2. `变量 { 全局 / 玩家 }` 与 `子程序` 声明块
3. 系统规则：`常量`、`系统-*`、`职责被动-*`、`战线拉锯-*`、`子程序-ai_*`、`系统-终极AI`
4. 英雄专属规则：按 `<中文英雄名>-` 前缀分组
5. 末尾调试规则

定位单个英雄时，直接在 `app.ow` 中搜索：
- 规则：`规则("英雄名`
- 跨规则引用（血量表、职责表、初始化、综合设置、AI）：`英雄(英雄名)` 或英雄中文名

## 3. 核心架构不变量（改代码前必守）

- **资源统一池（SoA 5 条平行数组）**：底层由 `pool_type`、`pool_val`、`pool_end`（截止时间戳，`-1` 永久，`0` 立即回收）、`pool_hero`、`pool_tag` 组成。所有临时效果、HUD、地图文本、伤害/治疗调整、生命池、移速/冷却/弹速/百分比血量/对物伤害/数值状态、按钮禁用，都必须通过 `事件玩家.a_sys_pool_args = [type, dur, tag, val, owner, limit, no_hero]; 调用子程序(do_add_pool);` 入池（`limit >= 1` 时满层按 FIFO 淘汰同 `tag` 最旧条目并尾插，省略/<=0 不限层；已废除负枚举）；精确查重用 `数组包含(p.pool_tag, Tag)`，刷时长或同步清理统一走 `do_refresh_status_pool`（`[tag, dur, owner]`，默认 `字符串包含` 匹配，业务标签建议用 `|...|` 包裹防误匹配）。
- **枚举分区与统一数值表**：`t_enum_*` 分为 `1~10`（引擎句柄类，入池自动抓取寄存器）、`11~20`（全部可叠加数值/计数状态，统一存于 `a_sys_user_status[t_enum_*]`，由 `do_add_pool` 自动 `+=`、`remove_default_status` 自动 `-=`）、`21~23`（特殊类：禁键/计时/负面计数）。监听规则的上次值缓存统一存于 `a_sys_pre_status[t_enum_*]`（`[0]` 存 `sys_object_damage` 抵消句柄）。
- **双层生命系统**：
  - `全局.ca_sys_global_hp` 驱动 `系统-静态生命`，决定玩家**实际血量**（含开放职责下重装补血与项目微调）。
  - `全局.sys_hero_hp` / `事件玩家.sys_static_max_hp` 仅作 AI 判定与百分比公式的**固定基准缓存**，不直接设置玩家血条。
- **按钮禁用计数**：`事件玩家.sys_button_list` 是引用计数器（`+= 1` / `-= 1`），禁止直接用布尔或赋值覆盖。
- **公共临时变量禁忌**：
  - `a_sys_flags[0..3]` 仅供 `remove_default_status` 无等待使用（`[type, val, owner, idx]`），禁止跨等待或其他规则写入；`a_sys_pool_args` 为 `do_add_pool` / `do_refresh_status_pool` 同步传参变量，调用结束自动清 `空`。
  - `softlock_args` 调用 `do_softlock_target` 后会被返回值整体覆盖，必须立刻转存到英雄专属变量，禁止跨等待读取。
  - `sys_temp[0..2]` 被系统负面状态/免控规则占用，勿随意覆盖。
- **参数写法约定**：历史 `全局.args_*` 调参数组已全部退役；机制数值直接内联在规则中，用中文注释标明含义与 `【调参】` 标记。

## 4. 文档更新边界（避免过度维护）

- **日常英雄数值调整、技能改写、Bug 修复**：**不需要**更新 `docs/` 或 `design/heroes_overview.md`，只在代码注释和提交信息中说明即可。
- **基础设施契约变更**（新增 `t_enum_*`、改动资源池/生命/软锁/冷却等公共系统接口）：同步更新本文件及 [`docs/system-framework.md`](docs/system-framework.md)（涉及公共系统变量时同步 [`docs/variable-reference.md`](docs/variable-reference.md)）。
- **设计总览文档** [`docs/design/heroes_overview.md`](docs/design/heroes_overview.md)：面向人类的阶段性展示稿，仅在用户显式要求总结或刷新某英雄时，按 `ngow-hero-design-summary` 技能从 `app.ow` 重新整理。

## 5. 按需查阅的常青文档

- [`docs/system-framework.md`](docs/system-framework.md)：七大基础设施原理与编码范式
- [`docs/variable-reference.md`](docs/variable-reference.md)：系统级变量、枚举与子程序契约
- [`docs/hero-dev-guide.md`](docs/hero-dev-guide.md)：新增英雄接入步骤与常见排障
- [`docs/game-design-primer.md`](docs/game-design-primer.md)：英雄魔改核心准则、策划视角机制空间与反例清单（设计/重做英雄前必读）
