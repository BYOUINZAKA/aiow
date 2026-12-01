---
name: web-access
description: Use when searching or reading web pages, navigating interactive sites, or performing browser-based web tasks; covers official sources, wikis, dynamic pages, and authenticated browsing.
---

# Web Access

## 默认原则

- 先明确要回答的问题和完成标准，选择最直接的一手来源，不为“资料完整”过度浏览。
- 需要自由导航、页面内搜索、点击目录或查看动态页面时，**优先 Agent Browser、Kimi Code 侧边浏览器等真实浏览器**。
- 不默认采用“抓取网页 → 解析全文 → 保存本地”的流程，也不例行产生临时文件。
- 只有用户明确要求，或交付物本身需要本地快照时才保存网页内容。
- Overwatch 官方资料、Wiki 入口和搜索方式直接遵循 `reference/wiki_guide.md`。

## 工具选择

| 场景 | 选择 |
|---|---|
| 官方页面、Wiki、动态内容、站内导航 | Agent Browser / 侧边浏览器 |
| 只需发现来源或关键词结果 | WebSearch 等搜索工具 |
| 已知静态 URL，只需定向读取少量正文 | FetchURL 等静态读取工具，作为浏览器之外的轻量备用 |
| 用户明确要求自己的 Chrome/Edge 或其中登录态 | 用户浏览器 CDP / WebBridge |
| 登录墙、静态层失效且任务确实需要继续 | 经用户许可的浏览器登录态 |

搜索摘要只用于发现来源，不能替代目标页面原文。浏览器中先看页面结构和目录，再点击、搜索或读取目标区块；优先使用站内自然导航得到的完整链接。

## 浏览器操作

- 后台研究不必展示标签页；用户要求“打开、访问、查看”时才显示对应页面。
- 不接管用户已有标签页，不修改登录状态，不执行与任务无关的账号操作。
- 使用文本、元素或视觉快照中足够定位目标的部分；长页面按章节继续，不重复读取整页。
- 输入或点击前重新取得有效元素引用；页面变化后不要继续使用旧引用。
- 遇到登录墙、验证码、弹窗或访问限制时，先判断是否真阻挡目标，不反复尝试同一路径。
- 只关闭自己创建的标签页。

## 核实与输出

- 优先官方原文；社区 Wiki、镜像和搜索摘要必须正确标注来源性质。
- 关键数值检查页面版本、补丁日期、游戏模式和上下文；冲突时列出差异，不静默取舍。
- 引用实际访问的 URL。找不到目标或访问失败时，明确区分“页面不存在”“网络不可达”“权限受阻”和“尚未核实”。
- 发现稳定、可复用的站点经验时，更新相应的站点说明；不要记录一次性正文。

## 旧 CDP 备用流程

仅在任务确实需要用户自己的 Chrome/Edge 时使用本 Skill 的 CDP 脚本。先运行：

```bash
node "D:/code/aiow/.agents/skills/web-access/scripts/check-deps.mjs"
```

如使用 CDP，必须提示：

> 温馨提示：部分站点对浏览器自动化操作检测严格，存在账号封禁风险。已内置防护措施但无法完全避免，Agent 继续操作即视为接受。

详细代理 API 和 JS 模式按需阅读 `references/cdp-api.md`；特定域名经验按需阅读 `references/site-patterns/<domain>.md`。不要把 CDP 细节复制到普通浏览任务中。
