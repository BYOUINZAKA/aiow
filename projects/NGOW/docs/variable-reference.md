# NGOW 变量与枚举速查表

> 本文档基于 `app.ow` 第 87~268 行的变量声明与第 270~518 行的常量初始化规则整理。
> 所有变量名、索引、用途均与源码保持一致。

---

## 1. 全局变量

### 1.1 类型枚举（`t_enum_*`）

这些枚举用于 `sys_default_status_pool` 资源池的**类型标记**，也在 `a_sys_user_status` 中作为状态位索引。

| 索引 | 变量名 | 含义 | 资源池回收动作 |
|---|---|---|---|
| 1 | `t_enum_hp_pool` | 额外生命池 | `移除玩家的生命池` |
| 2 | `t_enum_damage_adjust` | 伤害调整 | `停止伤害调整` |
| 3 | `t_enum_heal_adjust` | 治疗调整 | `停止治疗调整` |
| 4 | `t_enum_effect` | 视觉/实体效果 | `消除效果` |
| 5 | `t_enum_speed` | 移动速度修正 | `i_sys_speed` 回退 |
| 6 | `t_enum_move_cd` | 位移技能冷却修正 | `d_sys_cd` 回退 |
| 7 | `t_enum_map_text` | 地图文本 | `消除地图文本` |
| 8 | `t_enum_assists` | 助攻标记 | `停止助攻` |
| 9 | `t_enum_status_thorns` | 荆棘（反伤）状态层数 | `a_sys_user_status[9]` 回退 |
| 10 | `t_enum_disable_button` | 按钮禁用层数 | `sys_button_list` 回退 |
| 11 | `t_enum_timer` | （预留） | — |
| 12 | `t_enum_status_immunity` | 免控状态层数 | `a_sys_user_status[12]` 回退 |
| 13 | `t_enum_status_golden` | 金甲状态层数 | `a_sys_user_status[13]` 回退 |
| 14 | `t_enum_heal_continued` | 持续治疗 | `停止持续治疗` |
| 15 | `t_enum_hp_percent` | 生命百分比加成 | `sys_hp_percent` 回退 |
| 16 | `t_enum_status_recover` | 复苏状态层数 | `a_sys_user_status[16]` 回退 |
| 17 | `t_enum_escape` | （特殊，值为 0，表示无类型/通用清理） | — |
| 18 | `t_enum_projectile_speed` | 弹道速度修正 | `sys_projectile_speed` 回退 |
| 19 | `t_enum_real_hp_pool` | 真实生命池（护盾/护甲） | `移除玩家的生命池` |
| 22 | `t_enum_object_damage` | 对物（屏障/建造物）攻击力加成 | `i_sys_object_damage[0]` 回退 |
| 23 | `t_enum_status_debuff` | 负面状态种类数（通用计数器，由"系统-负面状态计数"规则逐帧监听维护，变化后≤1帧更新；判定口径与"系统-状态-免控"完全一致，为其唯一维护点） | 不入池，仅作 `a_sys_user_status[23]` 索引 |
| 40 | `t_enum_map_line_text` | 进度条地图文本 | `消除进度条地图文本` |
| 41 | `t_enum_uhd_text` | HUD 文本 | `消除HUD文本` |
| 42 | `t_enum_drain` | 生命汲取层数 | `a_sys_user_status` 回退 |

> **注意**：`t_enum_hp_pool`（1）与 `t_enum_real_hp_pool`（19）在回收动作上**完全等价**（都是 `移除玩家的生命池`），区别仅在于编码语义——前者用于通用临时生命池，后者用于静态持久的真实护甲/护盾/生命池，便于过滤时区分清理范围。

> **特殊值**：`t_enum_escape = 0`，在资源池中作为"无类型/通用"标记使用。资源回收子程序对 `类型 < 0` 或 `类型 == 空` 的记录也会执行清理。

### 1.2 英雄参数数组（`args_*`）

每个英雄（或少数共享机制）有一张全局参数数组，在 `常量` 规则中初始化，元素含义用行尾中文注释标注。

| 变量名 | 索引 | 关联英雄 | 说明 |
|---|---|---|---|
| `args_tracer` | 20 | 猎空 | 能量机制参数（过热阈值、冷却速率等） |
| `args_zenyata` | 21 | 禅雅塔 | 破坏之珠追踪弹参数 |
| `args_reaper` | 22 | 死神 | 灵魂球/恐惧霰弹参数 |
| `args_mei` | 26 | 美 | 冰锥/暴雪射线/冰盾参数（共 20 项） |
| `args_ana` | 28 | 安娜 | 生物手雷/纳米激素参数 |
| `args_ramattra` | 29 | 拉玛刹 | 吸收/超量治疗参数 |
| `args_junkerqueen` | 30 | 渣客女王 | 流血/荆棘参数 |
| `args_brigitte` | 31 | 布丽吉塔 | 团体护甲/护甲链枷/盾击/无形治疗/集结号令参数（共 13 项） |
| `args_sojourn` | 32 | 索杰恩 | 弹药量/机体超频/暴击参数 |

