#!/usr/bin/env python3
"""NGOW 英雄数学建模引擎：绝对强度、相对强度、对位矩阵、双核协同与阵容适配。

核心数学方法：
1. 英雄 + 玩家联合岭回归（Joint Deconfounded RAPM）：
   y_m = β_0 + Σ θ_h (X_{1,h} - X_{2,h}) + Σ α_p (Z_{1,p} - Z_{2,p}) + ε_m
   - y_m = (score1 - score2) / 1000（归一化净胜分）
   - 剥离真人/具体 AI 操作者、队友与对手的混杂偏置，提取纯英雄边际净分贡献 θ_h（单位：分/局）及标准误 SE
2. 绝对强度 vs 相对强度：
   - 绝对强度：去混淆 RAPM 净分、经验贝叶斯平滑胜率（EB-WR）、面板全维效率分、团战 FIS/UWC
   - 相对强度：非镜像局胜率与净分差（剥离双雾子/双卢西奥/双索杰恩的 50% 锁死效应）、同子职责内 Z-Score、替换价值 VORP
3. 对位情况（Macro + Micro）：
   - 宏观胜负对位 Counter Delta：超出两英雄独立基准胜率差的净克制值
   - 微观直接击杀对位 Duel Matrix：基于 111 场事件流的直接击杀比、贝叶斯单挑胜率与杠杆净差 ΔV
4. 适配阵容（Synergy & Composition Fit）：
   - 双英雄协同增益 Synergy Lift：同队胜率相对独立预期和的超额提升（排除镜像）
   - 职责组合结构（基于 app.ow 的五类子职责：重装/长枪/自由人/增伤辅/保护辅）胜率与净分分析
"""

from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from typing import Any

from common import (
    eb_rate,
    fit_ridge,
    load_hero_registry,
    logit,
    md_table,
    mean_safe,
    pct,
    sigmoid,
)
from fight_model import MatchAnalysis


def fit_joint_rapm(
    matches: list[tuple[str, dict[str, Any]]],
    lambda_hero: float = 12.0,
    lambda_player: float = 10.0,
) -> dict[str, Any]:
    """拟合英雄 + 玩家联合岭回归模型，同时产出纯英雄强度 θ_h 与纯玩家实力 α_p。"""
    hero_set: set[str] = set()
    player_set: set[str] = set()
    hero_play_matches: Counter[str] = Counter()
    player_play_matches: Counter[str] = Counter()

    parsed_rows: list[tuple[dict[str, float], dict[str, float], float]] = []
    for _name, d in matches:
        s1 = float((d.get("score") or {}).get("team1", 0))
        s2 = float((d.get("score") or {}).get("team2", 0))
        y = (s1 - s2) / 1000.0
        h_diff: dict[str, float] = defaultdict(float)
        p_diff: dict[str, float] = defaultdict(float)

        for p in d.get("players") or []:
            tm = int(p.get("team", 0))
            if tm not in (1, 2):
                continue
            sgn = 1.0 if tm == 1 else -1.0
            pn = p["name"]
            player_set.add(pn)
            player_play_matches[pn] += 1
            p_diff[pn] += sgn

            heroes = p.get("heroes") or []
            tot_sec = sum(max(0, int(h.get("sec", 0))) for h in heroes)
            if tot_sec <= 0:
                continue
            for h in heroes:
                sec = max(0, int(h.get("sec", 0)))
                if sec <= 0:
                    continue
                hn = h["hero"]
                w = sec / float(tot_sec)
                hero_set.add(hn)
                if w >= 0.25:
                    hero_play_matches[hn] += 1
                h_diff[hn] += sgn * w

        parsed_rows.append((h_diff, p_diff, y))

    hero_list = sorted(hero_set)
    player_list = sorted(player_set)
    h_idx = {h: 1 + i for i, h in enumerate(hero_list)}
    p_idx = {p: 1 + len(hero_list) + i for i, p in enumerate(player_list)}
    n_cols = 1 + len(hero_list) + len(player_list)

    X: list[list[float]] = []
    ys: list[float] = []
    for h_diff, p_diff, y in parsed_rows:
        row = [0.0] * n_cols
        row[0] = 1.0  # 截距（队1先手/选边偏置）
        for hn, val in h_diff.items():
            row[h_idx[hn]] = val
        for pn, val in p_diff.items():
            row[p_idx[pn]] = val
        X.append(row)
        ys.append(y)

    penalties = [1e-4] + [lambda_hero] * len(hero_list) + [lambda_player] * len(player_list)
    weights, ses, r2 = fit_ridge(X, ys, penalties)

    hero_rapm: dict[str, dict[str, float]] = {}
    for h in hero_list:
        i = h_idx[h]
        # 还原到 1000 分制（分/局）
        coef = weights[i] * 1000.0
        se = ses[i] * 1000.0
        hero_rapm[h] = {
            "rapm_pts": round(coef, 1),
            "rapm_se": round(se, 1),
            "rapm_z": round(coef / se, 2) if se > 1e-6 else 0.0,
            "n_matches": hero_play_matches[h],
        }

    player_rapm: dict[str, dict[str, float]] = {}
    for p in player_list:
        i = p_idx[p]
        coef = weights[i] * 1000.0
        se = ses[i] * 1000.0
        player_rapm[p] = {
            "rapm_pts": round(coef, 1),
            "rapm_se": round(se, 1),
            "rapm_z": round(coef / se, 2) if se > 1e-6 else 0.0,
            "n_matches": player_play_matches[p],
        }

    return {
        "intercept_pts": round(weights[0] * 1000.0, 1) if weights else 0.0,
        "r2": r2,
        "n_matches": len(matches),
        "heroes": hero_rapm,
        "players": player_rapm,
    }


