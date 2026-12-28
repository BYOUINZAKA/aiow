# NGOW 变量与枚举速查表

> 本文档只记录**系统级变量、枚举与子程序契约**；具体数值、行号、变量空位和英雄专属数组的当前槽位定义请直接查阅 `app.ow` 的 `变量` 块、`常量` 规则及对应英雄规则。

---

## 1. 全局变量

### 1.1 类型枚举（`t_enum_*`）

按三大连续区间分区，用于 SoA 状态池（`pool_type`）与统一状态表（`a_sys_user_status[t_enum_*]` / `a_sys_pre_status[t_enum_*]`）：

| 值 | 区间 | 变量名 | 含义 | 入池 / 回收行为 |
|---|---|---|---|---|
| 1 | 句柄 `1~10` | `t_enum_hp_pool` | 临时生命池 | 自动抓 `最后创建的生命池` / `移除玩家的生命池` |
| 2 | 句柄 `1~10` | `t_enum_real_hp_pool` | 静态/真实生命池 | 自动抓 `最后创建的生命池` / `移除玩家的生命池` |
| 3 | 句柄 `1~10` | `t_enum_damage_adjust` | 伤害调整 | 自动抓 `上一个伤害调整ID` / `停止伤害调整` |
| 4 | 句柄 `1~10` | `t_enum_heal_adjust` | 治疗调整 | 自动抓 `上一个治疗调整ID` / `停止治疗调整` |
| 5 | 句柄 `1~10` | `t_enum_effect` | 视觉/实体效果 | 自动抓 `最后创建的实体` / `消除效果` |
| 6 | 句柄 `1~10` | `t_enum_map_text` | 地图文本 | 自动抓 `上一个文本ID` / `消除地图文本` |
| 7 | 句柄 `1~10` | `t_enum_map_line_text` | 进度条地图文本 | 自动抓 `上一个文本ID` / `消除进度条地图文本` |
| 8 | 句柄 `1~10` | `t_enum_uhd_text` | HUD 文本 | 自动抓 `上一个文本ID` / `消除HUD文本` |
| 9 | 句柄 `1~10` | `t_enum_assists` | 助攻标记 | 自动抓 `上一个助攻ID` / `停止助攻` |
| 10 | 句柄 `1~10` | `t_enum_heal_continued` | 持续治疗 | 自动抓 `上一个持续治疗效果ID` / `停止持续治疗` |
| 11 | 数值 `11~20` | `t_enum_speed` | 移速修正（%） | `do_add_pool` 自动 `+=`、`remove_default_status` 统一 `-=` `a_sys_user_status[11]`（`sys_speed` 监听） |
| 12 | 数值 `11~20` | `t_enum_move_cd` | 冷却缩减比例 | 同上，操作 `a_sys_user_status[12]`（`系统-技能冷却` 监听） |
| 13 | 数值 `11~20` | `t_enum_status_immunity` | 免控层数 | 同上，操作 `a_sys_user_status[13]` |
| 14 | 数值 `11~20` | `t_enum_status_thorns` | 荆棘反伤比例 | 同上，操作 `a_sys_user_status[14]` |
| 15 | 数值 `11~20` | `t_enum_drain` | 生命汲取比例 | 同上，操作 `a_sys_user_status[15]` |
| 16 | 数值 `11~20` | `t_enum_status_golden` | 金甲层数 | 同上，操作 `a_sys_user_status[16]` |
| 17 | 数值 `11~20` | `t_enum_status_recover` | 复苏层数（预留） | 同上，操作 `a_sys_user_status[17]` |
| 18 | 数值 `11~20` | `t_enum_hp_percent` | 最大生命百分比偏移 | 同上，操作 `a_sys_user_status[18]`（`sys_hp_percent` 监听） |
| 19 | 数值 `11~20` | `t_enum_projectile_speed` | 弹道速度修正（%） | 同上，操作 `a_sys_user_status[19]`（`sys_projectile_speed` 监听） |
| 20 | 数值 `11~20` | `t_enum_object_damage` | 对物攻击力加成（%） | 同上，操作 `a_sys_user_status[20]`（`sys_object_damage` 监听，`a_sys_pre_status[0]` 存人物抵消句柄） |
| 21 | 特殊 `21~23` | `t_enum_disable_button` | 按钮禁用层数 | 入池自动 `sys_button_list[...] += 1` / 回收 `-= 1` |
| 22 | 特殊 `21~23` | `t_enum_timer` | 纯标签计时占位（如 `INIT`、CC 标记） | 无清理动作，仅到期移除 |
| 23 | 特殊 `21~23` | `t_enum_status_debuff` | 负面状态种类数（通用计数器） | 不入池，仅作 `a_sys_user_status[23]` 索引 |

