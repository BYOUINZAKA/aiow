#!/usr/bin/env python3
"""NGOW 3D 空间几何与致死技能/斩杀线数学模型。

核心分析：
1. 3D 有效交战射程画像：按 killer_pos <-> victim_pos 欧氏距离统计各英雄击杀/被杀射程分位数（P10/P50/P90）与射程压制差。
2. 高台红利量化（High-Ground Advantage）：按垂直高低差 Δy = y_killer - y_victim 分层统计高打低/平地/低打高的击杀占比、暴击率与平均杠杆 ΔV。
3. 地图绞肉机热点检测（Chokepoint Detection）：按地图×目标点索引对 3D 死亡坐标做网格密度聚类，定位核心交火区与地形杀死角。
4. 致死技能归因指纹与爆发斩杀线预警：分解各英雄的击杀技能来源（主/副武器/技能1/技能2/大招/近战/工坊附伤/地形），监控高伤害秒杀尖峰。
"""

from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from typing import Any

from common import load_hero_registry, md_table, mean_safe, pct
from fight_model import MatchAnalysis

ABILITY_GROUPS = {
    "主要攻击模式": "主武器",
    "辅助攻击模式": "副武器",
    "技能 1": "技能1",
    "技能1": "技能1",
    "技能 2": "技能2",
    "技能2": "技能2",
    "终极技能": "大招",
    "近身攻击": "近战",
}


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * q
    lo = int(math.floor(pos))
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _norm_ability(ab: str | None, is_env: bool) -> str:
    if is_env:
        return "地形"
    if not ab:
        return "工坊/附伤"
    return ABILITY_GROUPS.get(ab.strip(), ab.strip())


