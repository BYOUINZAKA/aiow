# Overwatch 在线资料访问指南

> 维护日期：2026-12-09。页面结构和维护状态会变化，使用时以实际查询结果为准。

## 默认访问方式

1. **查暴雪官方补丁列表与补丁原文（默认首选）**：直接运行零依赖脚本 `scripts/ow_patch.py`，直连 `overwatch.blizzard.com` 拉取官方 SSR 补丁页并按月缓存在 `.cache/ow_patch/`（当月默认 1 小时、历史月份 30 天，已 `.gitignore`），无需启动浏览器：

   ```bash
   python scripts/ow_patch.py --list                          # 最新补丁列表（默认最近 15 条）
   python scripts/ow_patch.py --list --month 2026-10          # 指定月份补丁列表
   python scripts/ow_patch.py --months                        # 全部可归档月份（2016-05 至今）
   python scripts/ow_patch.py latest                          # 最新一条官方补丁全文
   python scripts/ow_patch.py latest --toc                    # 仅看章节与改动英雄目录
   python scripts/ow_patch.py 2026-12-08                      # 指定日期补丁全文
   python scripts/ow_patch.py 2026-12-08 --section 5v5        # 仅看指定板块（如 5v5 / 6v6 / map / stadium）
   python scripts/ow_patch.py 2026-12-08 --hero 末日铁拳       # 仅看指定英雄改动与相关 Bug 修复（支持中英文）
   python scripts/ow_patch.py 2026-12-08 --locale zh-tw --fresh
   ```

2. **查英雄基础数值、技能、威能、改动日志与机制（默认首选）**：直接运行零依赖脚本 `scripts/ow_wiki.py`，直连 `overwatch.wiki` MediaWiki API，默认 7 天懒缓存到 `.cache/ow_wiki/`（已 `.gitignore`，不污染仓库），无需启动浏览器：

   ```bash
   python scripts/ow_wiki.py 死神                         # 基础血量 + 技能 + 威能（支持中英文/别名）
   python scripts/ow_wiki.py D.Va --fresh                # 强制绕过缓存刷新
   python scripts/ow_wiki.py 秩序之光 --section changelog --limit 8
   python scripts/ow_wiki.py Movement_speed --section all
   python scripts/ow_wiki.py --search "armor damage reduction"
   python scripts/ow_wiki.py --sync-index                # 核对最新英雄名单与 index.txt 差异
   ```

3. **需要页面交互浏览、查看地图对比图或脚本无法覆盖的官网动态页时**：再用 Agent Browser / 侧边浏览器打开对应页面，只读当前任务需要的章节，不例行保存整页到本地。
4. **区分来源**：Blizzard 页面（含 `ow_patch.py` 输出）是官方公告；Overwatch Wiki 和灰机 Wiki 是社区维护资料。
5. **本地索引**：[`reference/heroes/index.txt`](heroes/index.txt) 维护中英文英雄名与 `overwatch.wiki` 页面映射，供 `ow_wiki.py`、`ow_patch.py` 和人工速查使用；不再在仓库内保留逐英雄静态快照目录。

## 来源选择

| 优先级 | 来源 | 适用场景 | 说明 |
|---|---|---|---|
| 1 | [Blizzard Patch Notes](https://overwatch.blizzard.com/en-us/news/patch-notes/) | 最新补丁、开发者说明、改动原文 | 官方公告，按月归档，支持 `scripts/ow_patch.py` 直接查询 |
| 1 | [Blizzard Heroes](https://overwatch.blizzard.com/en-us/heroes/) | 官方英雄名单与官方展示信息 | 详细数值与机制仍需 Wiki |
| 2 | [Overwatch Wiki](https://overwatch.wiki/) | 英雄数值、技能机制、威能、历史改动、地图与通用机制 | 社区主站（`overwatch.weirdgloop.org`），支持 `scripts/ow_wiki.py` 直接查询 |
| 3 | [守望先锋灰机 Wiki](https://overwatch.huijiwiki.com/wiki/首页) | 中文术语、中文机制解释、交叉核对 | 须核对页面标注的数据版本 |
| 备用 | `overwatch.fandom.com` | 仅核对旧链接历史资料 | 已停止更新，不作为最新数据依据；搜索命中时改查 `https://overwatch.wiki/<页面名>` |

## 常用 Wiki 页面

短链接可直接使用，也可直接传给 `scripts/ow_wiki.py <页面名> --section all`：

| 内容 | 页面名 / 入口 |
|---|---|
| 英雄总表 | `Heroes` — https://overwatch.wiki/Heroes |
| 补丁索引 | `Patch_Notes` — https://overwatch.wiki/Patch_Notes |
| 地图 | `Maps` — https://overwatch.wiki/Maps |
| 游戏模式 | `Game_modes` — https://overwatch.wiki/Game_modes |
| 角斗领域 | `Stadium` — https://overwatch.wiki/Stadium |
| 移动速度 | `Movement_speed` — https://overwatch.wiki/Movement_speed |
| 威能 | `Perks` — https://overwatch.wiki/Perks |

注意：英雄血量与改动日志区分 **Open Queue / 5v5 Role Queue / 6v6 / Stadium**，核对数值时切勿混用模式（NGOW 基于 5v5 开放职责）。

## 中文灰机 Wiki 与代理备用

- 中文英雄页可直接访问（如 `https://overwatch.huijiwiki.com/wiki/秩序之光`），适合确认中文译名；与英文 Wiki 或 Blizzard 补丁冲突时，以官方补丁原文和英文 Wiki 为准并明确说明差异。
- 如网络环境需要代理，`ow_wiki.py` 和 `ow_patch.py` 均支持 `--proxy http://127.0.0.1:1080`（`ow_patch.py` 另支持 `--no-proxy` 跳过系统代理直连）；浏览器访问旧 Fandom 时同样只对当前工具配置代理，不改系统全局代理。

## 引用规范

- 给出数值结论时附带来源 URL 与 `revid` / 补丁日期（`ow_wiki.py` 输出头部已自动带出）。
- 多来源冲突时列出各来源数值与日期，不静默取舍。
