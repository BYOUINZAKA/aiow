#!/usr/bin/env python3
"""NGOW 拓展数学模型套件：
4A. 实时胜率曲面 & 惊天翻盘指数模型（Win Probability Model, Newton-Raphson Logistic）
4B. 终极 AI 大招行为诊断器（对比真人基准，定位过保守/爱憋死/低效空大的 AI 英雄）
4C. 版本/时间演进准因果监测（前半期 vs 近期英雄强度与登场率漂移）
4D. 战线经济学（推进转化率模型）与地图动力学画像
"""

from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from typing import Any

from common import (
    PUSH_MAPS,
    eb_rate,
    fit_logistic_newton,
    load_hero_registry,
    md_table,
    mean_safe,
    pct,
    sigmoid,
)
from fight_model import MatchAnalysis
from hero_model import fit_joint_rapm


# ==============================================================================
# 4A. 实时胜率曲面与翻盘指数（Win Probability Model）
# ==============================================================================

def _wp_features(score_diff: float, max_score: float, sec: float) -> list[float]:
    sd = score_diff / 100.0
    prog = min(1.0, max(max_score / 1000.0, sec / 600.0))
    # 特征：[截距, 分差/100, 分差×综合进度(随进度单调放大领先优势)]
    return [1.0, sd, sd * prog]


def _roc_auc(probs: list[float], labels: list[float]) -> float:
    pairs = sorted(zip(probs, labels), key=lambda x: x[0])
    n_pos = sum(1 for _, y in pairs if y > 0.5)
    n_neg = len(pairs) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    rank_sum = 0.0
    for idx, (_p, y) in enumerate(pairs, 1):
        if y > 0.5:
            rank_sum += idx
    return round((rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg), 4)


