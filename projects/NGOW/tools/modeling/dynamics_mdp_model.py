#!/usr/bin/env python3
"""NGOW 动力学与最优决策模型：
1. 双向自激霍克斯过程（Bivariate Hawkes Process）：
   - 精确 EM/MLE 拟合全服击杀滚雪球分支比 ρ_snow、反打激发比 ρ_trade 与动量半衰期 τ_1/2
   - 拟合各英雄的滚雪球/止血反打倾向，以及大招开启后 0-3s / 3-6s / 6-10s / 10-15s 逐段脉冲响应曲线
2. 大招经济学马尔可夫决策过程（Ult-Economy MDP）：
   - 重建每波团战前的双方大招库存，估计状态转移矩阵 P(s'|s,a) 与单团净分回报 R(s,a)
   - 用贝尔曼值迭代（Bellman Value Iteration）求解多波次远期最优策略 π*(s) ∈ {省大干拉, 交1大, 交2+大}
   - 显式量化“省大留给下波团”的期权价值（Option Value）
"""

from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from typing import Any

from common import md_table, mean_safe, pct
from fight_model import MatchAnalysis


# ==============================================================================
# 1. 双向自激霍克斯过程（Bivariate Hawkes Process EM/MLE）
# ==============================================================================

def _prepare_kill_streams(fight_analyses: list[MatchAnalysis]) -> list[tuple[float, list[tuple[float, int]]]]:
    """提取每场正式对局的 (有效时长, [(jittered_t, team 1/2), ...]) 序列。"""
    streams: list[tuple[float, list[tuple[float, int]]]] = []
    for ma in fight_analyses:
        T = float(max(1, ma.duration - ma.start_sec))
        by_sec: dict[int, list[int]] = defaultdict(list)
        for ev in ma.events:
            if ev.etype == "kill" and ev.team in (1, 2):
                by_sec[ev.sec - ma.start_sec].append(ev.team)
        pts: list[tuple[float, int]] = []
        for s in sorted(by_sec.keys()):
            tms = by_sec[s]
            m = len(tms)
            for k, tm in enumerate(tms):
                # 同秒内多杀均匀微抖动，避免 Δt=0 奇点
                pts.append((float(s) + (k + 0.5) / m, tm))
        if pts:
            streams.append((T, pts))
    return streams


def _fit_hawkes_for_beta(
    streams: list[tuple[float, list[tuple[float, int]]]],
    beta: float,
    n_iter: int = 25,
) -> tuple[float, float, float, float]:
    """给定衰减率 β，用精确 O(N) Hawkes EM 迭代求 (mu, alpha_same, alpha_opp, loglik)。"""
    tot_T = sum(T for T, _ in streams)
    tot_N = sum(len(pts) for _, pts in streams)
    if tot_T <= 0 or tot_N == 0:
        return 0.0, 0.0, 0.0, -1e18

    # 预计算每场每事件后的积分系数 (1 - exp(-beta*(T - t_j))) 与递归累加器 R_same / R_opp
    comp_int = sum(1.0 - math.exp(-beta * max(0.0, T - t)) for T, pts in streams for t, _ in pts)
    r_same_list: list[list[float]] = []
    r_opp_list: list[list[float]] = []
    for _T, pts in streams:
        rs = [0.0] * len(pts)
        ro = [0.0] * len(pts)
        a1 = 0.0
        a2 = 0.0
        prev_t = 0.0
        for i, (t, tm) in enumerate(pts):
            dec = math.exp(-beta * (t - prev_t))
            a1 *= dec
            a2 *= dec
            if tm == 1:
                rs[i] = a1
                ro[i] = a2
                a1 += 1.0
            else:
                rs[i] = a2
                ro[i] = a1
                a2 += 1.0
            prev_t = t
        r_same_list.append(rs)
        r_opp_list.append(ro)

    # 初始化
    mu = 0.4 * tot_N / (2.0 * tot_T)
    a_same = 0.35 * beta
    a_opp = 0.25 * beta

    for _ in range(n_iter):
        sum_bg = 0.0
        sum_same = 0.0
        sum_opp = 0.0
        for (_T, pts), rs, ro in zip(streams, r_same_list, r_opp_list):
            for i in range(len(pts)):
                lam = mu + a_same * rs[i] + a_opp * ro[i]
                if lam <= 1e-12:
                    continue
                sum_bg += mu / lam
                sum_same += (a_same * rs[i]) / lam
                sum_opp += (a_opp * ro[i]) / lam
        mu = max(1e-6, sum_bg / (2.0 * tot_T))
        a_same = max(1e-6, beta * sum_same / max(1e-6, comp_int))
        a_opp = max(1e-6, beta * sum_opp / max(1e-6, comp_int))

    # 计算精确对数似然
    ll = 0.0
    for (_T, pts), rs, ro in zip(streams, r_same_list, r_opp_list):
        for i in range(len(pts)):
            lam = mu + a_same * rs[i] + a_opp * ro[i]
            ll += math.log(max(1e-12, lam))
    ll -= 2.0 * mu * tot_T + ((a_same + a_opp) / beta) * comp_int
    return mu, a_same, a_opp, ll