> **注意**：`t_enum_hp_pool`（1）与 `t_enum_real_hp_pool`（2）回收动作等价（均为 `移除玩家的生命池`），区分用于半藏破临时池与 D.Va 脱机甲清静态池时的按类型过滤。

### 1.2 英雄参数数组（`args_*`）

> 历史 `args_*` 全局调参数组已全部退役内联；新机制参数直接写在对应规则内并附 `【调参】` 中文注释。

### 1.3 系统配置数组

| 变量名 | 索引 | 说明（具体当前数值见 `app.ow` 对应初始化规则） |
|---|---|---|
| `args_system` | 100 | 系统级常量数组：`[0]` 全局 tick 步长、`[1]` 资源回收 yield 间隔、`[3]` 全局定时器递减步长、`[4]` 末日铁拳是否为输出、`[7]` 技能冷却单轮结算基数等，具体值见 `常量` 规则 |
| `ca_sys_global_hp` | 103 | **实际血量特例校准表**（驱动 `系统-静态生命`）：仅存非常规配置（西格玛/D.Va/查莉娅/布丽吉塔/猎空/源氏）；同构组（+150生命池 / +150护甲池 / +25生命池）在 `系统-静态生命` 中按英雄列表直接匹配 |
| `sys_hero_hp` | 107 | **55 英雄平铺索引表**（与 `sys_hero_hp_str`、`a_sys_ai_name`、`ai_ult_cfg` 下标精确对齐） |
| `sys_hero_hp_str` | 62 | **设计基准生命值 Base36 编码串**（55 字节，每字符解码值 `× 25` 即基准总血量，驱动 `系统-最大生命值` 写入 `sys_static_max_hp` 缓存与回声复制补甲） |
| `a_sys_herotype` | 99 | 职责分类表：`[0]` 增伤辅、`[1]` 保护辅、`[2]` 长枪、`[3]` 自由人 |
| `a_sys_init_count` | 96 | 英雄初始化白名单：其中的英雄在 `系统-英雄初始化` 中执行一次性初始化逻辑 |
| `a_sys_move_skills` | 97 | 位移技能英雄表：使用技能 1 时 `sys_speed` 按规则衰减移速加成 |
| `a_sys_notices` | 98 | （已注释）英雄提示文本表 |
| `a_sys_all_buttons` | 101 | 全部按钮枚举数组，与 `sys_button_list` 索引对齐 |
| `sys_tank` | 104 | 重装英雄列表（受 `args_system[4]` 影响） |
| `sys_damage` | 105 | 输出英雄列表（受 `args_system[4]` 影响） |
| `sys_support` | 106 | 支援英雄列表 |
| `sys_touch_attacks` | 110 | 近战攻击型英雄与对应按钮映射表 |
| `cd_lucio_cd_dec` | 23 | 卢西奥音障的冷却缩减特殊值 |
| `ch_normal_attack_dist` | 24 | （用途待确认） |
| `ca_zenyata_armor_heros` | 25 | （用途待确认） |
| `i_sys_score_offset` | 102 | 比分偏移阈值 |
| `args_tug` | 44 | 战线拉锯模式参数数组（比赛时长、得分速率、胜利分、争夺门槛/滞回分差、机动推进出门加速等），在 `战线拉锯-主循环` 中初始化，具体数值直接查源码 |
| `ai_ult_cfg` | 60 | AI 大招 Base36 编码配置表（42 槽按 `sys_hero_hp` 索引 `0..41` 对齐，`"0"` 跳过非 AI 与二次确认型英雄[秩序之光/巴蒂斯特/西格玛]） |
| `ai_ult_dict` | 61 | AI 大招 Base36 解码字典 `"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"` |

### 1.4 系统运行时变量

| 变量名 | 索引 | 说明 |
|---|---|---|
| `random` | 0 | 随机数种子，在 `随机数` 规则中周期刷新为 `随机实数(0, 1)` |
| `sys_tug` | 43 | 战线拉锯运行时数组：`[0][2]` 锚点 A/B、`[5][6]` 秒池 1/2、`[7][8]` 总分 1/2、`[9]` 中断号、`[13]` 池差、`[14]` 状态标记（0=计分/1=争夺/2=准备/3=预备/4=终局输出）、`[15]` 本拍单位得分倍率（正=队1/负=队2/0=无得分）、`[16]` 机动推进地图标记、`[18]` 本 30s 争夺秒数（具体逻辑见 `战线拉锯-*` 规则） |
| `sys_rec` | 44 | 对局记录开关与开局时间戳（准备期前读自地图工坊开关，开启后在「开始准备！」时覆写为 `总计消耗时间` 作为真值兼对局起点） |