def fit_win_probability_model(matches: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    """基于全部 30s F 走势采样点拟合对称化实时胜率模型，并挖掘历史十大翻盘局与悬念局。"""
    X: list[list[float]] = []
    y: list[float] = []
    sample_matches: list[tuple[str, dict[str, Any], int]] = []

    for name, d in matches:
        s1_f = float((d.get("score") or {}).get("team1", 0))
        s2_f = float((d.get("score") or {}).get("team2", 0))
        if s1_f == s2_f:
            continue
        winner = 1 if s1_f > s2_f else 2
        flow = d.get("flow") or []
        if len(flow) < 3:
            continue
        sample_matches.append((name, d, winner))
        for pt in flow:
            sec = float(pt.get("sec", 0))
            if sec < 30:
                continue
            ps1, ps2 = float(pt["team1"]), float(pt["team2"])
            ms = max(ps1, ps2)
            # 对称化双边采样，确保分差为 0 时胜率严格 50%
            X.append(_wp_features(ps1 - ps2, ms, sec))
            y.append(1.0 if winner == 1 else 0.0)
            X.append(_wp_features(ps2 - ps1, ms, sec))
            y.append(1.0 if winner == 2 else 0.0)

    if len(X) < 20:
        return {"weights": [], "n_samples": 0}

    w = fit_logistic_newton(X, y, l2=0.05)
    w[0] = 0.0  # 严格对称
    probs = [sigmoid(sum(wj * xj for wj, xj in zip(w, row))) for row in X]
    brier = statistics.mean((p - yi) ** 2 for p, yi in zip(probs, y))
    logloss = -statistics.mean(
        yi * math.log(max(1e-6, p)) + (1.0 - yi) * math.log(max(1e-6, 1.0 - p))
        for p, yi in zip(probs, y)
    )
    acc = statistics.mean(1.0 if ((p >= 0.5) == (yi > 0.5)) else 0.0 for p, yi in zip(probs, y))
    auc = _roc_auc(probs, y)

    # 生成胜率曲面速查表（领先分差 × 领跑方进度，假设时间线性关联进度）
    grid_diffs = [50, 100, 200, 300, 450]
    grid_progs = [200, 400, 600, 800]
    surface: list[dict[str, Any]] = []
    for sd in grid_diffs:
        row_d: dict[str, Any] = {"lead_pts": sd}
        for ms in grid_progs:
            est_sec = 60.0 + ms * 0.45
            p_win = sigmoid(sum(wj * xj for wj, xj in zip(w, _wp_features(sd, ms, est_sec))))
            row_d[f"at_{ms}"] = round(p_win * 100.0, 1)
        surface.append(row_d)

    # 扫描所有对局，找最大翻盘局（胜方中途最低胜率）与最跌宕悬念局（总胜率绝对波动和）
    comebacks: list[dict[str, Any]] = []
    for name, d, winner in sample_matches:
        flow = [pt for pt in (d.get("flow") or []) if pt.get("sec", 0) >= 30]
        if len(flow) < 2:
            continue
        wp_series: list[tuple[int, float, int, int]] = []
        for pt in flow:
            sec = int(pt["sec"])
            ps1, ps2 = int(pt["team1"]), int(pt["team2"])
            sd = (ps1 - ps2) if winner == 1 else (ps2 - ps1)
            p_w = sigmoid(sum(wj * xj for wj, xj in zip(w, _wp_features(sd, max(ps1, ps2), sec))))
            wp_series.append((sec, p_w, ps1, ps2))
        min_pt = min(wp_series, key=lambda t: t[1])
        volatility = sum(abs(b[1] - a[1]) for a, b in zip(wp_series, wp_series[1:]))
        # 翻盘定义：胜方曾落后且最低胜率 < 40%
        comebacks.append({
            "match": name,
            "map": d.get("map"),
            "winner": winner,
            "final_score": f"{d['score']['team1']}:{d['score']['team2']}",
            "min_wp_pct": round(min_pt[1] * 100.0, 1),
            "at_sec": min_pt[0],
            "score_at_min": f"{min_pt[2]}:{min_pt[3]}",
            "max_deficit": abs(min_pt[2] - min_pt[3]) if ((min_pt[2] < min_pt[3]) == (winner == 1)) else 0,
            "wpa_volatility": round(volatility * 100.0, 1),
        })

    top_comebacks = sorted([c for c in comebacks if c["min_wp_pct"] < 42.0], key=lambda c: c["min_wp_pct"])[:10]
    top_thrillers = sorted(comebacks, key=lambda c: -c["wpa_volatility"])[:8]

    return {
        "weights": [round(x, 4) for x in w],
        "n_samples": len(X) // 2,
        "brier": round(brier, 4),
        "logloss": round(logloss, 4),
        "accuracy": round(acc * 100.0, 1),
        "auc": auc,
        "surface": surface,
        "top_comebacks": top_comebacks,
        "top_thrillers": top_thrillers,
    }


# ==============================================================================
# 4B. 终极 AI 行为诊断器（Ultimate AI Diagnostics）
# ==============================================================================

def diagnose_ultimate_ai(
    fight_analyses: list[MatchAnalysis],
    min_ai_ults: int = 8,
) -> dict[str, Any]:
    """对比各英雄 AI 与真人的大招充能/憋大/带大阵亡/效率表现，自动产出 AI 调参诊断清单。"""
    def _new_b() -> dict[str, Any]:
        return {
            "charged": 0, "used": 0, "holds": [], "dwu_cycle": 0,
            "uev": [], "uwc": [], "direct_k": 0, "net_k10": [],
            "wins": 0, "dec": 0, "disadv_used": 0, "disadv_wins": 0,
        }

    ai_h: dict[str, dict[str, Any]] = defaultdict(_new_b)
    hu_h: dict[str, dict[str, Any]] = defaultdict(_new_b)

    for ma in fight_analyses:
        for ev in ma.events:
            if ev.etype == "ult_charged" and ev.actor and ev.actor_hero:
                is_ai = ma.players.get(ev.actor, {}).get("is_ai", True)
                (ai_h if is_ai else hu_h)[ev.actor_hero]["charged"] += 1
        for f in ma.fights:
            for ev in f.events:
                if ev.etype == "kill" and ev.victim and ev.victim_hero and ev.died_with_ult_first:
                    is_ai = ma.players.get(ev.victim, {}).get("is_ai", True)
                    (ai_h if is_ai else hu_h)[ev.victim_hero]["dwu_cycle"] += 1
                elif ev.etype == "ult" and ev.actor and ev.actor_hero:
                    is_ai = ma.players.get(ev.actor, {}).get("is_ai", True)
                    b = (ai_h if is_ai else hu_h)[ev.actor_hero]
                    b["used"] += 1
                    b["direct_k"] += ev.ult_direct_kills
                    b["net_k10"].append(ev.ult_team_net_k10)
                    b["uwc"].append(ev.ult_win_contrib * 100.0)
                    if ev.ult_hold_sec is not None:
                        b["holds"].append(ev.ult_hold_sec)
                    if ev.ult_excess_mansec is not None:
                        b["uev"].append(ev.ult_excess_mansec)
                    if f.winner_composite in (1, 2):
                        b["dec"] += 1
                        won = f.winner_composite == ev.team
                        if won:
                            b["wins"] += 1
                        if ev.pre_diff <= -1:
                            b["disadv_used"] += 1
                            if won:
                                b["disadv_wins"] += 1

    rows: list[dict[str, Any]] = []
    for h, st in ai_h.items():
        if st["used"] < min_ai_ults:
            continue
        hold_avg = mean_safe(st["holds"], 1)
        dwu_rate = min(100.0, pct(st["dwu_cycle"], max(1, st["charged"]))) if st["charged"] else 0.0
        uev_avg = mean_safe(st["uev"], 1)
        uwc_avg = mean_safe(st["uwc"], 1)
        uwr = pct(st["wins"], st["dec"])
        hu = hu_h.get(h)
        hu_hold = mean_safe(hu["holds"], 1) if (hu and len(hu["holds"]) >= 3) else None

        # 自动诊断标签
        flags = []
        if hold_avg >= 42.0 or dwu_rate >= 45.0:
            flags.append("过保守/爱憋死")
        if uev_avg <= 6.0 or uwc_avg <= 8.5:
            flags.append("收益偏低/易空大")
        if not flags and uev_avg >= 15.0 and dwu_rate <= 32.0:
            flags.append("AI大招高效")
        diag = "；".join(flags) if flags else "正常"

        rows.append({
            "hero": h,
            "ai_ults": st["used"],
            "ai_charged": st["charged"],
            "hold_sec": hold_avg,
            "hu_hold_sec": hu_hold,
            "dwu_rate": dwu_rate,
            "ult_wr": uwr,
            "uev": uev_avg,
            "uwc": uwc_avg,
            "direct_k": round(st["direct_k"] / st["used"], 2),
            "net_k10": mean_safe(st["net_k10"], 2),
            "diagnosis": diag,
        })

    # 按“问题严重度”（憋大时长 + 带大阵亡率 - UEV）倒序排列，最需要调优的 AI 英雄排最前
    rows.sort(key=lambda r: -(r["hold_sec"] * 0.6 + r["dwu_rate"] * 0.8 - r["uev"]))
    return {"heroes": rows}


# ==============================================================================
# 4C. 版本/时间演进准因果监测（Temporal / Version Drift）
# ==============================================================================

def analyze_version_drift(
    matches: list[tuple[str, dict[str, Any]]],
    split_date: str | None = None,
    min_games_each: int = 4,
) -> dict[str, Any]:
    """将历史对局切分为「前期」与「近期」，对比英雄登场率、EB 胜率与去混淆 RAPM 的演化漂移。"""
    ordered = sorted(matches, key=lambda x: x[0])
    if len(ordered) < 20:
        return {"early_n": 0, "recent_n": 0, "drifts": []}

    if split_date:
        early = [m for m in ordered if m[0] < split_date]
        recent = [m for m in ordered if m[0] >= split_date]
        split_label = split_date
    else:
        mid = len(ordered) // 2
        early = ordered[:mid]
        recent = ordered[mid:]
        split_label = recent[0][0][:10]

    if len(early) < 8 or len(recent) < 8:
        return {"early_n": len(early), "recent_n": len(recent), "drifts": []}

    rapm_e = fit_joint_rapm(early)
    rapm_r = fit_joint_rapm(recent)

    def _agg_period(subset: list[tuple[str, dict[str, Any]]]) -> dict[str, tuple[float, float]]:
        acc: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
        for _n, d in subset:
            s1, s2 = float(d["score"]["team1"]), float(d["score"]["team2"])
            wt = 1 if s1 > s2 else (2 if s2 > s1 else 0)
            for p in d.get("players") or []:
                tm = int(p.get("team", 0))
                if tm not in (1, 2):
                    continue
                wv = 1.0 if wt == tm else (0.5 if wt == 0 else 0.0)
                hs = p.get("heroes") or []
                tot = sum(max(0, int(h.get("sec", 0))) for h in hs)
                if tot <= 0:
                    continue
                for h in hs:
                    sh = max(0, int(h.get("sec", 0))) / float(tot)
                    acc[h["hero"]][0] += wv * sh
                    acc[h["hero"]][1] += sh
        return {k: (v[0], v[1]) for k, v in acc.items()}

    ae = _agg_period(early)
    ar = _agg_period(recent)
    all_h = set(ae) & set(ar)
    drifts: list[dict[str, Any]] = []
    for h in all_h:
        we, ge = ae[h]
        wr, gr = ar[h]
        if ge < min_games_each or gr < min_games_each:
            continue
        eb_e = eb_rate(we, ge, 0.5, 6.0) * 100.0
        eb_r = eb_rate(wr, gr, 0.5, 6.0) * 100.0
        pe = 100.0 * ge / (2 * len(early))
        pr = 100.0 * gr / (2 * len(recent))
        re_pts = rapm_e["heroes"].get(h, {}).get("rapm_pts", 0.0)
        rr_pts = rapm_r["heroes"].get(h, {}).get("rapm_pts", 0.0)
        drifts.append({
            "hero": h,
            "early_g": round(ge, 1),
            "recent_g": round(gr, 1),
            "pick_early": round(pe, 1),
            "pick_recent": round(pr, 1),
            "pick_delta": round(pr - pe, 1),
            "eb_wr_early": round(eb_e, 1),
            "eb_wr_recent": round(eb_r, 1),
            "eb_wr_delta": round(eb_r - eb_e, 1),
            "rapm_early": re_pts,
            "rapm_recent": rr_pts,
            "rapm_delta": round(rr_pts - re_pts, 1),
        })
    drifts.sort(key=lambda r: -abs(r["rapm_delta"]))
    return {
        "split_label": split_label,
        "early_range": f"{early[0][0][:10]} ~ {early[-1][0][:10]}",
        "recent_range": f"{recent[0][0][:10]} ~ {recent[-1][0][:10]}",
        "early_n": len(early),
        "recent_n": len(recent),
        "drifts": drifts,
    }


# ==============================================================================
# 4D. 战线经济学 & 地图动力学（Tug Economy & Map Dynamics）
# ==============================================================================

def analyze_economy_and_maps(
    matches: list[tuple[str, dict[str, Any]]],
    fight_analyses: list[MatchAnalysis] | None = None,
) -> dict[str, Any]:
    """分析战线推进转化率（contrib/push）与各地图动力学差异。"""
    registry = load_hero_registry()
    sub_eco: dict[str, dict[str, float]] = defaultdict(lambda: {"contrib": 0.0, "push": 0.0, "sec": 0.0})
    map_acc: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "matches": 0, "durs": [], "tot_scores": [], "contest_pcts": [],
        "comebacks": 0, "lead_flips": [],
    })

    for _name, d in matches:
        mname = d.get("map") or "未知"
        dur = max(1, int(d.get("duration", 0)))
        s1, s2 = float(d["score"]["team1"]), float(d["score"]["team2"])
        ma_m = map_acc[mname]
        ma_m["matches"] += 1
        ma_m["durs"].append(dur)
        ma_m["tot_scores"].append((s1 + s2) / (dur / 60.0))  # 每分钟双队总得分（节奏）

        flow = [pt for pt in (d.get("flow") or []) if pt.get("sec", 0) >= 30]
        if flow:
            c_tot = sum(int(pt.get("contest_sec", 0)) for pt in flow)
            ma_m["contest_pcts"].append(100.0 * c_tot / max(1, len(flow) * 30))
            signs = [1 if pt["diff"] > 0 else (-1 if pt["diff"] < 0 else 0) for pt in flow if pt["diff"] != 0]
            flips = sum(1 for a, b in zip(signs, signs[1:]) if a != b)
            ma_m["lead_flips"].append(flips)
            # 曾落后 >= 150 分却翻盘
            wt = 1 if s1 > s2 else (2 if s2 > s1 else 0)
            if wt == 1 and min(pt["diff"] for pt in flow) <= -150:
                ma_m["comebacks"] += 1
            elif wt == 2 and max(pt["diff"] for pt in flow) >= 150:
                ma_m["comebacks"] += 1

        for p in d.get("players") or []:
            hs = p.get("heroes") or []
            tot_sec = sum(max(0, int(h.get("sec", 0))) for h in hs)
            if tot_sec <= 0:
                continue
            pc = float(p.get("score_contrib", 0))
            pp = float(p.get("push_total", 0))
            for h in hs:
                sec = max(0, int(h.get("sec", 0)))
                sh = sec / float(tot_sec)
                sub = registry.get(h["hero"], {}).get("subrole", "其他")
                sub_eco[sub]["contrib"] += pc * sh
                sub_eco[sub]["push"] += pp * sh
                sub_eco[sub]["sec"] += sec

    # 融合团战级地图特征（首杀胜率、暴击/地形首杀、防守半场红利）
    map_fight: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "fights": 0, "m": 0, "durs": [], "fb_w": 0, "fb_d": 0,
        "env_fb": 0, "crit_fb": 0, "def_w": 0, "def_d": 0,
    })
    if fight_analyses:
        for ma in fight_analyses:
            mf = map_fight[ma.map_name]
            mf["m"] += 1
            for f in ma.fights:
                mf["fights"] += 1
                mf["durs"].append(f.duration)
                if f.first_blood_team in (1, 2) and f.winner_composite in (1, 2):
                    mf["fb_d"] += 1
                    if f.winner_composite == f.first_blood_team:
                        mf["fb_w"] += 1
                    if f.first_blood_event:
                        if f.first_blood_event.raw.get("env"):
                            mf["env_fb"] += 1
                        if f.first_blood_event.raw.get("crit"):
                            mf["crit_fb"] += 1
                if f.winner_composite in (1, 2):
                    if f.frontline_start < 0.42:
                        mf["def_d"] += 1
                        if f.winner_composite == 1:
                            mf["def_w"] += 1
                    elif f.frontline_start > 0.58:
                        mf["def_d"] += 1
                        if f.winner_composite == 2:
                            mf["def_w"] += 1

    sub_rows = []
    for sub in ["重装", "长枪", "自由人", "增伤辅", "保护辅"]:
        st = sub_eco.get(sub)
        if not st or st["sec"] <= 0:
            continue
        p10 = 600.0 / st["sec"]
        sub_rows.append({
            "subrole": sub,
            "contrib_per_10m": round(st["contrib"] * p10, 1),
            "push_per_10m": round(st["push"] * p10, 1),
            "contrib_ratio": round(st["contrib"] / max(1e-6, st["push"]), 3),
        })

    map_rows = []
    for mname, st in sorted(map_acc.items(), key=lambda kv: -kv[1]["matches"]):
        mf = map_fight.get(mname)
        map_rows.append({
            "map": mname,
            "mode": "机动推进" if mname in PUSH_MAPS else "占领要点",
            "matches": st["matches"],
            "avg_dur": round(statistics.mean(st["durs"]), 0),
            "score_pace": mean_safe(st["tot_scores"], 1),
            "contest_pct": mean_safe(st["contest_pcts"], 1),
            "avg_flips": mean_safe(st["lead_flips"], 2),
            "comeback_rate": pct(st["comebacks"], st["matches"]),
            "fights_per_match": round(mf["fights"] / mf["m"], 1) if (mf and mf["m"]) else 0.0,
            "fb_wr": pct(mf["fb_w"], mf["fb_d"]) if mf else 0.0,
            "def_wr": pct(mf["def_w"], mf["def_d"]) if mf else 0.0,
            "env_fb_pct": pct(mf["env_fb"], mf["fb_d"]) if mf else 0.0,
            "crit_fb_pct": pct(mf["crit_fb"], mf["fb_d"]) if mf else 0.0,
        })

    return {"subrole_economy": sub_rows, "maps": map_rows}