> **新增英雄时**：在 `变量` 块中找一个未占用的全局变量编号（如 33~39, 43~95 之间有很多空位），声明为 `args_英雄名`，然后在 `常量` 规则中用 `全局.args_英雄名 = 数组(...)` 初始化。
>
> **⚠️ 新约定（莫伊拉重做起）**：不再新增 `args_*` 调参数组。数值直接编码进规则代码，并用中文注释说明含义、标注【调参】与关联修改点——更便于读代码，也节省元素数量。历史 `args_*` 数组暂保留。

### 1.3 系统配置数组

| 变量名 | 索引 | 说明 |
|---|---|---|
| `args_system` | 100 | 系统级常量数组，共 7 项： `[0]=0.1` 全局 tick 步长；`[1]=1` 资源回收 yield 间隔；`[2]=20`；`[3]=0.1` 全局定时器递减步长；`[4]=假/真` 末日铁拳是否为输出；`[5]=0.5`；`[6]=0.8/0.45` 突击模式下的某系数 |
| `ca_sys_global_hp` | 103 | **基础血量校准表**，承担两个职责：① 为所有重装补回职责限定模式下缺失的 +150 Tank 被动（NGOW 使用开放职责模式作为 Workshop 底层，需手动补偿）；② 对部分英雄做额外平衡微调。每项 = `数组(英雄, 生命百分比偏移, 生命池, 护甲池, 护盾池, ...)`。用于 `系统-静态生命` 规则 |
| `sys_hero_hp` | 107 | 英雄设计基准生命值表。每项 = `数组(英雄, 基准生命)`。用于 `系统-最大生命值` 规则更新 `sys_static_max_hp` 缓存，**不直接驱动 `设置最大生命值`**。⚠️ **注意**：此表仅供参考和 AI 计算，实际血量请以 `ca_sys_global_hp` 为准。若两者不一致，属于正常现象，以 `ca_sys_global_hp` 为正确值 |
| `sys_ultra_rating` | 108 | AI 大招评分表。每项 = `数组(英雄, 进攻系数, 支援系数, 大招进攻系数, 大招支援系数, 进攻释放概率, 支援释放概率, 可选-大招持续时间阈值)` |
| `a_sys_herotype` | 99 | 职责分类表。`[0]` 主奶、`[1]` 保护辅、`[2]` 长枪、`[3]` 自由人。每项是一个英雄数组 |
| `a_sys_init_count` | 96 | 英雄初始化白名单。其中的英雄会在 `系统-英雄初始化` 中执行一次性初始化逻辑 |
| `a_sys_move_skills` | 97 | 位移技能英雄表。这些英雄在使用技能 1 时，`sys_speed` 规则会将其移速加成乘以 0.2 |
| `a_sys_notices` | 98 | （当前已注释掉）英雄提示文本表 |
| `a_sys_all_buttons` | 101 | 全部按钮枚举数组，用于 `sys_button_list` 的索引对齐 |
| `sys_tank` | 104 | 重装英雄列表（受 `args_system[4]` 影响，可能排除末日铁拳） |
| `sys_damage` | 105 | 输出英雄列表（受 `args_system[4]` 影响，可能包含末日铁拳） |
| `sys_support` | 106 | 支援英雄列表 |
| `sys_touch_attacks` | 110 | 近战攻击型英雄与对应按钮映射表 |
| `cd_lucio_cd_dec` | 23 | 卢西奥音障的冷却缩减特殊值（0.100） |
| `ch_normal_attack_dist` | 24 | （用途待确认） |
| `ca_zenyata_armor_heros` | 25 | （用途待确认） |
| `i_sys_score_offset` | 102 | 比分偏移阈值，默认值 15 |

### 1.4 系统运行时变量

| 变量名 | 索引 | 说明 |
|---|---|---|
| `random` | 0 | 随机数种子，每 0.1 秒在 `随机数` 规则中刷新为 `随机实数(0, 1)` |
| `sys_ultra_tmp` | 109 | 能量运营全局临时数组，主循环与工作线程之间传递数据用 |

---

## 2. 玩家变量

### 2.1 系统层变量（所有英雄共用）

