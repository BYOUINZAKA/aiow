#!/usr/bin/env python3
"""NGOW 英雄生态位 PCA 降维、同质化检测与职责自检模型（纯标准库 Jacobi 特征分解）。

目的：直接定量检验 NGOW「全英雄魔改差异化」核心设计支柱：
1. 为每位样本充足的英雄构建 13 维实战行为指纹（输出/治疗/阻挡/斩杀/阵亡/射程/高台/破局/收割/大招效率/推进转化/技能占比）。
2. 纯标准库 Jacobi 旋转求解相关矩阵的精确特征值与特征向量（PCA），解释前 3 主成分物理含义。
3. 计算英雄生态位余弦相似度矩阵，自动发现：
   - 高度同质化英雄对（生态位重叠预警）
   - 生态位最独特/不可替代的英雄（最近邻距离最大）
4. 计算各英雄到 app.ow 五类子职责（重装/长枪/自由人/增伤辅/保护辅）质心的欧氏距离，检测实战“串味”英雄。
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from typing import Any

from common import md_table

FEATURE_NAMES: list[tuple[str, str]] = [
    ("dmg_per_10m", "每10分伤害"),
    ("heal_per_10m", "每10分治疗"),
    ("blk_per_10m", "每10分阻挡"),
    ("fb_per_10m", "每10分最后一击"),
    ("death_per_10m", "每10分阵亡"),
    ("contrib_ratio", "推进转化率"),
    ("high_lev_k_pct", "高杠杆破局杀%"),
    ("loss_survive_rate", "败团存活率"),
    ("ult_direct_k_per_u", "大招10s直杀"),
    ("ult_excess_ms_avg", "大招超额UEV"),
    ("kill_dist_med", "中位击杀距离"),
    ("high_ground_pct", "高台击杀%"),
    ("skill_plus_ws_pct", "技能+工坊击杀%"),
]


def jacobi_eigen_symmetric(A_in: list[list[float]], max_iter: int = 300, tol: float = 1e-10) -> tuple[list[float], list[list[float]]]:
    """经典 Jacobi 旋转算法求实对称矩阵全部特征值与特征向量（列向量存储于 V）。"""
    n = len(A_in)
    A = [row[:] for row in A_in]
    V = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for _ in range(max_iter * n):
        # 找最大非对角元素
        p, q, max_val = 0, 1, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                v = abs(A[i][j])
                if v > max_val:
                    max_val = v
                    p, q = i, j
        if max_val < tol:
            break

        app, aqq, apq = A[p][p], A[q][q], A[p][q]
        tau = (aqq - app) / (2.0 * apq)
        t = (1.0 / (tau + math.sqrt(1.0 + tau * tau))) if tau >= 0 else (-1.0 / (-tau + math.sqrt(1.0 + tau * tau)))
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c

        # 更新矩阵 A
        A[p][p] = app - t * apq
        A[q][q] = aqq + t * apq
        A[p][q] = 0.0
        A[q][p] = 0.0
        for k in range(n):
            if k != p and k != q:
                akp, akq = A[k][p], A[k][q]
                A[k][p] = A[p][k] = c * akp - s * akq
                A[k][q] = A[q][k] = s * akp + c * akq
        # 更新特征向量矩阵 V
        for k in range(n):
            vkp, vkq = V[k][p], V[k][q]
            V[k][p] = c * vkp - s * vkq
            V[k][q] = s * vkp + c * vkq

    eigvals = [A[i][i] for i in range(n)]
    order = sorted(range(n), key=lambda i: -eigvals[i])
    sorted_vals = [eigvals[i] for i in order]
    # 返回列表：eigvecs[comp][dim]
    sorted_vecs = [[V[row][i] for row in range(n)] for i in order]
    return sorted_vals, sorted_vecs


def _cosine(a: list[float], b: list[float]) -> float:
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def _euclid(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def analyze_hero_niches(
    hero_res: dict[str, Any],
    fight_macro: dict[str, Any],
    spatial_res: dict[str, Any],
    min_games: int = 5,
) -> dict[str, Any]:
    """合并面板、团战与 3D 空间特征，运行 PCA、生态位相似度与职责自检。"""
    f_map = {r["name"]: r for r in (fight_macro or {}).get("heroes", [])}
    s_map = {r["hero"]: r for r in (spatial_res or {}).get("heroes", [])}

    # 仅保留同时具备较完整数据的英雄
    heroes = [h for h in hero_res.get("heroes", []) if h["games"] >= min_games and h["hero"] in f_map]
    if len(heroes) < 5:
        return {"n_heroes": len(heroes), "components": [], "hero_coords": [], "similar_pairs": [], "unique_heroes": [], "role_audit": []}

    raw_vecs: list[list[float]] = []
    meta_list: list[dict[str, Any]] = []
    for h in heroes:
        hn = h["hero"]
        fm = f_map[hn]
        sm = s_map.get(hn, {})
        vec = [
            float(h.get("dmg_per_10m", 0.0)),
            float(h.get("heal_per_10m", 0.0)),
            float(h.get("blk_per_10m", 0.0)),
            float(h.get("fb_per_10m", 0.0)),
            float(h.get("death_per_10m", 0.0)),
            float(h.get("contrib_ratio", 0.9)),
            float(fm.get("high_lev_k_pct", 30.0)),
            float(fm.get("loss_survive_rate", 20.0)),
            float(fm.get("ult_direct_k_per_u", 0.5)),
            float(fm.get("ult_excess_ms_avg", 10.0)),
            float(sm.get("kill_dist_med", 12.0)),
            float(sm.get("high_ground_pct", 10.0)),
            float(sm.get("skill_pct", 15.0)) + float(sm.get("workshop_pct", 10.0)),
        ]
        raw_vecs.append(vec)
        meta_list.append({"hero": hn, "subrole": h["subrole"], "games": h["games"]})

    n = len(raw_vecs)
    d = len(FEATURE_NAMES)

    # 标准化 Z-Score 矩阵
    Z: list[list[float]] = [[0.0] * d for _ in range(n)]
    for j in range(d):
        col = [raw_vecs[i][j] for i in range(n)]
        m = statistics.mean(col)
        sd = statistics.stdev(col) if n >= 2 else 1.0
        sd = sd if sd > 1e-6 else 1.0
        for i in range(n):
            Z[i][j] = (col[i] - m) / sd

    # 相关矩阵 C = (1 / (n - 1)) Z^T Z
    C = [[0.0] * d for _ in range(d)]
    for j in range(d):
        for k in range(j, d):
            v = sum(Z[i][j] * Z[i][k] for i in range(n)) / max(1, n - 1)
            C[j][k] = C[k][j] = v

    eigvals, eigvecs = jacobi_eigen_symmetric(C)
    tot_var = sum(max(0.0, v) for v in eigvals) or 1.0

    components = []
    for c_idx in range(min(3, d)):
        vec = eigvecs[c_idx]
        loadings = sorted(
            [(FEATURE_NAMES[j][1], round(vec[j], 3)) for j in range(d)],
            key=lambda kv: -abs(kv[1]),
        )
        pos_top = [f"{name}({val:+.2f})" for name, val in loadings if val > 0][:3]
        neg_top = [f"{name}({val:+.2f})" for name, val in loadings if val < 0][:3]
        components.append({
            "pc": f"PC{c_idx + 1}",
            "explained_pct": round(100.0 * max(0.0, eigvals[c_idx]) / tot_var, 1),
            "pos_drivers": "、".join(pos_top) or "-",
            "neg_drivers": "、".join(neg_top) or "-",
        })

    # 各英雄 PCA 坐标
    hero_coords = []
    for i in range(n):
        pc1 = round(sum(Z[i][j] * eigvecs[0][j] for j in range(d)), 2)
        pc2 = round(sum(Z[i][j] * eigvecs[1][j] for j in range(d)), 2)
        pc3 = round(sum(Z[i][j] * eigvecs[2][j] for j in range(d)), 2)
        hero_coords.append({
            "hero": meta_list[i]["hero"],
            "subrole": meta_list[i]["subrole"],
            "games": meta_list[i]["games"],
            "pc1": pc1, "pc2": pc2, "pc3": pc3,
        })

    # 生态位余弦相似度与最近邻独特性
    pairs = []
    nearest: list[dict[str, Any]] = []
    for i in range(n):
        best_sim = -2.0
        best_peer = "-"
        for k in range(n):
            if i == k:
                continue
            sim = _cosine(Z[i], Z[k])
            if sim > best_sim:
                best_sim = sim
                best_peer = meta_list[k]["hero"]
            if i < k:
                pairs.append({
                    "hero_a": meta_list[i]["hero"],
                    "sub_a": meta_list[i]["subrole"],
                    "hero_b": meta_list[k]["hero"],
                    "sub_b": meta_list[k]["subrole"],
                    "cosine_sim": round(sim, 3),
                    "same_subrole": meta_list[i]["subrole"] == meta_list[k]["subrole"],
                })
        nearest.append({
            "hero": meta_list[i]["hero"],
            "subrole": meta_list[i]["subrole"],
            "nearest_peer": best_peer,
            "max_sim": round(best_sim, 3),
            "uniqueness": round(1.0 - best_sim, 3),
        })

    pairs.sort(key=lambda r: -r["cosine_sim"])
    nearest.sort(key=lambda r: -r["uniqueness"])

    # 职责质心自检（留一法质心：避免小职责样本自己拉偏自己的质心）
    by_sub: dict[str, list[int]] = defaultdict(list)
    for i, m in enumerate(meta_list):
        by_sub[m["subrole"]].append(i)

    role_audit = []
    for i, m in enumerate(meta_list):
        sub_dists = []
        for sub, idxs in by_sub.items():
            others = [k for k in idxs if k != i] if len(idxs) >= 2 else idxs
            centroid = [statistics.mean(Z[k][j] for k in others) for j in range(d)]
            sub_dists.append((sub, _euclid(Z[i], centroid)))
        sub_dists.sort(key=lambda kv: kv[1])
        closest_sub, closest_d = sub_dists[0]
        own_d = next((dist for sub, dist in sub_dists if sub == m["subrole"]), closest_d)
        role_audit.append({
            "hero": m["hero"],
            "assigned_subrole": m["subrole"],
            "empirical_subrole": closest_sub,
            "own_dist": round(own_d, 2),
            "closest_dist": round(closest_d, 2),
            "drifted": closest_sub != m["subrole"],
        })
    role_audit.sort(key=lambda r: (not r["drifted"], -(r["own_dist"] - r["closest_dist"])))

    return {
        "n_heroes": n,
        "cum_var_3pc": round(sum(c["explained_pct"] for c in components), 1),
        "components": components,
        "hero_coords": sorted(hero_coords, key=lambda r: -r["pc1"]),
        "similar_pairs": pairs[:12],
        "unique_heroes": nearest[:10],
        "role_audit": role_audit,
    }


def render_niche_pca_markdown(res: dict[str, Any]) -> str:
    out: list[str] = []
    out.append("# NGOW 英雄生态位 PCA 降维与差异化体检报告\n")
    out.append(
        f"- **建模样本**：`{res['n_heroes']}` 位主力英雄 × `13` 维行为特征（面板 + 团战 + 3D 空间 + 技能指纹）\n"
        f"- **前三主成分累计方差解释率**：**{res.get('cum_var_3pc', 0)}%**\n"
    )

    out.append("## 1. PCA 主成分物理含义（特征载荷）")
    if res["components"]:
        out.append(
            md_table(
                ["主成分", "解释方差%", "正向驱动特征 (+)", "负向驱动特征 (-)"],
                [[c["pc"], f"{c['explained_pct']}%", c["pos_drivers"], c["neg_drivers"]] for c in res["components"]],
                right_cols={1},
            )
        )

    out.append("\n## 2. 生态位高度相似英雄对（同质化体检 Top 12）")
    if res["similar_pairs"]:
        out.append(
            md_table(
                ["英雄 A (子职责)", "英雄 B (子职责)", "余弦相似度", "是否同职责", "提示"],
                [
                    [
                        f"{p['hero_a']} ({p['sub_a']})", f"{p['hero_b']} ({p['sub_b']})",
                        f"{p['cosine_sim']:+.3f}", "是" if p["same_subrole"] else "跨职责",
                        "高度重叠" if p["cosine_sim"] >= 0.70 else ("较相似" if p["cosine_sim"] >= 0.50 else "差异良好"),
                    ]
                    for p in res["similar_pairs"]
                ],
                right_cols={2},
            )
        )

    out.append("\n## 3. 生态位最独特 / 不可替代英雄榜（最近邻距离最大）")
    if res["unique_heroes"]:
        out.append(
            md_table(
                ["英雄", "子职责", "最近似英雄", "最大相似度", "独特性 (1−sim)"],
                [
                    [u["hero"], u["subrole"], u["nearest_peer"], f"{u['max_sim']:+.3f}", f"{u['uniqueness']:.3f}"]
                    for u in res["unique_heroes"]
                ],
                right_cols={3, 4},
            )
        )

    out.append("\n## 4. 职责分类实战自检（app.ow 子职责 vs 实战最近质心）")
    drifted = [r for r in res["role_audit"] if r["drifted"]]
    if drifted:
        out.append(
            md_table(
                ["英雄", "当前配置子职责", "实战最接近子职责", "距本职责质心", "距目标质心", "解读"],
                [
                    [
                        r["hero"], r["assigned_subrole"], r["empirical_subrole"],
                        f"{r['own_dist']:.2f}", f"{r['closest_dist']:.2f}", "玩法跨界/可复核定位",
                    ]
                    for r in drifted
                ],
                right_cols={3, 4},
            )
        )
    else:
        out.append("_所有样本英雄的实战行为特征均与当前子职责标签吻合。_")

    out.append("\n## 5. 各英雄生态位坐标（PC1 / PC2 / PC3）")
    if res["hero_coords"]:
        out.append(
            md_table(
                ["英雄", "子职责", "场数", "PC1", "PC2", "PC3"],
                [[h["hero"], h["subrole"], h["games"], f"{h['pc1']:+.2f}", f"{h['pc2']:+.2f}", f"{h['pc3']:+.2f}"] for h in res["hero_coords"]],
                right_cols={2, 3, 4, 5},
            )
        )
    return "\n".join(out) + "\n"