def _primary_hero(player_entry: dict[str, Any]) -> tuple[str | None, float]:
    heroes = player_entry.get("heroes") or []
    if not heroes:
        return None, 0.0
    tot = sum(max(0, int(h.get("sec", 0))) for h in heroes)
    best = max(heroes, key=lambda h: int(h.get("sec", 0)))
    share = int(best.get("sec", 0)) / float(tot) if tot > 0 else 0.0
    return best.get("hero"), share


def analyze_heroes(
    matches: list[tuple[str, dict[str, Any]]],
    fight_analyses: list[MatchAnalysis] | None = None,
    fight_macro: dict[str, Any] | None = None,
    rapm: dict[str, Any] | None = None,
    min_games: int = 5,
    min_pair_games: int = 5,
    min_duels: int = 8,
) -> dict[str, Any]:
    """构建完整英雄分析：绝对/相对强度、宏观与微观对位、双核协同、阵容原型。"""
    registry = load_hero_registry()
    rapm = rapm or fit_joint_rapm(matches)

    # 1. 聚合每英雄的跨局胜率、非镜像胜率、面板每10分钟统计、操作者构成
    h_acc: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "games": 0.0,
        "wins": 0.0,
        "non_mirror_games": 0.0,
        "non_mirror_wins": 0.0,
        "non_mirror_score_diffs": [],
        "human_games": 0.0,
        "ai_games": 0.0,
        "sec": 0,
        "elim": 0, "death": 0, "fb": 0, "solo": 0,
        "dmg": 0.0, "heal": 0.0, "taken": 0.0, "blk": 0.0, "recv": 0.0,
        "assists": 0, "ult_e": 0, "ult_u": 0,
        "contrib": 0.0, "push": 0.0,
        "acc_w": [], "crit_w": [],
    })

    # 宏观对位与双核协同统计（按每局主用英雄 share >= 0.4）
    matchup_wl: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0.0])  # (A, B) -> [A_wins, games]
    synergy_wl: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0.0])  # (A, B) sorted -> [wins, games]

    # 阵容结构（按 5 子职责计数）与英雄-子职责适配
    comp_stats: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])  # sig -> [wins, games, net_score_sum]
    hero_subrole_fit: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))

    for _name, d in matches:
        s1 = float((d.get("score") or {}).get("team1", 0))
        s2 = float((d.get("score") or {}).get("team2", 0))
        w_team = 1 if s1 > s2 else (2 if s2 > s1 else 0)
        net_s1 = s1 - s2

        team_heroes: dict[int, set[str]] = {1: set(), 2: set()}
        team_subroles: dict[int, Counter[str]] = {1: Counter(), 2: Counter()}
        team_hero_shares: dict[int, dict[str, float]] = {1: defaultdict(float), 2: defaultdict(float)}

        for p in d.get("players") or []:
            tm = int(p.get("team", 0))
            if tm not in (1, 2):
                continue
            heroes = p.get("heroes") or []
            tot_sec = sum(max(0, int(h.get("sec", 0))) for h in heroes)
            if tot_sec <= 0:
                continue
            p_contrib = float(p.get("score_contrib", 0))
            p_push = float(p.get("push_total", 0))
            is_ai = bool(p.get("is_ai", False))

            ph, pshare = _primary_hero(p)
            if ph and pshare >= 0.4:
                team_heroes[tm].add(ph)
                sub = registry.get(ph, {}).get("subrole", "其他")
                team_subroles[tm][sub] += 1

            for h in heroes:
                sec = max(0, int(h.get("sec", 0)))
                if sec <= 0:
                    continue
                hn = h["hero"]
                share = sec / float(tot_sec)
                team_hero_shares[tm][hn] += share
                st = h_acc[hn]
                st["games"] += share
                if w_team == tm:
                    st["wins"] += share
                elif w_team == 0:
                    st["wins"] += 0.5 * share
                if is_ai:
                    st["ai_games"] += share
                else:
                    st["human_games"] += share
                st["sec"] += sec
                st["elim"] += int(h.get("elim", 0))
                st["death"] += int(h.get("death", 0))
                st["fb"] += int(h.get("final_blow", 0))
                st["solo"] += int(h.get("solo_kills", 0))
                st["dmg"] += float(h.get("hero_dmg", 0.0))
                st["heal"] += float(h.get("healing", 0.0))
                st["taken"] += float(h.get("dmg_taken", 0.0))
                st["blk"] += float(h.get("dmg_blocked", 0.0))
                st["recv"] += float(h.get("heal_received", 0.0))
                st["assists"] += int(h.get("assists", 0))
                st["ult_e"] += int(h.get("ult_earned", 0))
                st["ult_u"] += int(h.get("ult_used", 0))
                st["contrib"] += p_contrib * share
                st["push"] += p_push * share
                if float(h.get("accuracy_pct", 0)) > 0:
                    st["acc_w"].append(float(h["accuracy_pct"]))
                if float(h.get("crit_accuracy_pct", 0)) > 0:
                    st["crit_w"].append(float(h["crit_accuracy_pct"]))

        # 非镜像统计
        all_h_in_match = set(team_hero_shares[1]) | set(team_hero_shares[2])
        for hn in all_h_in_match:
            sh1 = team_hero_shares[1].get(hn, 0.0)
            sh2 = team_hero_shares[2].get(hn, 0.0)
            # 仅一队明显选用（另一队 < 0.15）视为非镜像局
            if sh1 >= 0.4 and sh2 < 0.15:
                st = h_acc[hn]
                st["non_mirror_games"] += 1.0
                st["non_mirror_wins"] += 1.0 if w_team == 1 else (0.5 if w_team == 0 else 0.0)
                st["non_mirror_score_diffs"].append(net_s1)
            elif sh2 >= 0.4 and sh1 < 0.15:
                st = h_acc[hn]
                st["non_mirror_games"] += 1.0
                st["non_mirror_wins"] += 1.0 if w_team == 2 else (0.5 if w_team == 0 else 0.0)
                st["non_mirror_score_diffs"].append(-net_s1)

        # 宏观胜负对位（排除双方共享同一英雄的镜像污染）
        h1_only = team_heroes[1] - team_heroes[2]
        h2_only = team_heroes[2] - team_heroes[1]
        for a in h1_only:
            for b in h2_only:
                if w_team == 1:
                    matchup_wl[(a, b)][0] += 1.0
                elif w_team == 0:
                    matchup_wl[(a, b)][0] += 0.5
                    matchup_wl[(b, a)][0] += 0.5
                else:
                    matchup_wl[(b, a)][0] += 1.0
                matchup_wl[(a, b)][1] += 1.0
                matchup_wl[(b, a)][1] += 1.0

        # 双英雄同队协同（取该队独有或至少其中一方非镜像）
        for tm in (1, 2):
            hs = sorted(team_heroes[tm])
            opp_hs = team_heroes[3 - tm]
            win_val = 1.0 if w_team == tm else (0.5 if w_team == 0 else 0.0)
            for i in range(len(hs)):
                for j in range(i + 1, len(hs)):
                    a, b = hs[i], hs[j]
                    # 排除对面完全镜像这对双人组
                    if a in opp_hs and b in opp_hs:
                        continue
                    synergy_wl[(a, b)][0] += win_val
                    synergy_wl[(a, b)][1] += 1.0

            # 阵容子职责结构签名（仅统计 5 人主用英雄完整的队伍）
            if sum(team_subroles[tm].values()) == 5:
                c = team_subroles[tm]
                sig = f"{c['重装']}坦/{c['长枪']}长枪/{c['自由人']}自由/{c['增伤辅']}增伤/{c['保护辅']}保护"
                comp_stats[sig][0] += win_val
                comp_stats[sig][1] += 1.0
                comp_stats[sig][2] += net_s1 if tm == 1 else -net_s1
                # 记录每英雄搭配不同队友子职责结构（如单坦 vs 双坦、双保辅 vs 增伤+保护）
                has_2tank = c["重装"] >= 2
                supp_tag = "双增伤辅" if c["增伤辅"] >= 2 else ("双保护辅" if c["保护辅"] >= 2 else "增伤+保护")
                dps_tag = "双长枪" if c["长枪"] >= 2 else ("双自由人" if c["自由人"] >= 2 else "长枪+自由")
                for hn in team_heroes[tm]:
                    for tag in ("双坦阵" if has_2tank else "单坦阵", supp_tag, dps_tag):
                        hero_subrole_fit[hn][tag][0] += win_val
                        hero_subrole_fit[hn][tag][1] += 1.0

    # 2. 微观直接击杀对位矩阵（来自事件流）
    duel_k: dict[tuple[str, str], int] = Counter()
    duel_dv: dict[tuple[str, str], float] = defaultdict(float)
    if fight_analyses:
        for ma in fight_analyses:
            for ev in ma.events:
                if ev.etype == "kill" and ev.actor_hero and ev.victim_hero and ev.actor_hero != ev.victim_hero:
                    duel_k[(ev.actor_hero, ev.victim_hero)] += 1
                    duel_dv[(ev.actor_hero, ev.victim_hero)] += ev.dv

    # 合并团战级指标（如果已提供）
    fight_by_hero: dict[str, dict[str, Any]] = {}
    if fight_macro:
        for row in fight_macro.get("heroes") or []:
            fight_by_hero[row["name"]] = row

    # 3. 构造英雄绝对强度与相对强度表
    raw_rows: list[dict[str, Any]] = []
    for hn, st in h_acc.items():
        if st["games"] < 1.0:
            continue
        meta = registry.get(hn, {"role": "其他", "subrole": "其他", "base_hp": 250.0})
        mins = max(1e-6, st["sec"] / 60.0)
        p10 = 10.0 / mins
        rp = rapm["heroes"].get(hn, {"rapm_pts": 0.0, "rapm_se": 0.0, "rapm_z": 0.0})
        fm = fight_by_hero.get(hn, {})

        raw_wr = st["wins"] / st["games"]
        eb_wr = eb_rate(st["wins"], st["games"], prior=0.5, strength=8.0)
        nm_g = st["non_mirror_games"]
        nm_wr = (st["non_mirror_wins"] / nm_g) if nm_g > 0 else raw_wr
        nm_eb_wr = eb_rate(st["non_mirror_wins"], nm_g, prior=0.5, strength=6.0)

        dmg10 = st["dmg"] * p10
        heal10 = st["heal"] * p10
        blk10 = st["blk"] * p10
        elim10 = st["elim"] * p10
        death10 = st["death"] * p10
        fb10 = st["fb"] * p10
        ast10 = st["assists"] * p10
        contrib10 = st["contrib"] * p10
        c_ratio = st["contrib"] / st["push"] if st["push"] > 0 else 0.0
        # 全职责通用面板产出指标（伤害+治疗+0.5*阻挡）
        output10 = dmg10 + heal10 + 0.5 * blk10

        raw_rows.append({
            "hero": hn,
            "role": meta["role"],
            "subrole": meta["subrole"],
            "games": round(st["games"], 1),
            "human_pct": pct(st["human_games"], st["games"]),
            "play_min": round(mins, 1),
            # 绝对强度
            "raw_wr": round(raw_wr * 100.0, 1),
            "eb_wr": round(eb_wr * 100.0, 1),
            "rapm_pts": rp["rapm_pts"],
            "rapm_se": rp["rapm_se"],
            "rapm_z": rp["rapm_z"],
            # 非镜像相对强度
            "nm_games": int(round(nm_g)),
            "nm_wr": round(nm_wr * 100.0, 1),
            "nm_eb_wr": round(nm_eb_wr * 100.0, 1),
            "nm_score_diff": mean_safe(st["non_mirror_score_diffs"], 1),
            # 面板每10分钟
            "kd": round(st["elim"] / max(1, st["death"]), 2),
            "fb_per_10m": round(fb10, 1),
            "death_per_10m": round(death10, 1),
            "dmg_per_10m": round(dmg10, 0),
            "heal_per_10m": round(heal10, 0),
            "blk_per_10m": round(blk10, 0),
            "output_per_10m": round(output10, 0),
            "ast_per_10m": round(ast10, 1),
            "contrib_per_10m": round(contrib10, 1),
            "contrib_ratio": round(c_ratio, 3),
            # 团战联动
            "fight_wr": fm.get("fight_wr", 0.0),
            "fis_per_fight": fm.get("fis_per_fight", 0.0),
            "ult_uwc": fm.get("ult_uwc_per_u", 0.0),
            "ult_uev": fm.get("ult_excess_ms_avg", 0.0),
            # 待填充同职责相对指标
            "vorp_pts": 0.0,
            "role_z_rapm": 0.0,
            "role_z_output": 0.0,
            "abs_power_index": 0.0,
            "rel_power_index": 0.0,
            "tier": "B",
        })

    # 计算同子职责相对强度（VORP & 同职责 Z-Score）与绝对强度综合分
    by_sub: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in raw_rows:
        if r["games"] >= min_games:
            by_sub[r["subrole"]].append(r)

    sub_medians: dict[str, float] = {}
    sub_stats: dict[str, tuple[float, float, float, float]] = {}
    for sub, grp in by_sub.items():
        r_vals = [x["rapm_pts"] for x in grp]
        o_vals = [x["output_per_10m"] for x in grp]
        sub_medians[sub] = statistics.median(r_vals) if r_vals else 0.0
        rm = statistics.mean(r_vals) if r_vals else 0.0
        rs = statistics.stdev(r_vals) if len(r_vals) >= 2 else 1.0
        om = statistics.mean(o_vals) if o_vals else 0.0
        os_ = statistics.stdev(o_vals) if len(o_vals) >= 2 else 1.0
        sub_stats[sub] = (rm, max(rs, 1.0), om, max(os_, 1.0))

    # 全英雄 RAPM 与 EB-WR 标准化用于绝对强度指数（0~100，50为基准）
    qual = [r for r in raw_rows if r["games"] >= min_games]
    all_rapm = [r["rapm_pts"] for r in qual] or [0.0]
    g_rm = statistics.mean(all_rapm)
    g_rs = statistics.stdev(all_rapm) if len(all_rapm) >= 2 else 1.0

    for r in raw_rows:
        sub = r["subrole"]
        med_r = sub_medians.get(sub, 0.0)
        rm, rs, om, os_ = sub_stats.get(sub, (0.0, 1.0, 0.0, 1.0))
        r["vorp_pts"] = round(r["rapm_pts"] - med_r, 1)
        r["role_z_rapm"] = round((r["rapm_pts"] - rm) / rs, 2)
        r["role_z_output"] = round((r["output_per_10m"] - om) / os_, 2)
        # 绝对强度指数：50 + 12*(去混淆RAPM Z) + 10*(非镜像EB胜率偏移) + 5*(全队推进转化偏移)
        z_abs = (r["rapm_pts"] - g_rm) / max(g_rs, 1.0)
        nm_shift = (r["nm_eb_wr"] - 50.0) / 10.0
        abs_idx = 50.0 + 11.0 * z_abs + 9.0 * nm_shift + 0.15 * r["ult_uwc"]
        # 相对强度指数（同职责内标尺）：50 + 11*(同职责RAPM Z) + 6*(同职责产出Z) + 6*(非镜像胜率偏移)
        rel_idx = 50.0 + 11.0 * r["role_z_rapm"] + 5.0 * r["role_z_output"] + 6.0 * nm_shift
        r["abs_power_index"] = round(abs_idx, 1)
        r["rel_power_index"] = round(rel_idx, 1)
        if abs_idx >= 63:
            r["tier"] = "S"
        elif abs_idx >= 55:
            r["tier"] = "A"
        elif abs_idx >= 45:
            r["tier"] = "B"
        elif abs_idx >= 38:
            r["tier"] = "C"
        else:
            r["tier"] = "D"

    hero_eb_map = {r["hero"]: r["nm_eb_wr"] / 100.0 for r in raw_rows}
    raw_rows.sort(key=lambda r: -r["abs_power_index"])

    # 4. 宏观对位克制榜（Counter Delta）
    macro_matchups: list[dict[str, Any]] = []
    for (a, b), (aw, n) in matchup_wl.items():
        if n < min_pair_games or a >= b:
            continue
        p_ab = eb_rate(aw, n, prior=0.5, strength=4.0)
        pa = hero_eb_map.get(a, 0.5)
        pb = hero_eb_map.get(b, 0.5)
        exp_ab = sigmoid(logit(pa) - logit(pb))
        delta = (p_ab - exp_ab) * 100.0
        # 统一把优势方放左侧
        if delta >= 0:
            macro_matchups.append({
                "winner_hero": a, "loser_hero": b,
                "games": int(n), "raw_wr": round(100.0 * aw / n, 1),
                "eb_wr": round(p_ab * 100.0, 1),
                "counter_delta": round(delta, 1),
            })
        else:
            bw = n - aw
            macro_matchups.append({
                "winner_hero": b, "loser_hero": a,
                "games": int(n), "raw_wr": round(100.0 * bw / n, 1),
                "eb_wr": round((1.0 - p_ab) * 100.0, 1),
                "counter_delta": round(-delta, 1),
            })
    macro_matchups.sort(key=lambda r: -r["counter_delta"])

    # 5. 微观直接击杀对位榜（Duel Matrix）
    micro_duels: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for (a, b), kab in duel_k.items():
        pair = (min(a, b), max(a, b))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        k1 = duel_k.get(pair, 0)
        k2 = duel_k.get((pair[1], pair[0]), 0)
        tot = k1 + k2
        if tot < min_duels:
            continue
        dv1 = duel_dv.get(pair, 0.0)
        dv2 = duel_dv.get((pair[1], pair[0]), 0.0)
        if k1 >= k2:
            dom, sub_h, kd_w, kd_l, net_dv = pair[0], pair[1], k1, k2, dv1 - dv2
        else:
            dom, sub_h, kd_w, kd_l, net_dv = pair[1], pair[0], k2, k1, dv2 - dv1
        eb_duel = eb_rate(kd_w, tot, prior=0.5, strength=4.0)
        micro_duels.append({
            "killer_hero": dom,
            "victim_hero": sub_h,
            "kills_for": kd_w,
            "kills_against": kd_l,
            "total_duels": tot,
            "duel_wr": round(100.0 * kd_w / tot, 1),
            "eb_duel_wr": round(eb_duel * 100.0, 1),
            "net_dv": round(net_dv, 1),
        })
    micro_duels.sort(key=lambda r: -r["eb_duel_wr"])

    # 6. 双英雄协同榜（Synergy Lift）
    synergies: list[dict[str, Any]] = []
    for (a, b), (w, n) in synergy_wl.items():
        if n < min_pair_games:
            continue
        p_ab = eb_rate(w, n, prior=0.5, strength=4.0)
        pa = hero_eb_map.get(a, 0.5)
        pb = hero_eb_map.get(b, 0.5)
        exp_ab = sigmoid(logit(pa) + logit(pb))
        lift = (p_ab - exp_ab) * 100.0
        synergies.append({
            "hero_a": a, "hero_b": b,
            "games": int(n),
            "raw_wr": round(100.0 * w / n, 1),
            "eb_wr": round(p_ab * 100.0, 1),
            "expected_wr": round(exp_ab * 100.0, 1),
            "synergy_lift": round(lift, 1),
        })
    synergies.sort(key=lambda r: -r["synergy_lift"])

    # 7. 阵容职责结构榜
    compositions: list[dict[str, Any]] = []
    for sig, (w, n, ns) in comp_stats.items():
        if n < 3:
            continue
        compositions.append({
            "signature": sig,
            "games": int(n),
            "raw_wr": round(100.0 * w / n, 1),
            "eb_wr": round(eb_rate(w, n, 0.5, 6.0) * 100.0, 1),
            "avg_net_score": round(ns / n, 1),
        })
    compositions.sort(key=lambda r: (-r["games"], -r["eb_wr"]))

    # 8. 单英雄最佳拍档 / 天敌 / 适配阵容速查字典
    hero_profiles: dict[str, dict[str, Any]] = {}
    for r in raw_rows:
        hn = r["hero"]
        # 最佳拍档
        my_syn = [s for s in synergies if s["hero_a"] == hn or s["hero_b"] == hn]
        best_partners = [
            (s["hero_b"] if s["hero_a"] == hn else s["hero_a"], s["synergy_lift"], s["games"])
            for s in my_syn[:3]
        ]
        # 天敌（对我克制最狠）& 猎物（我最克制）
        counters_against = [
            (m["winner_hero"], m["counter_delta"], m["games"])
            for m in macro_matchups if m["loser_hero"] == hn
        ][:3]
        preys = [
            (m["loser_hero"], m["counter_delta"], m["games"])
            for m in macro_matchups if m["winner_hero"] == hn
        ][:3]
        # 阵容适配标签
        fit_tags = []
        for tag, (w, n) in hero_subrole_fit[hn].items():
            if n >= 3:
                fit_tags.append((tag, round(100.0 * w / n, 1), int(n)))
        fit_tags.sort(key=lambda x: -x[1])
        hero_profiles[hn] = {
            "best_partners": best_partners,
            "counters_against": counters_against,
            "preys": preys,
            "comp_fit": fit_tags,
        }

    return {
        "rapm_meta": {"r2": rapm["r2"], "intercept_pts": rapm["intercept_pts"], "n_matches": rapm["n_matches"]},
        "heroes": raw_rows,
        "macro_matchups": macro_matchups,
        "micro_duels": micro_duels,
        "synergies": synergies,
        "compositions": compositions,
        "hero_profiles": hero_profiles,
    }