| 索引 | 变量名 | 说明 |
|---|---|---|
| 0 | `d_sys_cd` | 全局冷却缩减值（百分比）。`系统-技能冷却-*` 规则用它来减少各按钮冷却 |
| 1 | `i_sys_pre_speed` | 上一帧的实际移速加成值。`sys_speed` 规则用它检测变化 |
| 2 | `i_sys_speed` | 当前移速加成值（百分比）。上限 125% |
| 3 | `a_sys_flags` | （用途待确认） |
| 4 | `i_sys_timer_loop` | （当前未使用） |
| 11 | `sys_main_tank` | 该玩家识别出的主坦对象。`系统-识别主坦` 规则维护 |
| 28 | `sys_hp_percent` | 生命百分比加成数组 |
| 29 | `sys_global_hp_pos` | 静态生命已应用标记 |
| 35 | `a_sys_ultimate_efficiency` | （已注释规则中遗留） |
| 53 | `sys_no_effect_cnt` | 易伤清理相关计时 `[0]=开始时间, [1]=持续时间` |
| 82 | `sys_projectile_speed` | 弹道速度修正数组 |
| 104 | `sys_static_max_hp` | 英雄**设计基准生命值**缓存，由 `系统-最大生命值` 规则从 `sys_hero_hp` 读取并维护。注意：它**不是**运行时实际最大生命值（`最大生命值()` 会随临时生命池动态变化），而是用于 AI 血量百分比计算、治疗公式等逻辑的**固定基准** |
| 105 | `sys_default_status_pool` | **核心资源池**。数组的数组，每条资源记录的结构见 `system-framework.md` |
| 106 | `a_sys_user_status` | 玩家状态位数组。索引与 `t_enum_*` 枚举对应，如 `[9]`=荆棘层数、`[12]`=免控层数、`[13]`=金甲层数、`[23]`=负面状态种类数（通用计数器，帧级更新，任何规则/条件可直接读取，"系统-状态-免控"的受控判定亦读此值） |
| 107 | `sys_default_status_pool_i` | 资源回收子程序的内部循环索引 |
| 109 | `sys_softirq` | 软中断/信号数组。`能量运营` 系统用它做线程同步（如 `[6]`、`[7]` 作为跨规则触发信号） |
| 114 | `sys_is_ai` | 标记该玩家是否为 AI。`系统-判断AI` 规则通过玩家名是否包含英雄名来判断 |
| 115 | `sys_ultra_score` | 该英雄的能量运营评分缓存（从 `sys_ultra_rating` 拷贝） |
| 116 | `sys_ultra_reasons` | 当前玩家的进攻/支援理由值 `[进攻, 支援]` |
| 117 | `sys_ultra_lock` | `[0]` 大招是否被锁定（`真`/`假`）；`[1]` 当前锁定概率累加值 |
| 118 | `sys_temp` | 通用临时变量（仅限无等待的规则内暂存）；`[0]` 被"系统-状态-免控"跨等待持有，`[1]`/`[2]` 由"系统-负面状态-技能标记"使用 |
| 119 | `sys_button_list` | 按钮禁用计数器数组，长度与 `a_sys_all_buttons` 一致。某项 >0 时对应按钮被禁用 |
| 121 | `i_sys_object_damage` | 对物攻击力加成数组：`[0]` 当前百分比（-90~+∞，代码中通过 `较大(-90, ...)` 限制下限），`[1]` 上一帧值，`[2]` 对英雄伤害恢复调整 ID。由 `sys_object_damage` 规则维护 |

### 2.2 英雄专属变量（按英雄分组）

下表只列出变量名和核心用途的**一句话描述**。具体数组索引含义请参考各英雄规则内的行尾注释。