def fit_hawkes_and_impulses(fight_analyses: list[MatchAnalysis], min_ults: int = 12) -> dict[str, Any]:
    """拟合全局双向霍克斯过程 + 英雄滚雪球/止血倾向 + 大招逐段脉冲响应曲线。"""
    streams = _prepare_kill_streams(fight_analyses)
    # 网格搜索最优衰减率 β（半衰期约 1.2s ~ 14s）
    best = None
    for b_int in range(5, 62, 3):
        beta = b_int / 100.0
        mu, a_s, a_o, ll = _fit_hawkes_for_beta(streams, beta, n_iter=25)
        if best is None or ll > best[4]:
            best = (beta, mu, a_s, a_o, ll)

    beta, mu, a_same, a_opp, ll = best if best else (0.2, 0.05, 0.05, 0.03, 0.0)
    rho_snow = a_same / beta if beta > 0 else 0.0
    rho_trade = a_opp / beta if beta > 0 else 0.0
    rho_tot = rho_snow + rho_trade
    half_life = math.log(2.0) / beta if beta > 0 else 0.0

    # 对照同样本纯泊松基线对数似然（验证霍克斯显著优于无记忆泊松）
    tot_T = sum(T for T, _ in streams)
    tot_N = sum(len(pts) for _, pts in streams)
    lam0 = tot_N / max(1.0, 2.0 * tot_T)
    ll_poisson = tot_N * math.log(max(1e-12, lam0)) - tot_N
    ll_gain = ll - ll_poisson

    # 英雄维度：击杀后 6s 内的本队滚雪球连杀 vs 被敌方反杀，以及大招 0-3/3-6/6-10/10-15s 脉冲响应
    h_kill_snow: dict[str, list[int]] = defaultdict(list)
    h_kill_trade: dict[str, list[int]] = defaultdict(list)  # 在队友刚死 4s 内打出的反打止血杀占比
    h_k_total: Counter[str] = Counter()
    h_k_revenge: Counter[str] = Counter()

    ult_bins = [(0, 3), (3, 6), (6, 10), (10, 15)]
    h_ult_imp: dict[str, list[list[int]]] = defaultdict(lambda: [[], [], [], []])

    for ma in fight_analyses:
        ks = [e for e in ma.events if e.etype == "kill" and e.team in (1, 2)]
        us = [e for e in ma.events if e.etype == "ult" and e.team in (1, 2)]

        for idx, k in enumerate(ks):
            kh = k.actor_hero
            if not kh:
                continue
            h_k_total[kh] += 1
            # 队友刚在 4s 内阵亡后打出的反打止血杀
            revenge = any(
                (0 <= k.sec - ks[j].sec <= 4 and ks[j].team != k.team)
                for j in range(max(0, idx - 6), idx)
            )
            if revenge:
                h_k_revenge[kh] += 1
            # 击杀后 6s 内激发的队友后续净击杀（不含自己此次击杀）
            fwd_same = 0
            fwd_opp = 0
            for j in range(idx + 1, len(ks)):
                dt = ks[j].sec - k.sec
                if dt > 6:
                    break
                if ks[j].team == k.team:
                    fwd_same += 1
                else:
                    fwd_opp += 1
            h_kill_snow[kh].append(fwd_same)
            h_kill_trade[kh].append(fwd_opp)

        for u in us:
            uh = u.actor_hero
            if not uh:
                continue
            vals = [0, 0, 0, 0]
            for k in ks:
                dt = k.sec - u.sec
                if dt < 0:
                    continue
                if dt >= 15:
                    break
                sgn = 1 if k.team == u.team else -1
                for bi, (lo, hi) in enumerate(ult_bins):
                    if lo <= dt < hi:
                        vals[bi] += sgn
                        break
            for bi in range(4):
                h_ult_imp[uh][bi].append(vals[bi])

    hero_momentum = []
    for hn, nk in h_k_total.items():
        if nk < 40:
            continue
        hero_momentum.append({
            "hero": hn,
            "kills": nk,
            "fwd6_same": mean_safe(h_kill_snow[hn], 2),
            "fwd6_opp": mean_safe(h_kill_trade[hn], 2),
            "fwd6_net": round(mean_safe(h_kill_snow[hn], 3) - mean_safe(h_kill_trade[hn], 3), 2),
            "revenge_pct": pct(h_k_revenge[hn], nk),
        })
    hero_momentum.sort(key=lambda r: -r["fwd6_net"])

    ult_profiles = []
    shape_labels = ["瞬爆尖峰(0-3s)", "中段压制(3-6s)", "长效续航(6-10s)", "延迟收割(10-15s)"]
    for hn, bins_list in h_ult_imp.items():
        n_u = len(bins_list[0])
        if n_u < min_ults:
            continue
        means = [mean_safe(bins_list[bi], 2) for bi in range(4)]
        # 按每秒净击杀率判断真实峰值窗（因 0-3s 为 3s、6-10s 为 4s、10-15s 为 5s）
        widths = [3.0, 3.0, 4.0, 5.0]
        rates = [m / w for m, w in zip(means, widths)]
        peak_i = max(range(4), key=lambda i: rates[i])
        shape = shape_labels[peak_i] if max(means) > 0.05 else "防守/止损型"
        ult_profiles.append({
            "hero": hn,
            "ults": n_u,
            "b0_3": means[0],
            "b3_6": means[1],
            "b6_10": means[2],
            "b10_15": means[3],
            "tot_15s": round(sum(means), 2),
            "shape": shape,
        })
    ult_profiles.sort(key=lambda r: -r["tot_15s"])

    return {
        "global": {
            "n_matches": len(streams),
            "n_kills": tot_N,
            "beta": round(beta, 3),
            "half_life_sec": round(half_life, 2),
            "mu_per_team_sec": round(mu, 4),
            "base_kills_per_min": round(2.0 * mu * 60.0, 2),
            "rho_snowball": round(rho_snow, 3),
            "rho_trade": round(rho_trade, 3),
            "rho_total": round(rho_tot, 3),
            "snow_to_trade_ratio": round(rho_snow / max(1e-6, rho_trade), 2),
            "ll_gain_over_poisson": round(ll_gain, 1),
        },
        "hero_momentum": hero_momentum[:15],
        "ult_impulse": ult_profiles,
    }


