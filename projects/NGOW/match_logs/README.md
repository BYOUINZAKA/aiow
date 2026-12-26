# NGOW 对局记录归档

本目录用于归档 NGOW 对局日志，供后续分析玩家实力、人机水平、英雄特性、版本风向与平衡性。

## 目录结构

```text
match_logs/
├── README.md        ← 采集流程与日志格式说明
├── raw/             ← 原始日志（.txt，首行附带 # META 代码版本记录）
├── parsed/          ← 结构化解析结果（.json，由采集脚本同步生成或 --backfill 批量补齐）
├── snapshots/       ← 未提交代码测试时自动留存的 app.ow diff（.patch）
└── reports/         ← 分析报告（.md）
```

命名规则：`YYYY-MM-DD_HHMM_<地图名>.txt`（如 `raw/2026-12-15_2130_埃斯佩兰萨.txt`）。

## 一次性游戏内设置（PC 房主）

1. 打开游戏 `选项 → 游戏性 → 常规 → 自定比赛 - 地图工坊`，同时开启：
   - **启用地图工坊查看器**
   - **启用地图工坊查看器日志文件**（首次开启建议重启一次游戏生效）
2. 房间 `地图工坊设置 → 对局记录 → 开启对局记录` 设为开启（仅控制是否打日志，**不影响正常游戏流程与结算**）。
3. 正常打完比赛：达到 1000 分或时间到后，全员错峰写完终局数据（约 0.65 秒）即刻正常结算胜利，游戏客户端自动将本局日志落盘到 `Documents\Overwatch\Workshop\Log_*.txt`。

## 全自动采集（零操作）

开玩前双击 [`tools/start_log_watcher.bat`](../tools/start_log_watcher.bat)（或运行 [`tools/watch_match_logs.py`](../tools/watch_match_logs.py)）：

```bash
python projects/NGOW/tools/watch_match_logs.py
```

1. 自动定位 `Documents\Overwatch\Workshop`（兼容 OneDrive 文档目录重定向），启动时补扫未归档日志并持续监听新文件。
2. 每局结束游戏自动落盘后，脚本确认写入稳定、按 `[NGOW]` 行内容 SHA-1 去重，自动归档至 `raw/` 与 `parsed/`，首行写入 `# META | time=... | commit=...`；若 `app.ow` 有未提交修改，自动在 `snapshots/` 保存 `.patch` 快照。
3. 忘记提前开监听也没关系，打完一批后直接跑一次批量补扫即可：
   ```bash
   python projects/NGOW/tools/watch_match_logs.py --scan
   python projects/NGOW/tools/watch_match_logs.py --once path/to/Log_xxx.txt
   python projects/NGOW/tools/watch_match_logs.py --backfill
   ```

## 日志格式

每条日志行首自带 `[HH:MM:SS]` 时间戳，解析器自动提取时间戳并向后兼容历史 `N` 快照及旧版 `MATCH/FLOW/PLAYER/HERO/STAT/STAT2` 格式：

```text
[NGOW] B|<队1重生点坐标>|<队2重生点坐标>
[NGOW] F|<队1分>|<队2分>|<本段争夺秒>
[NGOW] T|<争夺态1/0>|<队1推进池>|<队2推进池>
[NGOW] C|<玩家>|<英雄>|<位置>
[NGOW] U|<玩家>|<英雄>|<位置>
[NGOW] K|<击杀者>:<击杀者英雄>|<击杀者位置或0>|<被击杀者>:<被击杀者英雄>|<被击杀者位置>|<事件技能或0>|<事件伤害>[*|#]
[NGOW] M|<地图>|(<目标点索引>, <对局秒数>, 0)|(<队1分>, <队2分>, 0)
[NGOW] P|<玩家名>|(<队伍1/2>, <是否AI 1/0>, 0)|(<实际推进贡献>, <推进意愿累计>, 0)
[NGOW] H|<英雄>|(<秒数>, <单独消灭>, <瞬间消灭>)|(<消灭>, <阵亡>, <最后一击>)
[NGOW] S|(<对英雄伤害>, <治疗量>, <承受伤害>)|(<阻挡伤害>, <受到治疗>, <对屏障伤害>)|(<协助进攻>, <协助防守>, <自我治疗量>)
[NGOW] S2|(<获得大招>, <使用大招>, 0)|<武器命中率>|<暴击命中率>
```

- `B` 在「开始准备！」时写入双方重生点 3D 坐标，同时作为 `t=0` 时间戳锚点与战线坐标系基准。
- `F` 每 30 秒写入一次比分与本段争夺秒数（首个 `F` 为 30 秒准备期结束、`比赛开始` 节点）。
- `T` 在正式对局中 `tug_state` 发生 `0↔1`（进入/离开争夺态）跳变时即时写入，附带跳变瞬间的双方战线推进池 `tug_pool1` / `tug_pool2`，用于还原秒级争夺区间与零阵亡拉扯/突破方向。
- `C`（大招充能满，`终极技能充能百分比 >= 100`）、`U`（释放大招）、`K`（击杀，击杀方在前、被击杀方在后；无攻击方记为 `-|0`；事件技能为空记为 `0`；暴击伤害末尾带 `*`，地形消灭末尾带 `#`（两者互斥））覆盖准备期与正式对局，写入玩家缓存槽 `rec_tug[2..4]`，由 1 秒玩家中断（`系统-战线拉锯-计分`）按 `C → U → K` 顺序异步冲刷。
- 终局时先触发全员按队伍 1 → 队伍 2 错峰输出 `P`/`H`/`S`/`S2`（约 0.55 秒完成），主循环等待 `1.0` 秒后在最末写入 `M` 作为收尾完结标记，随后立即正常结算胜利。
- `contrib` 为本队得分按战线份额归属的实际贡献，`push` 为全对局每拍推进度累计（含争夺与劣势拍），两者比值 `contrib / push` 可反映推进转化率。
- 手动解析脚本：`python projects/NGOW/tools/parse_match_log.py projects/NGOW/match_logs/raw/<文件>.txt`
