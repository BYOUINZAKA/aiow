# Overwatch 在线资料访问指南

> 探索日期：2026-12-01。页面结构和维护状态会变化，使用时以实际页面为准。

## 默认访问方式

- 优先用 Agent Browser、Kimi Code 侧边浏览器直接访问、点击和搜索；只在当前任务需要答案的范围内阅读，不例行抓取整页或保存到本地。
- `reference/` 下的 Markdown 是历史快照，不代表实时版本。用户明确要求同步本地资料时才更新。
- 先区分来源：Blizzard 页面是官方公告；Overwatch Wiki 和灰机 Wiki 是社区维护资料。

## 来源选择

| 优先级 | 来源 | 适用场景 | 说明 |
|---|---|---|---|
| 1 | [Blizzard Patch Notes](https://overwatch.blizzard.com/en-us/news/patch-notes/) | 最新补丁、开发者说明、改动原文 | 已验证可直接访问，按日期组织并连续列出补丁 |
| 1 | [Blizzard Heroes](https://overwatch.blizzard.com/en-us/heroes/) | 官方英雄名单和英雄入口 | 适合确认英雄存在与官方展示信息，详细机制仍需 Wiki |
| 2 | [Overwatch Wiki](https://overwatch.wiki/) | 英雄数值、技能机制、威能、历史改动、地图与通用机制 | 当前迁移后的社区主站；`overwatch.wiki` 会转到 `overwatch.weirdgloop.org` |
| 3 | [守望先锋灰机 Wiki](https://overwatch.huijiwiki.com/wiki/首页) | 中文术语、中文机制解释、交叉核对 | 内容较新，但仍须检查英雄页的数据版本提示 |
| 备用 | `overwatch.fandom.com` | 打开旧链接、核对历史资料 | 已停止承接社区后续更新，不作为最新数据依据 |

Overwatch Wiki 的[迁移说明](https://overwatch.wiki/Overwatch_Wiki:Moving_from_Fandom)明确写明：后续信息只在新站更新，Fandom 页面仍会保留并出现在搜索结果中。因此搜索命中 Fandom 时，应把相同页面名转到 `https://overwatch.wiki/<页面名>`。

## 英文 Wiki 常用页面

短链接可直接使用，例如 `https://overwatch.wiki/Symmetra` 会进入实际文章页。

| 内容 | 入口 |
|---|---|
| 英雄总表 | https://overwatch.wiki/Heroes |
| 补丁索引 | https://overwatch.wiki/Patch_Notes |
| 地图 | https://overwatch.wiki/Maps |
| 游戏模式 | https://overwatch.wiki/Game_modes |
| 角斗领域 | https://overwatch.wiki/Stadium |
| 移动速度 | https://overwatch.wiki/Movement_speed |
| 威能 | https://overwatch.wiki/Perks |
| 迁移说明 | https://overwatch.wiki/Overwatch_Wiki:Moving_from_Fandom |

英雄页通常包含：`Overview`、`Abilities`、`Perks`、`Hero-specific options`、`Strategy`、`Match-Ups and Team Synergy`、`Map Strategies`、`Balance Change Logs`。查当前数值时先看 `Abilities` 和 `Perks`；查某次改动时再用页内目录跳到 `Balance Change Logs`，或直接打开对应补丁。

补丁索引按年份排列，条目链接到独立补丁页。英雄改动日志可能区分 PvP、6v6、Stadium 等模式，不要混用不同模式的数值。

## 搜索方法

1. **已知英雄或页面名**：在右上角 `Search Overwatch Wiki` 输入准确英文名，选择同名建议，通常直接进文章页。
2. **只知道技能名或机制词**：先查看建议是否为重定向，再选择 `Search for pages containing ...` 进入全文结果。比如 `Teleporter` 会建议重定向到 `Symmetra`，全文搜索则能找到相关台词、旧技能和其他页面。
3. **页面很长**：用文章目录定位章节，再用浏览器页内查找搜索英雄名、技能名或数值；不要一次读取整页后凭印象总结。
4. **判断时效**：查看页面顶部的数据版本说明、补丁日期和页底最近编辑时间。最近编辑时间只表示页面被编辑过，不保证所有数值都已更新。
5. **跟踪维护情况**：侧栏的 `Recent changes` 可看全站近期编辑；它不能替代具体数值核对。

全文搜索的实际 URL 形式为：

```text
https://overwatch.weirdgloop.org/?title=Special:Search&fulltext=1&search=<关键词>
```

优先通过搜索框和站内链接导航；需要复用搜索地址时再保留完整参数。

## 中文灰机 Wiki

- 首页按职责列出英雄，并提供机制、地图等入口；页面搜索框支持 `Ctrl+K`。
- 中文英雄页可直接访问，例如 `https://overwatch.huijiwiki.com/wiki/秩序之光`。
- 2026-12-01 实测：秩序之光页面标注“英雄数据已更新至 2026 年第 5 赛季季中（2026-11-04 / 2.25.1）”，生命值、技能和传送面板 25 米等数值与英文 Wiki 一致。这说明该页较新，不代表全站所有页面都处于同一版本。
- 中文站适合确定译名和理解机制；遇到版本冲突时，以 Blizzard 补丁原文和英文 Wiki 当前页面继续核对，并明确说明差异。

## Fandom 与代理备用

当前网络直连 Fandom 曾出现超时；用户提供的本地代理为 `127.0.0.1:1080`。确需打开旧 Fandom 页面时，可为所用浏览器工具配置该代理，但不要为此修改系统全局代理，也不要把代理可用误认为资料仍在更新。默认任务无需经过 Fandom。

## 引用与记录

- 结论附带实际页面 URL、补丁日期或页面标注的数据版本；不要只写“Wiki 显示”。
- 多来源冲突时列出各来源数值与日期，不静默选择符合预期的一项。
- 只有发现稳定且可复用的站点操作经验时才更新本指南；不要记录一次性页面正文。
