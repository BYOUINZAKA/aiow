# NGOW 数学建模与数据分析套件（`tools/modeling/`）

纯 Python 标准库实现的 NGOW 战报建模工具集（零第三方依赖），覆盖 **团战（宏观/微观）、英雄、玩家、胜率曲面、终极 AI 诊断、版本漂移与地图动力学**。

所有英雄职责分组（重装 / 长枪 / 自由人 / 增伤辅 / 保护辅）与基础血量均直接从 [`app.ow`](../../app.ow) 实时解析（SSOT），无硬编码漂移。

---

## 目录结构

| 文件 | 职责与核心数学方法 |
|---|---|
| `common.py` | 数据加载、`app.ow` 英雄注册表解析、纯标准库数值求解器（高斯消元、带 SE 的分列 L2 岭回归、Newton-Raphson 逻辑回归、经验贝叶斯平滑、Markdown 表格） |
| `fight_model.py` | **团战划分与连续等价模型**：秒级有效人数/大招库存/战线/得分重建、状态机融合切团（静默 + 波次重置 + 零阵亡争夺团）、边际杠杆 $\Delta V$、马尔可夫首达吸收概率、反事实大招赢团贡献 UWC、超额人·秒 UEV、单团 FIS |
| `fight_report.py` | 团战宏观全景与微观单局/单团复盘渲染器 |
| `hero_model.py` | **英雄模型**：Hero+Player 联合去混淆岭回归（Joint RAPM）、绝对强度/同职责相对强度（VORP & Z-Score）、非镜像胜率、宏观克制增益（Counter Delta）、微观 1v1 击杀对位矩阵、双核协同增益（Synergy Lift）、5 人子职责阵容结构 |
| `player_model.py` | **玩家模型**：去混淆玩家实力（Joint RAPM）、分差加权 5v5 动态团队 Elo（当前/峰值/近15场趋势）、六维标准化风格雷达（侵略破局/前压推进/大招节奏/抗压生存/团队赋能/操作精准）、自动风格原型与本命英雄适配 |
| `extra_models.py` | **拓展数学模型**：① 实时胜率曲面与历史十大翻盘局（Logistic WPA）；② 终极 AI 大招行为诊断雷达；③ 版本/时段演进准因果漂移；④ 战线推进经济学（`contrib/push`）与地图动力学 |
| `spatial_lethality_model.py` | **3D 空间与致死技能模型**：有效交战射程（P10/P50/P90）、高台红利（Δy）、地图绞肉机热点聚类、英雄致死技能指纹与高爆发斩杀线预警 |
| `niche_pca_model.py` | **生态位 PCA 与差异化体检**：纯标准库 Jacobi 特征分解、13 维行为特征降维、余弦同质化英雄对预警、独特性排行与 `app.ow` 子职责串味自检 |
| `dynamics_mdp_model.py` | **滚雪球动力学与大招 MDP**：双向自激霍克斯过程 EM/MLE（雪球分支比/反打激发比/半衰期）、英雄大招逐段脉冲响应曲线、9 状态 × 3 动作贝尔曼值迭代最优交大策略 |
| `run_analytics.py` | 统一 CLI 入口，支持 `fight` / `hero` / `player` / `extra` / `spatial` / `niche` / `dynamics` / `all` 子命令 |

---

## 快速上手

```bash
# 1. 一键生成全套 7 份建模报告（团战 + 英雄 + 玩家 + 拓展 + 空间致死 + 生态位PCA + 动力学MDP）
python projects/NGOW/tools/modeling/run_analytics.py all --out-dir projects/NGOW/match_logs/reports/modeling --with-json

# 2. 团战宏观分析（附划分方法定量对比）
python projects/NGOW/tools/modeling/run_analytics.py fight --compare

# 3. 团战微观单局/单波复盘（支持文件名关键字模糊匹配）
python projects/NGOW/tools/modeling/run_analytics.py fight --micro 2026-12-24_0124_伊利奥斯 --fight 8
python projects/NGOW/tools/modeling/run_analytics.py fight --micro 2026-12-19_2258_斗兽场 --md temp/colosseo.md

# 4. 英雄绝对/相对强度、对位与协同（可聚焦单英雄输出深度适配卡片）
python projects/NGOW/tools/modeling/run_analytics.py hero --min-games 5
python projects/NGOW/tools/modeling/run_analytics.py hero --hero 索杰恩

# 5. 玩家水平与六维风格画像
python projects/NGOW/tools/modeling/run_analytics.py player --min-games 5
python projects/NGOW/tools/modeling/run_analytics.py player --human-only

# 6. 胜率曲面、翻盘榜、终极 AI 诊断、版本漂移与地图动力学
python projects/NGOW/tools/modeling/run_analytics.py extra
python projects/NGOW/tools/modeling/run_analytics.py extra --split-date 2026-12-22

# 7. 3D 空间射程、高台红利、地图绞肉机与致死技能/斩杀线预警
python projects/NGOW/tools/modeling/run_analytics.py spatial

# 8. 英雄生态位 PCA 降维、同质化体检与职责自检
python projects/NGOW/tools/modeling/run_analytics.py niche

# 9. 霍克斯滚雪球动力学、大招脉冲曲线与大招经济学 MDP
python projects/NGOW/tools/modeling/run_analytics.py dynamics
```

所有子命令均支持通用筛选参数：`--map <地图>`、`--since YYYY-MM-DD`、`--until YYYY-MM-DD`、`--md <输出.md>`、`--json <输出.json>`。