def analyze_extras(
    matches: list[tuple[str, dict[str, Any]]],
    fight_analyses: list[MatchAnalysis],
    split_date: str | None = None,
) -> dict[str, Any]:
    return {
        "win_prob": fit_win_probability_model(matches),
        "ai_diagnostics": diagnose_ultimate_ai(fight_analyses),
        "version_drift": analyze_version_drift(matches, split_date=split_date),
        "economy_and_maps": analyze_economy_and_maps(matches, fight_analyses),
    }


def render_extras_markdown(res: dict[str, Any]) -> str:
    out: list[str] = []
    out.append("# NGOW 拓展数学建模报告（胜率曲面 / 终极AI诊断 / 版本漂移 / 战线与地图动力学）\n")

    # 4A
    wp = res["win_prob"]
    out.append("## 1. 实时胜率曲面与惊天翻盘模型（Win Probability Model）")
    if wp.get("n_samples"):
        out.append(
            f"- **拟合检验**（`{wp['n_samples']}` 个 30s 状态点对称拟合）："
            f"ROC-AUC = **{wp['auc']:.4f}** ｜ Brier Score = **{wp['brier']:.4f}** ｜ 分类准确率 = **{wp['accuracy']}%**\n"
            f"- **逻辑回归系数** `[截距, 分差/100, 分差×进度]` = `{wp['weights']}`\n"
        )
        out.append("### 1.1 不同领先分差 × 进度下的实时胜率速查表")
        out.append(
            md_table(
                ["领先分差", "领跑方 200分", "领跑方 400分", "领跑方 600分", "领跑方 800分"],
                [
                    [f"+{r['lead_pts']} 分", f"{r['at_200']}%", f"{r['at_400']}%", f"{r['at_600']}%", f"{r['at_800']}%"]
                    for r in wp["surface"]
                ],
                right_cols={1, 2, 3, 4},
            )
        )
        if wp["top_comebacks"]:
            out.append("\n### 1.2 历史十大惊天大翻盘（按胜方中途最低实时胜率排序）")
            out.append(
                md_table(
                    ["对局", "地图", "终局比分", "胜方", "中途最低胜率", "发生时刻", "当时比分", "全场胜率波动"],
                    [
                        [
                            c["match"], c["map"], c["final_score"], f"队{c['winner']}",
                            f"{c['min_wp_pct']}%", f"{c['at_sec']}s", c["score_at_min"], f"{c['wpa_volatility']}%",
                        ]
                        for c in wp["top_comebacks"]
                    ],
                    right_cols={4, 5, 7},
                )
            )

    # 4B
    ai = res["ai_diagnostics"]
    out.append("\n## 2. 终极 AI 大招行为诊断雷达（按问题优先级排序）")
    out.append("> 直接诊断 `系统-终极AI` 在各英雄上的开大门槛：高憋大时长/高带大阵亡率提示 `ai_judge` 条件偏严，负/低 UEV 提示开大时机不佳。\n")
    if ai["heroes"]:
        out.append(
            md_table(
                ["英雄", "AI开大数", "AI均憋大(s)", "真人憋大(s)", "带大阵亡%", "大招赢团%", "UEV(人·秒)", "UWC/大", "10s直杀/队净", "诊断建议"],
                [
                    [
                        r["hero"], r["ai_ults"], f"{r['hold_sec']:.1f}",
                        f"{r['hu_hold_sec']:.1f}" if r["hu_hold_sec"] is not None else "-",
                        f"{r['dwu_rate']}%", f"{r['ult_wr']}%",
                        f"{r['uev']:+.1f}", f"{r['uwc']:+.1f}%",
                        f"{r['direct_k']:.2f} / {r['net_k10']:+.2f}",
                        r["diagnosis"],
                    ]
                    for r in ai["heroes"]
                ],
                right_cols={1, 2, 3, 4, 5, 6, 7, 8},
            )
        )

    # 4C
    vd = res["version_drift"]
    out.append("\n## 3. 版本 / 时段演进与英雄强度漂移")
    if vd.get("drifts"):
        out.append(
            f"- **切分边界**：`{vd['split_label']}` ｜ 前期 `{vd['early_range']}` ({vd['early_n']}场) vs 近期 `{vd['recent_range']}` ({vd['recent_n']}场)\n"
        )
        out.append(
            md_table(
                ["英雄", "前/近场数", "登场率变化", "EB胜率变化", "前期RAPM", "近期RAPM", "RAPM跃迁(分)"],
                [
                    [
                        r["hero"], f"{r['early_g']:.0f} / {r['recent_g']:.0f}",
                        f"{r['pick_early']}% → {r['pick_recent']}% ({r['pick_delta']:+.1f}%)",
                        f"{r['eb_wr_early']}% → {r['eb_wr_recent']}% ({r['eb_wr_delta']:+.1f}%)",
                        f"{r['rapm_early']:+.1f}", f"{r['rapm_recent']:+.1f}", f"{r['rapm_delta']:+.1f}",
                    ]
                    for r in vd["drifts"][:15]
                ],
                right_cols={1, 2, 3, 4, 5, 6},
            )
        )

    # 4D
    em = res["economy_and_maps"]
    out.append("\n## 4. 战线经济学与地图动力学")
    out.append("### 4.1 五大子职责战线推进转化效率（contrib / push）")
    if em["subrole_economy"]:
        out.append(
            md_table(
                ["子职责", "每10分实际得分贡献", "每10分推进意愿累计", "推进转化率 (contrib/push)"],
                [
                    [r["subrole"], f"{r['contrib_per_10m']:.1f}", f"{r['push_per_10m']:.1f}", f"{r['contrib_ratio']:.3f}"]
                    for r in em["subrole_economy"]
                ],
                right_cols={1, 2, 3},
            )
        )
    out.append("\n### 4.2 各地图动力学指纹")
    if em["maps"]:
        out.append(
            md_table(
                ["地图", "模式", "场数", "均时", "得分节奏(/分)", "争夺%", "领跑翻转", "大翻盘%", "场均团", "首杀胜率", "防守半场胜率", "暴击/地形首杀"],
                [
                    [
                        r["map"], r["mode"], r["matches"], f"{r['avg_dur']:.0f}s",
                        f"{r['score_pace']:.1f}", f"{r['contest_pct']}%", f"{r['avg_flips']:.2f}",
                        f"{r['comeback_rate']}%", f"{r['fights_per_match']:.1f}",
                        f"{r['fb_wr']}%", f"{r['def_wr']}%",
                        f"{r['crit_fb_pct']}% / {r['env_fb_pct']}%",
                    ]
                    for r in em["maps"]
                ],
                right_cols={2, 3, 4, 5, 6, 7, 8, 9, 10, 11},
            )
        )

    return "\n".join(out) + "\n"