---

## 2. 玩家变量

### 2.1 系统层变量（所有英雄共用）

| 索引 | 变量名 | 说明 |
|---|---|---|
| 0 | `pool_val` | SoA 状态池负载数组（句柄 ID / `数组(target, delta)` / `数组(owner, btn)`），与 `pool_type` 等长对齐 |
| 1 | `a_sys_pre_status` | 数值状态监听器的上次同步值缓存数组（`[t_enum_speed]`、`[t_enum_hp_percent]`、`[t_enum_projectile_speed]`、`[t_enum_object_damage]`）；`[0]` 专存 `sys_object_damage` 人物伤害抵消调整句柄 |
| 2 | `pool_end` | SoA 状态池截止时间戳数组（`>0` 截止时刻、`-1` 永久、`0` 立即回收），与 `pool_type` 等长对齐 |
| 3 | `a_sys_flags` | 资源回收工作变量：`[0]` 类型、`[1]` 负载、`[2]` 所属玩家、`[3]` 待删下标（`<0` 不删槽位，供 Upsert 原地覆写）。仅供 `remove_default_status` 无等待使用 |
| 4 | `i_sys_timer_loop` | 通用短循环变量（`系统-英雄初始化` 美/温斯顿等） |
| 11 | `sys_main_tank` | 该玩家识别出的主坦对象。`系统-识别主坦` 规则维护 |
| 28 | `pool_hero` | SoA 状态池英雄过滤数组（`空` 不绑英雄），与 `pool_type` 等长对齐 |
| 29 | `sys_global_hp_pos` | 静态生命已应用标记 |
| 35 | `a_sys_ultimate_efficiency` | （已注释规则中遗留） |
| 53 | `projectile_args` | 抛物线落点模拟 `do_projectile_land` 传参/返回变量 |
| 60 | `a_sys_pool_args` | `do_add_pool` / `do_refresh_status_pool` 同步传参变量（调用后清 `空`） |
| 82 | `pool_tag` | SoA 状态池标签字符串数组（支持 `数组包含(p.pool_tag, Tag)` 直接查询），与 `pool_type` 等长对齐 |
| 104 | `sys_static_max_hp` | 英雄**设计基准生命值**缓存，由 `系统-最大生命值` 规则从 `sys_hero_hp` 读取并维护。注意：它**不是**运行时实际最大生命值（`最大生命值()` 会随临时生命池动态变化），而是用于 AI 血量百分比计算、治疗公式等逻辑的**固定基准** |
| 105 | `pool_type` | **核心 SoA 状态池类型数组**（`1~23`），与 `pool_val`/`pool_end`/`pool_hero`/`pool_tag` 严格 1:1 对齐，结构见 `system-framework.md` |
| 106 | `a_sys_user_status` | 统一数值/计数状态数组，索引严格对齐 `t_enum_*`：`[11]` 移速、`[12]` 减 CD、`[13]` 免控、`[14]` 荆棘、`[15]` 吸血、`[16]` 金甲、`[17]` 复苏、`[18]` 百分比血量、`[19]` 弹速、`[20]` 对物伤害、`[23]` 负面状态种类数 |
| 107 | `sys_default_status_pool_i` | `系统资源回收` 倒序循环索引 |
| 108 | `sys_tug_s` | 战线拉锯玩家暂存数组：`[0]` 压平后的当前位置；`[6]` 已响应中断号；`[7]` 推进度 s（水平距离比 d(A)/(d(A)+d(B))，连续无跳变，0=队1重生点，0.5=两锚点中分线，1=队2重生点）。懒初始化于 `战线拉锯-计分` |
| 109 | `sys_softirq` | 软中断/信号数组，用于跨规则传递状态、目标与计时信号；具体索引含义由各使用规则约定 |
| 114 | `sys_is_ai` | 标记该玩家是否为 AI。`系统-判断AI` 规则通过玩家名是否包含英雄名来判断 |
| 44 | `rec_h` | 对局记录：终局循环输出各英雄数据时的当前英雄常量暂存 |
| 115 | `rec_heroes` | 对局记录：开局后使用过的英雄数组（按首次出场顺序去重，与 `rec_hero_sec` 平行对齐） |
| 116 | `rec_hero_sec` | 对局记录：对应 `rec_heroes` 各英雄的局内使用秒数数组 |
| 117 | `rec_tug` | 对局记录：玩家战线贡献与事件缓存数组：`[0]` 实际推进得分贡献（全队之和≈队伍总分）、`[1]` 每拍推进度累计（推进意愿/前压度）、`[2]` 待冲刷的 `[NGOW] C` 大招充能满事件串、`[3]` 待冲刷的 `[NGOW] U` 大招释放事件串、`[4]` 待冲刷的 `[NGOW] K` 击杀事件串 |
| 118 | `sys_temp` | 通用临时变量（仅限无等待的规则内暂存）；`[0]` 被"系统-状态-免控"跨等待持有，`[1]`/`[2]` 由"系统-负面状态-技能标记"使用 |
| 68 | `softlock_args` | 通用软锁定目标识别入参、临时存储与返回值：`[0]`=目标队伍、`[1]`=最大距离、`[8]`=可选严格模式，`[2]`–`[7]` 为子程序内部临时位；先按射线门控与距离×夹角正弦回退选出目标，严格模式再校验结果的 15° 夹角和视线，不符合返回 `空`。调用后整体覆盖为目标玩家或 `空`。返回值不得跨等待使用，需立即转存到调用方专有变量 |
| 119 | `sys_button_list` | 按钮禁用计数器数组，长度与 `a_sys_all_buttons` 一致。某项 >0 时对应按钮被禁用 |

