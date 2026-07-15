---
name: ask-when-hero-info-missing
description: 当 reference/heroes/<英雄> 下找不到官方 info.md 时，必须停下来用选项向用户确认，而不是仅凭代码推断。
metadata:
  type: feedback
---

当在 `reference/heroes/<英雄英文或中文名>` 下找不到 `info.md` 等官方资料时，不要仅凭 `app.ow` 代码或变量名推断英雄机制、血量构成、技能按键与英文原名，必须停下来向用户提问确认。

**Why:** 用户反馈在整理 斩仇（Vendetta）时，我仅因 `reference/heroes/斩仇/` 不存在就根据代码变量名推断英文名与机制，结果遗漏了 `reference/heroes/Vendetta/info.md`，并错误地把 Ruthless Armor 写成“等额债务”而非“50% 立即结算 + 50% 延迟债务”的核心设计。

**How to apply:**
- 搜索英雄资料时，同时尝试中文文件夹、英文原名文件夹、旧英文名文件夹（如 Cassidy/McCree）。
- 若仍找不到，立即用 `AskUserQuestion` 给出选项：a) 用户提供官方资料路径；b) 用户提供基础血量与技能信息；c) 仅基于代码分析但用户知晓可能不准确。
- 在得到用户确认前，不要写入 `heroes_overview.md` 等设计文档。