def render_hero_markdown(
    result: dict[str, Any],
    min_games: int = 5,
    hero_filter: str | None = None,
    top_n: int = 25,
) -> str:
    rm = result["rapm_meta"]
    out: list[str] = []
    out.append("# NGOW 英雄数学建模报告（绝对强度 / 相对强度 / 对位 / 适配阵容）\n")
    out.append(
        f"- **联合去混淆模型（Hero + Player Joint RAPM）**：样本 `{rm['n_matches']}` 场 5v5 ｜ "
        f"拟合度 $R^2 = {rm['r2']:.4f}$ ｜ 队1截距偏置 `{rm['intercept_pts']:+.1f}` 分\n"
        f"- **阅读说明**：`RAPM(分)` 为剥离操作者（真人/具体AI）与队友对手后的纯英雄每局净分贡献；"
        f"`非镜像WR` 剔除双方同选该英雄的 50% 锁死局；`VORP` 为相对同子职责中位英雄的替换价值；"
        f"`绝对指数 / 相对指数` 均以 `50.0` 为基线。\n"
    )

    heroes = [
        h for h in result["heroes"]
        if h["games"] >= min_games and (not hero_filter or hero_filter in h["hero"])
    ]
    out.append(f"## 1. 英雄绝对强度与相对强度榜（至少 {min_games} 场，按绝对强度指数排序）")
    if heroes:
        out.append(
            md_table(
                [
                    "英雄", "子职责", "档", "场数", "真人%",
                    "去混淆RAPM(±SE)", "VORP", "原始/EB胜率", "非镜像WR(n)",
                    "绝对指数", "相对指数", "K/D", "每10分产出", "推进转化"
                ],
                [
                    [
                        h["hero"], h["subrole"], h["tier"], h["games"], f"{h['human_pct']}%",
                        f"{h['rapm_pts']:+.1f} (±{h['rapm_se']:.0f})",
                        f"{h['vorp_pts']:+.1f}",
                        f"{h['raw_wr']}% / {h['eb_wr']}%",
                        f"{h['nm_wr']}% ({h['nm_games']})",
                        f"{h['abs_power_index']:.1f}",
                        f"{h['rel_power_index']:.1f}",
                        f"{h['kd']:.2f}",
                        f"{h['output_per_10m']:.0f}",
                        f"{h['contrib_ratio']:.2f}",
                    ]
                    for h in heroes[:top_n]
                ],
                right_cols={3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13},
            )
        )
    else:
        out.append("_无满足筛选条件的英雄。_")

    # 同子职责相对强度分组 Top
    out.append("\n## 2. 五大子职责内相对强度排行（去混淆 VORP）")
    by_sub: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for h in heroes:
        by_sub[h["subrole"]].append(h)
    sub_rows = []
    for sub in ["重装", "长枪", "自由人", "增伤辅", "保护辅"]:
        grp = sorted(by_sub.get(sub, []), key=lambda x: -x["rel_power_index"])
        if not grp:
            continue
        top_s = " > ".join(f"{x['hero']}({x['rel_power_index']:.0f}/{x['rapm_pts']:+.0f}分)" for x in grp[:5])
        sub_rows.append([sub, len(grp), top_s])
    if sub_rows:
        out.append(md_table(["子职责", "样本英雄数", "相对强度排序（相对指数 / 去混淆RAPM）"], sub_rows, right_cols={1}))

    # 宏观对位克制榜
    mm = [
        m for m in result["macro_matchups"]
        if not hero_filter or hero_filter in m["winner_hero"] or hero_filter in m["loser_hero"]
    ]
    out.append("\n## 3. 宏观胜负对位克制榜（Counter Delta，扣除基准胜率差）")
    if mm:
        out.append(
            md_table(
                ["优势方", "被克制方", "非镜像交手", "原始胜率", "EB平滑胜率", "纯克制增益(Δ)"],
                [
                    [m["winner_hero"], m["loser_hero"], m["games"], f"{m['raw_wr']}%", f"{m['eb_wr']}%", f"{m['counter_delta']:+.1f}%"]
                    for m in mm[:15]
                ],
                right_cols={2, 3, 4, 5},
            )
        )
    else:
        out.append("_暂无满足样本量的宏观对位。_")

    # 微观击杀对位榜
    md_list = [
        m for m in result["micro_duels"]
        if not hero_filter or hero_filter in m["killer_hero"] or hero_filter in m["victim_hero"]
    ]
    out.append("\n## 4. 微观直接击杀对位榜（事件流 1v1 压制）")
    if md_list:
        out.append(
            md_table(
                ["压制方", "被压制方", "击杀:被杀", "单挑胜率", "EB单挑胜率", "杠杆净差(ΔV)"],
                [
                    [
                        m["killer_hero"], m["victim_hero"],
                        f"{m['kills_for']}:{m['kills_against']}",
                        f"{m['duel_wr']}%", f"{m['eb_duel_wr']}%", f"{m['net_dv']:+.1f}",
                    ]
                    for m in md_list[:15]
                ],
                right_cols={2, 3, 4, 5},
            )
        )
    else:
        out.append("_暂无满足样本量的微观击杀对位。_")

    # 双英雄协同榜
    syns = [
        s for s in result["synergies"]
        if not hero_filter or hero_filter in s["hero_a"] or hero_filter in s["hero_b"]
    ]
    out.append("\n## 5. 双英雄适配与反协同榜（Synergy Lift）")
    if syns:
        show_syn = syns[:10] + (syns[-5:] if len(syns) > 15 else [])
        out.append(
            md_table(
                ["英雄 A", "英雄 B", "同队场数", "原始胜率", "EB胜率", "独立预期", "协同增益(Lift)"],
                [
                    [
                        s["hero_a"], s["hero_b"], s["games"],
                        f"{s['raw_wr']}%", f"{s['eb_wr']}%", f"{s['expected_wr']}%", f"{s['synergy_lift']:+.1f}%",
                    ]
                    for s in show_syn
                ],
                right_cols={2, 3, 4, 5, 6},
            )
        )

    # 阵容结构榜
    out.append("\n## 6. 阵容职责结构表现榜（5人子职责配比）")
    if result["compositions"]:
        out.append(
            md_table(
                ["阵容结构签名", "出场数", "原始胜率", "EB胜率", "场均净胜分"],
                [
                    [c["signature"], c["games"], f"{c['raw_wr']}%", f"{c['eb_wr']}%", f"{c['avg_net_score']:+.1f}"]
                    for c in result["compositions"][:12]
                ],
                right_cols={1, 2, 3, 4},
            )
        )

    # 如果指定了单英雄，展开该英雄的专属对位/拍档/阵容适配卡片
    if hero_filter and heroes:
        out.append("\n## 7. 指定英雄深度适配卡片")
        for h in heroes[:5]:
            hn = h["hero"]
            prof = result["hero_profiles"].get(hn, {})
            bp = "、".join(f"{x[0]}({x[1]:+.1f}%, {x[2]}场)" for x in prof.get("best_partners", [])) or "-"
            ca = "、".join(f"{x[0]}(被克{x[1]:.1f}%, {x[2]}场)" for x in prof.get("counters_against", [])) or "-"
            pr = "、".join(f"{x[0]}(克制{x[1]:.1f}%, {x[2]}场)" for x in prof.get("preys", [])) or "-"
            cf = "、".join(f"{x[0]}({x[1]}%/{x[2]}场)" for x in prof.get("comp_fit", [])) or "-"
            out.append(
                f"- **{hn}**（{h['subrole']}｜{h['tier']}档｜去混淆 RAPM `{h['rapm_pts']:+.1f}` 分｜VORP `{h['vorp_pts']:+.1f}`）：\n"
                f"  - 最佳拍档：{bp}\n"
                f"  - 最怕天敌：{ca} ｜ 最爱猎物：{pr}\n"
                f"  - 阵容形态适配：{cf}"
            )

    return "\n".join(out) + "\n"