def analyze_spatial_and_lethality(
    fight_analyses: list[MatchAnalysis],
    raw_matches: list[tuple[str, dict[str, Any]]] | None = None,
    min_kills: int = 25,
    high_ground_thresh: float = 2.0,
) -> dict[str, Any]:
    """基于事件流 3D 坐标与伤害字段，构建空间几何 + 致死技能分析。"""
    registry = load_hero_registry()
    obj_by_match: dict[str, int] = {}
    if raw_matches:
        for name, d in raw_matches:
            obj_by_match[name] = int(d.get("obj", 0))

    # 全局高台统计
    hg_global = {
        "high": {"n": 0, "crit": 0, "dvs": [], "dists": []},
        "level": {"n": 0, "crit": 0, "dvs": [], "dists": []},
        "low": {"n": 0, "crit": 0, "dvs": [], "dists": []},
    }

    # 英雄空间与致死归因
    h_sp: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "k_dists": [], "d_dists": [], "k_dy": [],
        "hg_high": 0, "hg_low": 0, "hg_tot": 0,
        "kills": 0, "crit_k": 0, "env_k": 0,
        "ab_counts": Counter(),
        "dmgs": [], "burst_150": 0,
    })

    # 技能斩杀线（(hero, ab_group) -> [damages, crits]）
    ab_dmg: dict[tuple[str, str], list[float]] = defaultdict(list)
    ab_crit: Counter[tuple[str, str]] = Counter()

    # 地图×目标点 3D 死亡坐标与高台统计
    map_pts: dict[tuple[str, int], list[tuple[float, float, float, bool]]] = defaultdict(list)
    map_hg: dict[str, dict[str, int]] = defaultdict(lambda: {"high": 0, "low": 0, "tot": 0, "env": 0})
    map_dists: dict[str, list[float]] = defaultdict(list)

    for ma in fight_analyses:
        obj_idx = obj_by_match.get(ma.name, 0)
        for ev in ma.events:
            if ev.etype != "kill":
                continue
            raw = ev.raw
            kpos = raw.get("killer_pos")
            vpos = raw.get("victim_pos")
            kh = ev.actor_hero
            vh = ev.victim_hero
            is_env = bool(raw.get("env"))
            is_crit = bool(raw.get("crit"))
            dmg = raw.get("damage")
            ab_name = _norm_ability(raw.get("ability"), is_env)

            if vpos:
                map_pts[(ma.map_name, obj_idx)].append((float(vpos[0]), float(vpos[1]), float(vpos[2]), is_env))

            dist = None
            dy = None
            if kpos and vpos and not is_env:
                dx = float(kpos[0]) - float(vpos[0])
                dy = float(kpos[1]) - float(vpos[1])
                dz = float(kpos[2]) - float(vpos[2])
                dist = math.sqrt(dx * dx + dy * dy + dz * dz)
                # 过滤极少数复活瞬移/延迟造成的异常超大距离 (>80m)
                if dist <= 80.0:
                    map_dists[ma.map_name].append(dist)
                    bucket = "high" if dy > high_ground_thresh else ("low" if dy < -high_ground_thresh else "level")
                    hg_global[bucket]["n"] += 1
                    hg_global[bucket]["dvs"].append(ev.dv)
                    hg_global[bucket]["dists"].append(dist)
                    if is_crit:
                        hg_global[bucket]["crit"] += 1

                    map_hg[ma.map_name]["tot"] += 1
                    if bucket == "high":
                        map_hg[ma.map_name]["high"] += 1
                    elif bucket == "low":
                        map_hg[ma.map_name]["low"] += 1
                else:
                    dist = None
                    dy = None
            if is_env:
                map_hg[ma.map_name]["env"] += 1

            if kh:
                st = h_sp[kh]
                st["kills"] += 1
                st["ab_counts"][ab_name] += 1
                if is_crit:
                    st["crit_k"] += 1
                if is_env:
                    st["env_k"] += 1
                if dist is not None and dy is not None:
                    st["k_dists"].append(dist)
                    st["k_dy"].append(dy)
                    st["hg_tot"] += 1
                    if dy > high_ground_thresh:
                        st["hg_high"] += 1
                    elif dy < -high_ground_thresh:
                        st["hg_low"] += 1
                if dmg is not None and not is_env and float(dmg) > 0:
                    df = float(dmg)
                    st["dmgs"].append(df)
                    if df >= 150.0:
                        st["burst_150"] += 1
                    ab_dmg[(kh, ab_name)].append(df)
                    if is_crit:
                        ab_crit[(kh, ab_name)] += 1

            if vh and dist is not None:
                h_sp[vh]["d_dists"].append(dist)

    # 1. 英雄空间与致死指纹表
    hero_rows: list[dict[str, Any]] = []
    for hn, st in h_sp.items():
        if st["kills"] < min_kills:
            continue
        kd_s = sorted(st["k_dists"])
        dd_s = sorted(st["d_dists"])
        dmg_s = sorted(st["dmgs"])
        k_med = round(_quantile(kd_s, 0.5), 1)
        k_p10 = round(_quantile(kd_s, 0.1), 1)
        k_p90 = round(_quantile(kd_s, 0.9), 1)
        d_med = round(_quantile(dd_s, 0.5), 1) if dd_s else 0.0
        n_k = st["kills"]
        ab = st["ab_counts"]
        primary_pct = pct(ab["主武器"], n_k)
        sec_pct = pct(ab["副武器"], n_k)
        skill_pct = pct(ab["技能1"] + ab["技能2"], n_k)
        ult_pct = pct(ab["大招"], n_k)
        ws_pct = pct(ab["工坊/附伤"], n_k)
        melee_pct = pct(ab["近战"], n_k)
        env_pct = pct(st["env_k"], n_k)

        hero_rows.append({
            "hero": hn,
            "subrole": registry.get(hn, {}).get("subrole", "其他"),
            "kills": n_k,
            # 空间射程
            "kill_dist_p10": k_p10,
            "kill_dist_med": k_med,
            "kill_dist_p90": k_p90,
            "death_dist_med": d_med,
            "range_diff": round(k_med - d_med, 1),
            "high_ground_pct": pct(st["hg_high"], st["hg_tot"]),
            "low_ground_pct": pct(st["hg_low"], st["hg_tot"]),
            "avg_dy": mean_safe(st["k_dy"], 2),
            # 致死来源指纹
            "primary_pct": primary_pct,
            "secondary_pct": sec_pct,
            "skill_pct": skill_pct,
            "ult_pct": ult_pct,
            "workshop_pct": ws_pct,
            "melee_pct": melee_pct,
            "env_pct": env_pct,
            "crit_pct": pct(st["crit_k"], n_k),
            # 斩杀线
            "dmg_p50": round(_quantile(dmg_s, 0.5), 1) if dmg_s else 0.0,
            "dmg_p90": round(_quantile(dmg_s, 0.9), 1) if dmg_s else 0.0,
            "burst_150_pct": pct(st["burst_150"], max(1, len(dmg_s))),
        })
    hero_rows.sort(key=lambda r: -r["kill_dist_med"])

    # 2. 高爆发技能斩杀榜（监控 P90 伤害与一击秒杀倾向）
    burst_skills: list[dict[str, Any]] = []
    for (hn, abn), vals in ab_dmg.items():
        if len(vals) < 12:
            continue
        vs = sorted(vals)
        p50 = round(_quantile(vs, 0.5), 1)
        p90 = round(_quantile(vs, 0.9), 1)
        mx = round(vs[-1], 1)
        b150 = pct(sum(1 for x in vs if x >= 150.0), len(vs))
        burst_skills.append({
            "hero": hn,
            "ability": abn,
            "kills": len(vs),
            "dmg_p50": p50,
            "dmg_p90": p90,
            "dmg_max": mx,
            "burst_150_pct": b150,
            "crit_pct": pct(ab_crit[(hn, abn)], len(vs)),
            "alert": "高爆发秒杀警告" if (p90 >= 180.0 and abn != "大招") else ("高斩杀" if p90 >= 140.0 else "常规"),
        })
    burst_skills.sort(key=lambda r: -r["dmg_p90"])

    # 3. 地图绞肉机热点检测（按 8m×8m 平面网格密度寻峰）
    chokepoints: list[dict[str, Any]] = []
    cell = 8.0
    for (mname, obj_idx), pts in sorted(map_pts.items(), key=lambda kv: -len(kv[1])):
        if len(pts) < 60:
            continue
        grid: dict[tuple[int, int], list[tuple[float, float, float, bool]]] = defaultdict(list)
        for x, y, z, is_e in pts:
            grid[(int(math.floor(x / cell)), int(math.floor(z / cell)))].append((x, y, z, is_e))
        # 找密度最高的 1 个核心绞肉机网格（汇总 3x3 邻域平滑密度）
        best_key = max(
            grid.keys(),
            key=lambda g: sum(len(grid.get((g[0] + dx, g[1] + dz), [])) for dx in (-1, 0, 1) for dz in (-1, 0, 1)),
        )
        cluster = [
            pt for dx in (-1, 0, 1) for dz in (-1, 0, 1)
            for pt in grid.get((best_key[0] + dx, best_key[1] + dz), [])
        ]
        cx = round(statistics.mean(p[0] for p in cluster), 1)
        cy = round(statistics.mean(p[1] for p in cluster), 1)
        cz = round(statistics.mean(p[2] for p in cluster), 1)
        env_n = sum(1 for p in pts if p[3])
        chokepoints.append({
            "map": mname,
            "obj": obj_idx,
            "total_deaths": len(pts),
            "hotspot_center": f"({cx}, {cy}, {cz})",
            "hotspot_deaths": len(cluster),
            "concentration_pct": pct(len(cluster), len(pts)),
            "env_deaths": env_n,
        })

    # 4. 全局与地图高台红利汇总
    hg_tot_all = sum(v["n"] for v in hg_global.values())
    hg_summary = []
    for k, label in [("high", f"高打低 (Δy > +{high_ground_thresh}m)"), ("level", "平地对枪"), ("low", f"低打高 (Δy < -{high_ground_thresh}m)")]:
        v = hg_global[k]
        hg_summary.append({
            "zone": label,
            "kills": v["n"],
            "share_pct": pct(v["n"], hg_tot_all),
            "crit_pct": pct(v["crit"], v["n"]),
            "avg_dv": mean_safe(v["dvs"], 2),
            "avg_dist": mean_safe(v["dists"], 1),
        })

    map_spatial = []
    for mname, st in sorted(map_hg.items(), key=lambda kv: -kv[1]["tot"]):
        ds = sorted(map_dists[mname])
        map_spatial.append({
            "map": mname,
            "kills": st["tot"],
            "dist_med": round(_quantile(ds, 0.5), 1) if ds else 0.0,
            "dist_p90": round(_quantile(ds, 0.9), 1) if ds else 0.0,
            "high_pct": pct(st["high"], st["tot"]),
            "low_pct": pct(st["low"], st["tot"]),
            "hg_ratio": round(st["high"] / max(1, st["low"]), 2),
            "env_deaths": st["env"],
        })

    return {
        "high_ground_summary": hg_summary,
        "heroes": hero_rows,
        "burst_skills": burst_skills,
        "map_spatial": map_spatial,
        "chokepoints": chokepoints[:15],
    }


