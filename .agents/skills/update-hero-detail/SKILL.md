---
name: update-hero-detail
description: Use when the user explicitly asks to sync, refresh, or fill local hero files under reference/heroes/<Hero>/; not for routine online lookups that leave local snapshots unchanged.
---

# 同步英雄详情到本地

只有用户要求更新本地资料，或当前交付物明确包含这些文件时才执行。普通分析直接按 `reference/wiki_guide.md` 在线阅读，不自动落盘。

## 1. 定位来源

- 从 `reference/heroes/index.txt` 确认英雄英文名和页面名。
- 默认打开 `https://overwatch.wiki/<页面名>`，例如 `https://overwatch.wiki/D.Va`。
- 索引中的 Fandom 地址仅用于取得旧页面名，不作为最新数据来源。
- 优先使用 Agent Browser 或侧边浏览器。用户明确要求使用其 Chrome/Edge 登录态时才走对应浏览器。
- `Soldier: 76` 的本地目录为 `Soldier 76`；其他目录通常与英文名一致。

## 2. 分区读取并写入

一次处理一个章节，确认内容后立即写目标文件，再进入下一章节。不要把整页或多个大章节一次性提取到内存，也不要默认创建抓取脚本或临时正文。

| 页面章节 | 目标文件 | 内容 |
|---|---|---|
| `Game info`、`Abilities`、`Perks` | `info.md` | 基础数值、武器、技能、被动、终极技能、次级/主要威能 |
| `Strategy` | `strategy.md` | 武器与技能策略、通用策略 |
| `Match-Ups and Team Synergy` | `synergy.md` | 按 Tank、Damage、Support 分组的对抗与配合 |
| `Balance Change Logs` | `changelog.md` | 默认保留 Overwatch PvP 和 Overwatch Stadium；其他模式仅在用户要求时加入 |

阅读时注意：

- 右侧信息栏与正文是不同区域；基础生命值等来自 `Game info`，技能细节来自正文。
- 技能和威能通常包含摘要、数值、机制关键词和折叠说明；展开或读取必要的说明，避免只抄表面数值。
- 改动日志要区分模式和日期，保留开发者评论及项目符号。
- 清理引用编号、折叠按钮、示例视频等界面文字；不写图片 URL 或 base64 内容。
- 页面缺少章节时保留原文件并在结果中说明，不用猜测内容补齐。

## 3. 格式

- 保留目标文件既有标题和与本任务无关的内容。
- `info.md` 的 H1 下写 `> 资料更新时间：YYYY-MM-DD`，每次同步都更新。
- `info.md` 使用 `## Base Stats`、`## Abilities`、`## Perks`，技能按 Passive、Weapons、Special、Ultimate 分组，威能按 Minor、Major 分组。
- `strategy.md` 保留原页面的三级结构。
- `synergy.md` 按职责分节，每个英雄分别写 `Match-Up` 与 `Team Synergy`。
- `changelog.md` 按模式分节、按补丁日期排列，保留具体旧值、新值和说明。
- 在 `reference.md` 已存在且包含来源链接时，将失效的 Fandom 英雄链接迁移为对应 `overwatch.wiki` 链接。

## 4. 完成

- 检查是否误混入其他英雄、旧模式或重复章节。
- 只关闭自己创建的浏览器标签页。
- 报告更新的英雄和文件，以及技能、威能、补丁、对抗条目的大致数量。
- 浏览器无法访问或内容疑似截断时，明确报告未完成部分，不把旧快照描述成已同步。
