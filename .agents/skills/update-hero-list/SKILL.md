---
name: update-hero-list
description: Use when the user explicitly asks to sync reference/heroes/index.txt and hero directories with Overwatch Wiki, such as after a hero release or during local list initialization.
---

# 同步英雄列表

此 Skill 是本地快照同步流程；日常查询英雄名单直接在线访问，不自动修改仓库。

## 工作流程

1. 用 Agent Browser 或侧边浏览器打开 https://overwatch.wiki/Heroes。
2. 在 `Hero roster` 中按 `Tank`、`Damage`、`Support` 收集可玩英雄，保留准确显示名和文章链接；子职责只用于核对分组，不写入索引。
3. 按英雄名去重，排除非英雄、纯分类和编辑链接。顺序为重装、输出、支援，各组保持页面顺序。
4. 将 `reference/heroes/index.txt` 写为：

   ```text
   Index: https://overwatch.wiki/Heroes
   <HeroName>: https://overwatch.wiki/<HeroPage>
   ...
   ```

   新条目使用 `overwatch.wiki`；同步时把旧 Fandom 英雄链接迁移到同一页面名的新站地址。
5. 为缺失英雄创建 `reference/heroes/<Hero>/` 目录。`Soldier: 76` 的目录名为 `Soldier 76`，其他通常保留英文名。
6. 新空目录仅添加 `.gitkeep`。除非用户同时要求同步详情，不创建或修改六个标准资料文件。
7. 只关闭自己创建的浏览器标签页，报告英雄总数、各职责数量、新增目录和过滤掉的非可玩条目。

若 roster 结构变化导致无法可靠分组，停止写入并说明实际页面结构，不用搜索摘要拼凑名单。