| 英雄 | 变量名 | 核心用途 |
|---|---|---|
| **猎空** | `tracer_energy` | 能量机制状态数组（能量值、过热标记、冷却计时等） |
| **骇灾** | `vars_hazard` | 技能状态数组 |
| **布丽吉塔** | `brigitte_healflag` | 无形治疗状态 `[0]=目标, [1]=计时器` |
| | `brigitte_q_index` | 集结号令相关索引 |
| | `brigitte_demage_record` | 伤害记录 |
| | `buligita_players` | （可能为 typo，用途待确认） |
| **天使** | `mercy_q` | 终极技能状态 |
| **回声** | `echo_target` | 人格复制目标 |
| **莱因哈特** | `reinhardt_shield` | 护盾状态数组 `[0]=计时器` |
| **末日铁拳** | `doomfist_count` | 火箭重拳计数器 |
| | `doomfist_timer` | 通用计时器 |
| | `doomfistr_only` | 单杀标记计时 |
| **雾子** | `kiriko_heal_target` | 自动治疗目标数组 |
| | `kiriko_heal_pos` | 治疗弹道起点位置 |
| | `kiriko_q_record` | 终极技能记录 |
| | `kiriko_headshots` | 爆头计数 |
| **美** | `mei_s_timer` | S（急冻）计时器 |
| | `mei_Q_center` | Q 中心位置 |
| | `mei_Q_vec` | Q 方向向量 |
| | `mei_ice_pos` | 冰锥位置/状态 |
| | `mei_e_pos` | E 位置 |
| | `mei_freeze` | 冰冻状态数组 |
| | `mei_e_timer` | E 计时器 |
| | `mei_Q_overheal` | Q 超量治疗 |
| | `mei_pulsar` | 脉冲星状态 |
| **查莉娅** | `zarya_hurt` | 受伤计时 |
| | `zarya_energy` | 通用能量状态 `[0]=能量值, [1]=计时器` |
| | `zarya_e_target` | E 技能目标数组 |
| | `zarya_hp_record` | 生命记录 |
| | `zarya_hp_record_tmp` | 临时生命记录 |
| | `zarya_weaken` | 弱化状态 |
| | `zarya_heal_inc` | 治疗增量 |
| **半藏** | `hanzo_focus` | 专注状态 |
| **路霸** | `roadhog_mates_flag` | 队友阵亡标记（用于"单打独斗"被动） |
| | `roadhog_index` | 索引 |
| | `roadhog_robot` | 机器人标记 |
| **无漾** | `wuyang_hit` | 命中计数/状态 |
| **卡西迪** | `cassidy_distance` | 距离相关状态（暴击倍率计算） |
| | `cassidy_demage` | 伤害记录 |
| **死神** | `reaper_q_begin` | Q 开始标记 |
| **黑影** | `sombra_vars` | 统一状态数组：`[0]`=伤害入侵累计伤害记录（存于被攻击方）、`[1]`=伤害入侵攻击者黑影（存于被攻击方）、`[2]`=被入侵完成标记（存于被攻击方）、`[3]`=EMP 临时目标玩家；入侵计时与右键治疗标记改用通用定时器 `a_sys_timers[28]` / `[27]` |
| **D.Va** | `dva_armor_recover` | 护甲恢复状态数组 |
| **法老之鹰** | `pharah_timer` | 通用计时器数组 |
| **破坏球** | `wrecking_ball_dec` | 衰减值 |
| | `wrecking_ball_players` | 关联玩家 |
| | `wrecking_ball_dec_id` | 实体 ID |
| **拉玛刹** | `ramattra_turret` | 炮塔状态 |
| | `ramattra_absorb` | 吸收状态数组 `[0]=吸收量` |
| **安娜** | `ana_ring` | 生物手雷光环位置 `[0], [1]` |
| **弗蕾娅** | `freja_attack` | 攻击状态数组 `[0]=计时器` |
| **温斯顿** | `winston_block` | 屏障状态数组 `[3]=计时器` |
| | `winston_power` | 能量状态 |
| **探奇** | `venture_skill_record` | 技能记录 `[0]=计时器` |
| **斩仇** | `vendetta_vars` | 复仇机制状态数组 `[6]=标记位置` |
| **安燃** | `anran_args` | 参数状态数组 `[0]=计时器` |
| **西格玛** | `sigma_battery_pos` | 炮台位置 |
| | `sigma_battery_pic` | 炮台实体 |
| | `sigma_battery_target` | 炮台目标 |
| | `sigma_r_pos` | 大招位置 |
| | `sigma_has_barrier` | 护盾存在标记 |
| **狂鼠** | `junkrat_args` | 参数数组 `[1]=计时器` |
| **巴蒂斯特** | `baptiste_shift_hp` | shift 生命 `[0]=计时器` |
| **禅雅塔** | `zenyata_target` | 追踪弹目标 |
| **士兵：76** | `soldier_cd` | 冷却状态 |
| **朱诺** | `juno_count` | 计数数组 `[1]=计时器` |
| **秩序之光** | `symmetra_Q_effect` | Q 效果状态 |
| | `symmetra_Q_players` | Q 影响玩家 |
| | `symmetra_Q_inedx` | （typo）索引 |
| | `symmetra_demage` | 伤害数组 `[2]=计时器` |
| **毛加** | `mauga_flag` | 状态标志数组 `[2]=计时器` |
| | `mauga_range` | 范围值 |
| | `mauga_s_players` | S 影响玩家 |
| | `mauga_e_record` | E 记录 |
| **渣客女王** | `junkerqueen_effect` | 效果状态 |
| | `junkerqueen_timer` | 通用计时器 |
| | `junkerqueen_players` | 关联玩家 |
| | `junkerqueen_flag` | 标志 |
| **黑百合** | `widowmaker_hp_pool` | 生命池 ID |
| | `widowmaker_hp_pool_timer` | 生命池计时器 |
| **卢西奥** | `lucio_debuff_clear` | 减益清除 |
| | `lucio_slice_dec` | 切片衰减 |
| | `lucio_players` | 关联玩家 |
| **莫伊拉** | `moira_vars` | 重做后统一状态数组，仅用 `[0]`=生化腐蚀(虚弱)折算伤害池(存于被攻击方)；受控种类数已上移为通用计数器 `a_sys_user_status[t_enum_status_debuff=23]`（"系统-负面状态计数"维护）；技能命中的控制标记已抽为公共规则"系统-负面状态-技能标记"（暂存用 `sys_temp[1]/[2]`，不占本数组）；E减速("Moira Slow Debuff")/E加速("Moira Haste")的层数直接由 `sys_default_status_pool` 的 `t_enum_speed` 条目计数，不占本数组 |
| **源氏** | `genji_e_target` | E 技能目标 |
| **伊拉锐** | `illari_poison` | 中毒状态 |
| | `illari_i` | 通用状态 |
| **瑞稀** | `mizuki_args` | 参数数组 |
| **托比昂** | `torbjorn_save` | 保存状态 |
| **索杰恩** | `sojourn_Q_demage_count` | Q 伤害计数 `[0]=计时器` |
| | `sojourn_bullet_count` | 弹药计数 |

