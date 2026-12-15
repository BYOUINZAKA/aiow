# NGOW 对局记录归档

本目录用于归档 NGOW 对局日志，供后续分析玩家实力、人机水平、英雄特性、版本风向与平衡性。

## 目录结构

```text
match_logs/
├── README.md        ← 采集流程与日志格式说明
├── raw/             ← 查看器原始日志（.txt，首行附带 # META 代码版本记录）
├── parsed/          ← 按需解析输出（仅在显式跑 parse_match_log.py 时生成）
├── snapshots/       ← 未提交代码测试时自动留存的 app.ow diff（.patch）
└── reports/         ← 分析报告（.md）
```

建议命名：`YYYY-MM-DD_HHMM_<地图名>.txt`（如 `raw/2026-12-15_2130_埃斯佩兰萨.txt`）。

---

## 全自动采集（推荐，零切屏 / 零轮询 / 零 token）

开玩前双击 [`tools/start_log_watcher.bat`](../tools/start_log_watcher.bat)（或运行 [`tools/watch_match_logs.py`](../tools/watch_match_logs.py)）：

```bash
python projects/NGOW/tools/watch_match_logs.py
```

1. 双击直接进入后台监听（**零交互**，通过 Windows 内核 `AddClipboardFormatListener` 事件驱动唤醒，平时 `0%` CPU、无轮询；仅归档原始 `.txt` 到 `raw/`，首行写入 `# META | time=... | commit=...`；若 `app.ow` 有未提交修改，自动在 `snapshots/` 保存 `.patch` 快照）。
2. 只有当 **`Overwatch.exe` 处于前台**、剪贴板发生变化、且内容符合 `[NGOW]` 日志格式时才会触发采集（挂游戏在后台干别的不会误触发）。
3. 全屏打完后在查看器**点一次「复制」**：自动去重保存进 `raw/`，**听到两声提示音（哔-哔）**即表示完成，直接长按 `F` 1.5 秒结算即可。
4. 忘记开后台监听时可用一次性补录：
   ```bash
   python projects/NGOW/tools/watch_match_logs.py --once clip
   ```

---

## 游戏内采集流程

1. 房间 `地图工坊设置` → `对局记录` → 开启 `开启对局记录`（默认关）。
2. 正常对局：仅记录开局后使用过的英雄与秒数（过滤 `< 20s`，仅用过 1 位英雄不受限）。
3. 达到 1000 分或时间到后进入收尾模式（`sys_tug[14] = 4`）：比分锁死、慢动作 `0.2x`，日志分多条写入查看器（约 2.4 秒完成）。
4. 主机打开查看器点击复制（后台监听会自动响铃归档），**长按互动键 1.5 秒**结算比赛。

## 日志格式

查看器每条短行格式如下（复制时行首带时间戳，解析器自动匹配 `[NGOW]` 前缀）：

```text
[NGOW] MATCH | map=<地图> | obj=<目标点索引> | dur=<对局秒数> | score=<队1分>:<队2分>
[NGOW] FLOW | (<队1分>, <队2分>, <争夺秒>) | ...（每行最多3个30s采样点，末尾不足补0）
[NGOW] PLAYER | team=<队伍> | name=<玩家名> | ai=<是否AI> | contrib=<实际推进贡献> | push=<推进意愿累计>
[NGOW]   HERO | hero=<英雄> | sec=<秒数> | K/D/FB=<消灭>/<阵亡>/<最后一击> | solo=<单独消灭> | mk=<瞬间消灭>
[NGOW]   STAT | dmg=<对英雄伤害> | heal=<治疗量> | taken=<承受伤害>
[NGOW]   STAT2 | blk=<阻挡伤害> | recv=<受到治疗> | ast=<助攻(攻+防)> | ult=<获得/使用大招> | acc=<武器命中率> | crit=<暴击命中率>
```

- `FLOW` 紧跟在 `MATCH` 之后，按每 30 秒采集 1 个 `矢量(队1分, 队2分, 本段争夺秒数)`，每行输出 3 个点（覆盖 90s），供解析脚本还原比分曲线、最大落后/领先极值与领跑节点分布。
- `HERO`/`STAT`/`STAT2` 紧跟在对应玩家的 `PLAYER` 行之后，按队伍 1 → 队伍 2 顺序输出。
- `contrib` 为本队得分按战线份额归属的实际贡献，`push` 为全对局每拍推进度累计（含争夺与劣势拍），两者比值 `contrib / push` 可反映推进转化率。
- 解析脚本：`python projects/NGOW/tools/parse_match_log.py projects/NGOW/match_logs/raw/<文件>.txt`
