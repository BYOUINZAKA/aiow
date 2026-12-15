# NGOW 对局记录归档

本目录用于归档 NGOW 对局日志，供后续分析玩家实力、人机水平、英雄特性、版本风向与平衡性。

## 目录结构

```text
match_logs/
├── README.md   ← 采集流程与日志格式说明
├── raw/        ← 查看器原始日志（.txt）
├── parsed/     ← 结构化解析结果（.json）
└── reports/    ← 分析报告（.md）
```

## 采集流程

1. 房间 `地图工坊设置` → `对局记录` → 开启 `开启对局记录`（默认关）。
2. 正常对局：仅记录开局后使用过的英雄与秒数（过滤 `< 20s`，仅用过 1 位英雄不受限）。
3. 达到 1000 分或时间到后进入收尾模式（`sys_tug[14] = 4`）：比分锁死、时间暂停，日志分多条写入查看器（约 2.2 秒完成）。
4. 主机打开查看器复制日志，**长按互动键 1.5 秒**结算比赛；将日志存进 `raw/` 或直接贴给 Agent。

## 日志格式

查看器每条短行格式如下（复制时行首带时间戳，解析器自动匹配 `[NGOW]` 前缀）：

```text
[NGOW] MATCH | map=<地图> | score=<队1分>:<队2分>
[NGOW] PLAYER | team=<队伍> | name=<玩家名> | ai=<是否AI> | contrib=<净得分贡献>
[NGOW]   HERO | hero=<英雄> | sec=<秒数> | K/D/FB=<消灭>/<阵亡>/<最后一击>
[NGOW]   STAT | dmg=<对英雄伤害> | heal=<治疗量> | taken=<承受伤害>
```

- `HERO`/`STAT` 紧跟在对应玩家的 `PLAYER` 行之后，按队伍 1 → 队伍 2 顺序输出。
- 解析脚本：`python projects/NGOW/tools/parse_match_log.py projects/NGOW/match_logs/raw/<文件>.txt`