# ==============================================================================
# 2. 大招经济学马尔可夫决策过程（Ult-Economy MDP & Value Iteration）
# ==============================================================================

def _reconstruct_ult_bank_timeline(ma: MatchAnalysis) -> list[tuple[int, int]]:
    """按 C/U 事件重建每秒双方大招就绪数 (u1_ready, u2_ready)。"""
    ready: dict[str, bool] = defaultdict(bool)
    evs_by_sec: dict[int, list[Any]] = defaultdict(list)
    for ev in ma.events:
        if ev.etype in ("ult_charged", "ult"):
            evs_by_sec[ev.sec].append(ev)

    timeline: list[tuple[int, int]] = []
    for s in range(0, ma.duration + 1):
        u1 = sum(1 for pn, pm in ma.players.items() if pm["team"] == 1 and ready[pn])
        u2 = sum(1 for pn, pm in ma.players.items() if pm["team"] == 2 and ready[pn])
        timeline.append((u1, u2))
        for ev in evs_by_sec.get(s, []):
            if ev.actor:
                if ev.etype == "ult_charged":
                    ready[ev.actor] = True
                elif ev.etype == "ult":
                    ready[ev.actor] = False
    return timeline


def solve_ult_economy_mdp(
    fight_analyses: list[MatchAnalysis],
    gamma: float = 0.80,
    min_sa_samples: int = 8,
) -> dict[str, Any]:
    """构建 9 状态 × 3 动作的大招经济学 MDP，用贝尔曼值迭代求解最优交大策略。

    状态 s = (man_bucket, bank_bucket):
      - man_bucket  ∈ {"人数劣势", "人数均势", "人数领先"}
      - bank_bucket ∈ {"大招劣势", "大招均势", "大招领先"}
    动作 a ∈ {0: "省大干拉(0大)", 1: "单大接团(1大)", 2: "多大强压(2+大)"}
    单步回报 R(s, a) = 本波团战归因净得分（分）
    """
    MAN_STATES = ["人数劣势", "人数均势", "人数领先"]
    BANK_STATES = ["大招劣势", "大招均势", "大招领先"]
    ACTIONS = [0, 1, 2]
    ACTION_NAMES = {0: "省大干拉(0大)", 1: "单大接团(1大)", 2: "多大强压(2+大)"}

    def _encode_state(man_diff: int, bank_diff: int) -> tuple[str, str]:
        mb = "人数劣势" if man_diff <= -1 else ("人数领先" if man_diff >= 1 else "人数均势")
        bb = "大招劣势" if bank_diff <= -1 else ("大招领先" if bank_diff >= 1 else "大招均势")
        return (mb, bb)

    # 收集全部 (s, a, r, s_next, win) 转移样本（双边对称视角）
    rewards: dict[tuple[tuple[str, str], int], list[float]] = defaultdict(list)
    wins: dict[tuple[tuple[str, str], int], list[float]] = defaultdict(list)
    trans_counts: dict[tuple[tuple[str, str], int], Counter[tuple[str, str] | None]] = defaultdict(Counter)

    for ma in fight_analyses:
        if len(ma.fights) < 2:
            continue
        bank_tl = _reconstruct_ult_bank_timeline(ma)
        for i, f in enumerate(ma.fights):
            u1_pre, u2_pre = bank_tl[min(f.start_sec, ma.duration)]
            nxt = ma.fights[i + 1] if (i + 1 < len(ma.fights)) else None
            u1_nxt, u2_nxt = bank_tl[min(nxt.start_sec, ma.duration)] if nxt else (0, 0)

            for tm in (1, 2):
                md = (f.pre_alive1 - f.pre_alive2) if tm == 1 else (f.pre_alive2 - f.pre_alive1)
                bd = (u1_pre - u2_pre) if tm == 1 else (u2_pre - u1_pre)
                s = _encode_state(md, bd)
                own_u = f.t1_ults if tm == 1 else f.t2_ults
                a = 0 if own_u == 0 else (1 if own_u == 1 else 2)
                r = f.net_score_gain if tm == 1 else -f.net_score_gain
                w = 1.0 if f.winner_composite == tm else (0.5 if f.winner_composite == 0 else 0.0)

                if nxt is not None:
                    md_n = (nxt.pre_alive1 - nxt.pre_alive2) if tm == 1 else (nxt.pre_alive2 - nxt.pre_alive1)
                    bd_n = (u1_nxt - u2_nxt) if tm == 1 else (u2_nxt - u1_nxt)
                    s_next: tuple[str, str] | None = _encode_state(md_n, bd_n)
                else:
                    s_next = None

                rewards[(s, a)].append(r)
                wins[(s, a)].append(w)
                trans_counts[(s, a)][s_next] += 1

    all_states = [(m, b) for m in MAN_STATES for b in BANK_STATES]

    # 贝尔曼值迭代（Bellman Value Iteration）
    V: dict[tuple[str, str], float] = {s: 0.0 for s in all_states}
    for _ in range(120):
        new_V: dict[tuple[str, str], float] = {}
        max_delta = 0.0
        for s in all_states:
            q_vals = []
            for a in ACTIONS:
                rs = rewards[(s, a)]
                if len(rs) < min_sa_samples:
                    continue
                imm = statistics.mean(rs)
                tc = trans_counts[(s, a)]
                tot = sum(tc.values())
                exp_next = sum((cnt / tot) * (V[sn] if sn is not None else 0.0) for sn, cnt in tc.items())
                q_vals.append(imm + gamma * exp_next)
            v_best = max(q_vals) if q_vals else 0.0
            new_V[s] = v_best
            max_delta = max(max_delta, abs(v_best - V[s]))
        V = new_V
        if max_delta < 1e-5:
            break

    # 提取策略表与省大期权价值
    policy_rows = []
    for s in all_states:
        q_map: dict[int, float | None] = {}
        r_map: dict[int, float | None] = {}
        wr_map: dict[int, float | None] = {}
        n_map: dict[int, int] = {}
        fut_map: dict[int, float | None] = {}
        for a in ACTIONS:
            rs = rewards[(s, a)]
            n_map[a] = len(rs)
            if len(rs) < min_sa_samples:
                q_map[a] = r_map[a] = wr_map[a] = fut_map[a] = None
                continue
            imm = statistics.mean(rs)
            tc = trans_counts[(s, a)]
            tot = sum(tc.values())
            exp_next = sum((cnt / tot) * (V[sn] if sn is not None else 0.0) for sn, cnt in tc.items())
            r_map[a] = round(imm, 1)
            fut_map[a] = round(gamma * exp_next, 1)
            q_map[a] = round(imm + gamma * exp_next, 1)
            wr_map[a] = round(100.0 * statistics.mean(wins[(s, a)]), 1)

        valid_a = [a for a in ACTIONS if q_map[a] is not None]
        best_a = max(valid_a, key=lambda a: q_map[a] or -1e9) if valid_a else 0
        myopic_a = max(valid_a, key=lambda a: r_map[a] or -1e9) if valid_a else 0
        # 省大远期期权差 = 省大的未来价值 - 交2+大的未来价值
        save_opt = (
            round((fut_map[0] or 0.0) - (fut_map[2] or 0.0), 1)
            if (fut_map[0] is not None and fut_map[2] is not None)
            else None
        )
        policy_rows.append({
            "man_state": s[0],
            "bank_state": s[1],
            "v_star": round(V[s], 1),
            "best_action": ACTION_NAMES[best_a],
            "myopic_action": ACTION_NAMES[myopic_a],
            "policy_differs_from_myopic": best_a != myopic_a,
            "save_option_pts": save_opt,
            "q": q_map,
            "r_imm": r_map,
            "fut": fut_map,
            "wr": wr_map,
            "n": n_map,
        })

    return {
        "gamma": gamma,
        "total_transitions": sum(len(v) for v in rewards.values()),
        "policy": policy_rows,
    }