def render_spatial_lethality_markdown(res: dict[str, Any], hero_filter: str | None = None) -> str:
    out: list[str] = []
    out.append("# NGOW 3D 空间几何与致死技能/斩杀线分析报告\n")

    out.append("## 1. 全局高台红利量化（High-Ground Advantage）")
    out.append(
        md_table(
            ["垂直落差区间", "击杀数", "占比", "暴击率", "均杠杆 ΔV", "均交战距离(m)"],
            [
                [r["zone"], r["kills"], f"{r['share_pct']}%", f"{r['crit_pct']}%", f"{r['avg_dv']:.2f}", f"{r['avg_dist']:.1f}"]
                for r in res["high_ground_summary"]
            ],
            right_cols={1, 2, 3, 4, 5},
        )
    )

    heroes = [h for h in res["heroes"] if not hero_filter or hero_filter in h["hero"]]
    out.append("\n## 2. 英雄有效交战射程与高台画像（按击杀中位距离排序）")
    if heroes:
        out.append(
            md_table(
                ["英雄", "子职责", "击杀数", "击杀距离 P10/P50/P90(m)", "被杀中位(m)", "射程压制差", "高打低%", "低打高%", "均落差Δy(m)"],
                [
                    [
                        h["hero"], h["subrole"], h["kills"],
                        f"{h['kill_dist_p10']:.1f} / {h['kill_dist_med']:.1f} / {h['kill_dist_p90']:.1f}",
                        f"{h['death_dist_med']:.1f}", f"{h['range_diff']:+.1f}m",
                        f"{h['high_ground_pct']}%", f"{h['low_ground_pct']}%", f"{h['avg_dy']:+.2f}",
                    ]
                    for h in heroes
                ],
                right_cols={2, 3, 4, 5, 6, 7, 8},
            )
        )

    out.append("\n## 3. 英雄致死来源指纹（主/副/技能/大招/工坊附伤/地形）")
    if heroes:
        out.append(
            md_table(
                ["英雄", "主武器%", "副武器%", "技能1+2%", "大招%", "工坊附伤%", "近战%", "地形%", "暴击%", "末伤P50/P90", ">=150斩杀%"],
                [
                    [
                        h["hero"], f"{h['primary_pct']}%", f"{h['secondary_pct']}%", f"{h['skill_pct']}%",
                        f"{h['ult_pct']}%", f"{h['workshop_pct']}%", f"{h['melee_pct']}%", f"{h['env_pct']}%",
                        f"{h['crit_pct']}%", f"{h['dmg_p50']:.0f}/{h['dmg_p90']:.0f}", f"{h['burst_150_pct']}%",
                    ]
                    for h in sorted(heroes, key=lambda x: -x["dmg_p90"])
                ],
                right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9, 10},
            )
        )

    bs = [b for b in res["burst_skills"] if not hero_filter or hero_filter in b["hero"]]
    out.append("\n## 4. 技能高爆发斩杀线监测榜（按 P90 末段伤害排序）")
    if bs:
        out.append(
            md_table(
                ["英雄", "致死技能", "击杀数", "末伤P50", "末伤P90", "最高末伤", ">=150占比", "暴击%", "预警等级"],
                [
                    [
                        b["hero"], b["ability"], b["kills"], f"{b['dmg_p50']:.1f}", f"{b['dmg_p90']:.1f}",
                        f"{b['dmg_max']:.1f}", f"{b['burst_150_pct']}%", f"{b['crit_pct']}%", b["alert"],
                    ]
                    for b in bs[:18]
                ],
                right_cols={2, 3, 4, 5, 6, 7},
            )
        )

    out.append("\n## 5. 地图交战尺度与核心绞肉机热区（24m×24m 密度峰值簇）")
    out.append(
        md_table(
            ["地图", "击杀样本", "中位/P90距离(m)", "高打低%", "低打高%", "高/低比", "地形阵亡"],
            [
                [
                    m["map"], m["kills"], f"{m['dist_med']:.1f} / {m['dist_p90']:.1f}",
                    f"{m['high_pct']}%", f"{m['low_pct']}%", f"{m['hg_ratio']:.2f}x", m["env_deaths"],
                ]
                for m in res["map_spatial"]
            ],
            right_cols={1, 2, 3, 4, 5, 6},
        )
    )
    if res["chokepoints"]:
        out.append("\n### 各地图子点位核心绞肉机坐标")
        out.append(
            md_table(
                ["地图", "点位obj", "总阵亡", "核心绞肉机中心 (x, y, z)", "热区阵亡数", "热区集中度", "地形阵亡"],
                [
                    [c["map"], c["obj"], c["total_deaths"], c["hotspot_center"], c["hotspot_deaths"], f"{c['concentration_pct']}%", c["env_deaths"]]
                    for c in res["chokepoints"]
                ],
                right_cols={1, 2, 4, 5, 6},
            )
        )

    return "\n".join(out) + "\n"