> **注**：变量 60 (`W`)、61 (`V`)、102 (`debug_2`) 为临时/调试变量，无固定语义。

---

## 3. 子程序列表

| 编号 | 名称 | 触发方式 | 用途 |
|---|---|---|---|
| 0 | `remove_default_status` | `调用子程序(remove_default_status)` | 资源回收执行。根据 `sys_default_status_pool_i` 指向的记录类型，执行对应的消除/停止/回退操作 |
| 1 | `do_energy_hp_loop` | （无） | **已弃用**。子程序列表中保留声明，但 `app.ow` 中无对应规则实现 |
| 10 | `cb_ramattra_overheal` | `调用子程序(cb_ramattra_overheal)` | 拉玛刹超量治疗回调（在资源回收中被条件注释触发） |

> 子程序在**调用者所在线程**中同步执行。子程序规则的事件格式为 `事件 { 子程序; 名称; }`。

---

## 4. 规则前缀索引

| 前缀 | 含义 | 示例 |
|---|---|---|
| `常量` | 全局变量初始化 | `常量`、`随机数` |
| `回合之间释放资源` | 回合切换时的资源清理 | — |
| `用户名` | AI 机器人重命名 | — |
| `系统-` | 基础设施规则 | `系统-判断AI`、`系统-最大生命值`、`系统-静态生命`、`系统-技能冷却-*`、`系统-按钮禁用-*`、`系统-状态-*`、`系统-英雄初始化`、`系统-识别主坦` |
| `能量运营-` | AI 大招管理系统 | `能量运营-主循环`、`能量运营-分数中断`、`能量运营-队伍1/2-禁用中断` |
| `职责被动-` | 队伍构成被动加成 | `职责被动-保护辅`、`职责被动-增伤辅`、`职责被动-长枪`、`职责被动-自由人` |
| `终极AI-` | AI 自动开大逻辑 | `终极AI-卢西奥`、`终极AI-禅雅塔` 等 |
| `英雄名-` | 英雄专属规则 | `猎空-被动:时空虚化`、`美-Q:暴雪射线`、`拉玛刹-技能:吸收` |
| `sys_` / `a_sys_` / `d_sys_` / `i_sys_` | 系统级变量/规则 | 见上文变量表 |

---

## 5. 快速查询：新增英雄需要哪些变量

如果新增英雄 `foo`，至少需要检查和可能新增的变量位置：

1. **全局变量**：`args_foo`（参数数组）
2. **玩家变量**：`foo_xxx`（状态/计时器，数量视机制而定）
3. **全局数组**：`sys_hero_hp`、`ca_sys_global_hp`、`sys_ultra_rating`、`a_sys_herotype`、`a_sys_init_count`
4. **系统规则**：`常量`（初始化 args）、`系统-英雄初始化`（注册 INIT 逻辑）、`全局定时器`（如有计时器）、`系统-最大生命值`（自动，只需改表）
5. **可选**：`终极AI-foo`（AI 大招支持）