def analyze_dynamics_and_mdp(fight_analyses: list[MatchAnalysis]) -> dict[str, Any]:
    return {
        "hawkes": fit_hawkes_and_impulses(fight_analyses),
        "mdp": solve_ult_economy_mdp(fight_analyses),
    }


def render_dynamics_mdp_markdown(res: dict[str, Any]) -> str:
    out: list[str] = []
    hk = res["hawkes"]
    g = hk["global"]
    out.append("# NGOW 动力学与最优决策建模报告（霍克斯滚雪球过程 / 大招经济学 MDP）\n")

    out.append("## 1. 双向自激霍克斯过程（Bivariate Hawkes Process — 滚雪球动力学）")
    out.append(
        md_table(
            ["动力学参数", "拟合值", "物理解读"],
            [
                ["滚雪球分支比 ρ_snow (同队激发)", f"{g['rho_snowball']:.3f}", "每次击杀平均直接诱发的本队后续连杀数"],
                ["反打止血分支比 ρ_trade (敌队激发)", f"{g['rho_trade']:.3f}", "每次击杀平均诱发的敌方反杀/互换数"],
                ["雪球 / 反打不对称倍率", f"{g['snow_to_trade_ratio']:.2f}x", ">1 表示进攻滚雪球显著强于防守反打"],
                ["总内生激发占比 ρ_total", f"{g['rho_total']*100:.1f}%", "全对局击杀中由先前击杀链式触发的比例"],
                ["动量衰减半衰期 τ_1/2", f"{g['half_life_sec']:.2f} s", f"衰减率 β={g['beta']}，单杀滚雪球势能衰减一半所需时间"],
                ["自然开火基线率 (双队合计)", f"{g['base_kills_per_min']:.2f} 杀/分", "完全无先前击杀激发时的自发击杀速度"],
                ["相对无记忆泊松模型对数似然增益", f"+{g['ll_gain_over_poisson']:.1f}", "越大说明击杀的时间丛聚与滚雪球效应越显著"],
            ],
            right_cols={1},
        )
    )

    out.append("\n### 1.1 英雄击杀后 6 秒滚雪球与反打止血画像（至少 40 杀）")
    if hk["hero_momentum"]:
        out.append(
            md_table(
                ["英雄", "击杀数", "杀后6s队友连杀", "杀后6s敌方反杀", "杀后6s净雪球", "4s内反打止血杀%"],
                [
                    [r["hero"], r["kills"], f"{r['fwd6_same']:.2f}", f"{r['fwd6_opp']:.2f}", f"{r['fwd6_net']:+.2f}", f"{r['revenge_pct']}%"]
                    for r in hk["hero_momentum"]
                ],
                right_cols={1, 2, 3, 4, 5},
            )
        )

    out.append("\n### 1.2 英雄大招逐段脉冲响应曲线（开大后 0-3s / 3-6s / 6-10s / 10-15s 全队净杀）")
    if hk["ult_impulse"]:
        out.append(
            md_table(
                ["英雄", "大招数", "0-3s", "3-6s", "6-10s", "10-15s", "15s总净杀", "脉冲形态分类"],
                [
                    [
                        r["hero"], r["ults"], f"{r['b0_3']:+.2f}", f"{r['b3_6']:+.2f}",
                        f"{r['b6_10']:+.2f}", f"{r['b10_15']:+.2f}", f"{r['tot_15s']:+.2f}", r["shape"],
                    ]
                    for r in hk["ult_impulse"]
                ],
                right_cols={1, 2, 3, 4, 5, 6},
            )
        )

    mdp = res["mdp"]
    out.append(f"\n## 2. 大招经济学马尔可夫决策过程（Ult-Economy MDP，折扣因子 γ = {mdp['gamma']}）")
    out.append(
        f"- **状态-动作转移样本**：`{mdp['total_transitions']}` 条团战波次转移\n"
        f"- **解读**：`Q*(s, a) = 本团即时净分 R + γ·下波期望价值`；`省大期权值` = 省大(0大)与强压(2+大)在**未来波次价值**上的差额（正值说明留大给下一波有明确储备价值）。\n"
    )

    def _fmt_qa(row: dict[str, Any], a: int) -> str:
        if row["q"][a] is None:
            return f"- (n={row['n'][a]})"
        return f"Q={row['q'][a]:+.1f} / R={row['r_imm'][a]:+.1f} ({row['wr'][a]}%, n={row['n'][a]})"

    out.append(
        md_table(
            ["兵力态势", "大招库存", "省大干拉 (0大)", "单大接团 (1大)", "多大强压 (2+大)", "省大未来期权", "MDP最优策略"],
            [
                [
                    r["man_state"], r["bank_state"],
                    _fmt_qa(r, 0), _fmt_qa(r, 1), _fmt_qa(r, 2),
                    f"{r['save_option_pts']:+.1f}分" if r["save_option_pts"] is not None else "-",
                    r["best_action"] + (" ★(与短视不同)" if r["policy_differs_from_myopic"] else ""),
                ]
                for r in mdp["policy"]
            ],
            right_cols={5},
        )
    )
    return "\n".join(out) + "\n"