### 2.2 英雄专属变量（按英雄分组）

下表只列出变量名和核心用途的**一句话描述**。具体数组索引含义请参考各英雄规则内的行尾注释。

| 英雄 | 变量名 | 核心用途 |
|---|---|---|
| **猎空** | `tracer_energy` | 能量机制状态数组（能量值、过热标记、冷却计时等） |
| **骇灾** | `vars_hazard` | 技能状态数组 |
| **布丽吉塔** | `brigitte_healflag` | 无形治疗状态 `[0]=目标, [1]=计时器` |
| | `brigitte_q_index` | 集结号令相关索引 |
| | `brigitte_demage_record` | 伤害记录；`[2]` 为发甲目标专有存储，在等待前保存 `softlock_args` 返回值并供等待后读取 |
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
| **美** | `mei_s_timer` | 冰刺墙来源/伤害间隔；`[2]` 为冰晶风暴结算 Index（每跳 0.2 秒，兼作减速轮转、持续时长与冷却返还依据） |
| | `mei_Q_center` | Q 中心位置 |
| | `mei_Q_vec` | Q 方向向量 |
| | `mei_ice_pos` | 冰锥位置/状态 |
| | `mei_freeze` | 冰冻状态数组 |
| | `mei_e_timer` | E 计时器 |
| | `mei_Q_overheal` | Q 超量治疗 |
| | `mei_pulsar` | 脉冲星状态 |
| **查莉娅** | `zarya_hurt` | 受伤计时 |
| | `zarya_energy` | 通用能量状态 `[0]=能量值, [1]=计时器` |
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
| **死神** | `reaper_q_begin` | 通用状态数组：`[0]`/`[1]`=Q 开始时间与持续时间、`[2]`/`[3]`=灵魂之球位置与拾取者、`[4]`–`[7]`=恐惧霰弹临时参数、`[8]`=E 锁定目标（传送后 2.5 秒距离增伤期间禁止覆盖）、`[9]`=E 传送落点、`[10]`=E 预览阶段的地图文本 ID、`[11]`=E 规则内的确认按钮（人类为主要攻击，AI 为互动） |
| **黑影** | `sombra_vars` | 统一状态数组：`[0]`=伤害入侵累计伤害记录（存于被攻击方）、`[1]`=伤害入侵攻击者黑影（存于被攻击方）、`[3]`=EMP 临时目标玩家；入侵计时、右键治疗标记与入侵冷却改用通用定时器 `a_sys_timers[28]` / `[27]` / `[29]` |
| **D.Va** | `dva_armor_recover` | 护甲/矩阵循环状态数组：`[0]`=阻挡量记录、`[1]`=反击火箭阻挡量记录、`[2]`=生命池轮换序号、`[4]`=回血目标列表、`[5]`=本次治疗量、`[6]`=矩阵回血参数数组（`[0]`~`[2]`=原点/前/右，`[3]`~`[6]`=近端半宽/半高与远端半宽/半高）、`[7]`=矩阵回血上方向 |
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
| 0 | `remove_default_status` | `调用子程序(remove_default_status)` | 资源回收执行。按 `a_sys_flags = 数组(type, val, owner, idx)` 执行清理，`idx >= 0` 时同步从 `owner` 的 5 条 SoA 数组移除该槽位 |
| 1 | `do_energy_hp_loop` | （无） | **已弃用**。子程序列表中保留声明，但 `app.ow` 中无对应规则实现 |
| 2 | `do_clean_debuff` | `调用子程序(do_clean_debuff)` | 净化原生控制状态并通过 `do_refresh_status_pool` 同步清理 `pool_tag` 含 `"|Debuff|"` 的状态池条目 |
| 3 | `do_refresh_status_pool` | `调用子程序(do_refresh_status_pool)` | 状态池刷新/删除：传参 `a_sys_pool_args = [tag, dur, owner]`，默认 `字符串包含` 匹配；`dur > 0` 刷新 `pool_end`，`<=0`/省略同步倒序清理移除全部匹配条目 |
| 4 | `do_projectile_land` | `调用子程序(do_projectile_land)` | 抛物线投掷物落点模拟（传参/返回 `projectile_args`） |
| 5 | `do_add_pool` | `调用子程序(do_add_pool)` | 统一入池：传参 `a_sys_pool_args = [type, dur, tag, val, owner, limit, no_hero]`，句柄自动抓寄存器、数值/禁键自动施加、`limit >= 1` 触发同 `tag` FIFO 限层淘汰并尾插 |
| 6 | `do_softlock_target` | `调用子程序(do_softlock_target)` | 通用软锁定目标识别：固定 9 次射线检测，15° 门控内取最近目标；默认空集合回退到距离×夹角正弦，`softlock_args[8] == 真` 时对选出的目标追加 15° 夹角与视线校验，不符合返回 `空` |
| 10 | `cb_ramattra_overheal` | `调用子程序(cb_ramattra_overheal)` | 拉玛刹超量治疗回调（在资源回收中被条件注释触发） |
| 20 | `ai_press` | `调用子程序(ai_press)` | 终极 AI 按键执行（按 `终极技能` 0.1s） |

> 子程序在**调用者所在线程**中同步执行。子程序规则的事件格式为 `事件 { 子程序; 名称; }`。

---

## 4. 规则前缀索引

| 前缀 | 含义 | 示例 |
|---|---|---|
| `常量` | 全局变量初始化 | `常量`、`随机数` |
| `回合之间释放资源` | 回合切换时的资源清理 | — |
| `用户名` | AI 机器人重命名 | — |
| `系统-` | 基础设施规则 | `系统-判断AI`、`系统-最大生命值`、`系统-静态生命`、`系统-技能冷却`、`系统-按钮禁用-*`、`系统-状态-*`、`系统-英雄初始化`、`系统-识别主坦` |
| `能量运营-` | 已废弃，仅以注释保留 | `能量运营-主循环`、`能量运营-分数中断`、`能量运营-队伍1/2-禁用中断` |
| `职责被动-` | 队伍构成被动加成 | `职责被动-保护辅`、`职责被动-增伤辅`、`职责被动-长枪`、`职责被动-自由人` |
| `系统-AI大招-*` / `子程序-ai_press` | 现役 AI 自动开大与大招期控制逻辑 | `系统-AI大招-释放`、`系统-AI大招-大招期控制`、`子程序-ai_press` |
| `英雄名-` | 英雄专属规则 | `猎空-被动:时空虚化`、`美-Q:暴雪射线`、`拉玛刹-技能:吸收` |
| `sys_` / `a_sys_` / `d_sys_` / `i_sys_` | 系统级变量/规则 | 见上文变量表 |

---

## 5. 快速查询：新增英雄需要检查的位置

如果新增或重做英雄 `foo`，在 `app.ow` 中按需检查：

1. **玩家变量**：`foo_vars`（或按需声明状态/计时器变量，优先复用单个数组节省槽位；不再新增全局 `args_foo`）
2. **全局数组**：`sys_hero_hp`、`ca_sys_global_hp`、`a_sys_herotype`、`a_sys_init_count`（如需要一次性初始化）
3. **系统规则**：`系统-英雄初始化`（注册 INIT 逻辑）、`全局定时器`（如需通用计时器）
4. **可选**：按 `sys_hero_hp` 索引在 `全局.ai_ult_cfg` 中填入对应 Base36 配置码（AI 大招支持）

