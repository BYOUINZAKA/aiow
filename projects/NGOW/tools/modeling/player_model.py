#!/usr/bin/env python3
"""NGOW 玩家数学建模引擎：去混淆玩家水平、动态团队 Elo、六维风格画像与英雄池适配。

核心模型：
1. 去混淆玩家实力（Joint RAPM Skill）：控制所选英雄、队友与对手后的纯玩家每局净分贡献（±SE）。
2. 动态团队 Elo（MOV-Weighted 5v5 Team Elo）：按时间顺序逐局更新，记录当前分、峰值分与近 15 场趋势。
3. 六维风格向量（Z-Score 雷达）与自动风格原型打标：
   - 侵略破局 / 前压推进 / 大招节奏 / 抗压生存 / 团队赋能 / 操作精准
4. 玩家-英雄适配度（Hero Pool Fit）：对比玩家使用某英雄的胜率与该英雄全服基准，识别本命与短板。
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from typing import Any

from common import eb_rate, md_table, mean_safe, pct
from hero_model import fit_joint_rapm


def _compute_team_elo(
    matches: list[tuple[str, dict[str, Any]]],
    base_elo: float = 1500.0,
    k_human: float = 26.0,
    k_ai: float = 20.0,
) -> dict[str, dict[str, Any]]:
    """按对局时间顺序计算 5v5 团队均分 Elo（带分差倍率缩放）。"""
    elo: dict[str, float] = defaultdict(lambda: base_elo)
    peak: dict[str, float] = defaultdict(lambda: base_elo)
    history: dict[str, list[float]] = defaultdict(list)

    for _name, d in matches:
        s1 = float((d.get("score") or {}).get("team1", 0))
        s2 = float((d.get("score") or {}).get("team2", 0))
        players = d.get("players") or []
        t1 = [p for p in players if int(p.get("team", 0)) == 1]
        t2 = [p for p in players if int(p.get("team", 0)) == 2]
        if len(t1) != 5 or len(t2) != 5:
            continue

        r1 = sum(elo[p["name"]] for p in t1) / 5.0
        r2 = sum(elo[p["name"]] for p in t2) / 5.0
        exp1 = 1.0 / (1.0 + 10.0 ** ((r2 - r1) / 400.0))
        act1 = 1.0 if s1 > s2 else (0.0 if s2 > s1 else 0.5)
        # 分差倍率（1000:200 碾压局权重高于 1000:960 险胜局）
        mov_mult = math.log(1.0 + abs(s1 - s2) / 250.0) * 0.75 + 0.55

        for p in t1:
            pn = p["name"]
            k = k_ai if p.get("is_ai") else k_human
            elo[pn] += k * mov_mult * (act1 - exp1)
            peak[pn] = max(peak[pn], elo[pn])
            history[pn].append(elo[pn])
        for p in t2:
            pn = p["name"]
            k = k_ai if p.get("is_ai") else k_human
            elo[pn] += k * mov_mult * ((1.0 - act1) - (1.0 - exp1))
            peak[pn] = max(peak[pn], elo[pn])
            history[pn].append(elo[pn])

    out: dict[str, dict[str, Any]] = {}
    for pn, hist in history.items():
        cur = hist[-1]
        prev15 = hist[-16] if len(hist) >= 16 else hist[0]
        out[pn] = {
            "elo": round(cur, 1),
            "elo_peak": round(peak[pn], 1),
            "elo_trend15": round(cur - prev15, 1),
        }
    return out


def _classify_style(z: dict[str, float]) -> str:
    """根据 6 维标准化风格向量给出直觉化的玩家风格标签。"""
    ranked = sorted(z.items(), key=lambda kv: -kv[1])
    top_k, top_v = ranked[0]
    sec_k, sec_v = ranked[1]

    if z["aggression"] >= 0.7 and z["survival"] <= -0.5:
        return "高风险破局莽夫"
    if z["aggression"] >= 0.6 and z["mechanics"] >= 0.5:
        return "锋刃破局大核"
    if z["ult_tempo"] >= 0.7 and z["utility"] >= 0.3:
        return "大招运营指挥官"
    if z["utility"] >= 0.8:
        return "团队赋能辅核"
    if z["frontline"] >= 0.7 and z["survival"] >= 0.3:
        return "铁壁前压推线手"
    if z["survival"] >= 0.7 and z["aggression"] >= 0.2:
        return "稳健低死输出"
    if top_v < 0.35:
        if min(z.values()) <= -1.2:
            return "高压逆风/偏破局型" if z["aggression"] == top_v else "高压逆风/待提升型"
        return "均衡全能型"
    label_map = {
        "aggression": "侵略破局型",
        "frontline": "前压战线型",
        "ult_tempo": "大招节奏型",
        "survival": "抗压生存型",
        "utility": "团队功能型",
        "mechanics": "精准操作型",
    }
    return f"{label_map[top_k]}·偏{label_map[sec_k][:2]}"


def analyze_players(
    matches: list[tuple[str, dict[str, Any]]],
    fight_macro: dict[str, Any] | None = None,
    rapm: dict[str, Any] | None = None,
    min_games: int = 5,
) -> dict[str, Any]:
    """构建完整玩家水平、六维风格画像与英雄池适配分析。"""
    rapm = rapm or fit_joint_rapm(matches)
    elo_map = _compute_team_elo(matches)
    fight_by_player = {r["name"]: r for r in (fight_macro or {}).get("players", [])}

    # 全服英雄基准胜率（用于计算玩家-英雄池超额适配）
    hero_tot: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])

    p_acc: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "ai_games": 0,
        "human_games": 0,
        "games": 0,
        "wins": 0.0,
        "score_diffs": [],
        "sec": 0,
        "contrib": 0.0,
        "push": 0.0,
        "elim": 0, "death": 0, "fb": 0, "solo": 0,
        "dmg": 0.0, "heal": 0.0, "blk": 0.0, "taken": 0.0, "assists": 0,
        "ult_e": 0, "ult_u": 0,
        "acc_vals": [], "crit_vals": [],
        "hero_wl": defaultdict(lambda: [0.0, 0.0, 0]),  # hero -> [wins, games, sec]
    })

    for _name, d in matches:
        s1 = float((d.get("score") or {}).get("team1", 0))
        s2 = float((d.get("score") or {}).get("team2", 0))
        w_team = 1 if s1 > s2 else (2 if s2 > s1 else 0)
        for p in d.get("players") or []:
            tm = int(p.get("team", 0))
            if tm not in (1, 2):
                continue
            pn = p["name"]
            st = p_acc[pn]
            if p.get("is_ai", False):
                st["ai_games"] += 1
            else:
                st["human_games"] += 1
            st["games"] += 1
            win_val = 1.0 if w_team == tm else (0.5 if w_team == 0 else 0.0)
            st["wins"] += win_val
            st["score_diffs"].append((s1 - s2) if tm == 1 else (s2 - s1))
            st["contrib"] += float(p.get("score_contrib", 0))
            st["push"] += float(p.get("push_total", 0))

            heroes = p.get("heroes") or []
            tot_sec = sum(max(0, int(h.get("sec", 0))) for h in heroes)
            for h in heroes:
                sec = max(0, int(h.get("sec", 0)))
                if sec <= 0:
                    continue
                hn = h["hero"]
                share = sec / float(tot_sec) if tot_sec > 0 else 0.0
                st["sec"] += sec
                st["elim"] += int(h.get("elim", 0))
                st["death"] += int(h.get("death", 0))
                st["fb"] += int(h.get("final_blow", 0))
                st["solo"] += int(h.get("solo_kills", 0))
                st["dmg"] += float(h.get("hero_dmg", 0.0))
                st["heal"] += float(h.get("healing", 0.0))
                st["blk"] += float(h.get("dmg_blocked", 0.0))
                st["taken"] += float(h.get("dmg_taken", 0.0))
                st["assists"] += int(h.get("assists", 0))
                st["ult_e"] += int(h.get("ult_earned", 0))
                st["ult_u"] += int(h.get("ult_used", 0))
                if float(h.get("accuracy_pct", 0)) > 0:
                    st["acc_vals"].append(float(h["accuracy_pct"]))
                if float(h.get("crit_accuracy_pct", 0)) > 0:
                    st["crit_vals"].append(float(h["crit_accuracy_pct"]))

                st["hero_wl"][hn][0] += win_val * share
                st["hero_wl"][hn][1] += share
                st["hero_wl"][hn][2] += sec
                hero_tot[hn][0] += win_val * share
                hero_tot[hn][1] += share

    hero_base_wr = {hn: eb_rate(w, n, 0.5, 6.0) for hn, (w, n) in hero_tot.items()}

    # 1. 构造原始玩家特征行
    rows: list[dict[str, Any]] = []
    for pn, st in p_acc.items():
        mins = max(1e-6, st["sec"] / 60.0)
        p10 = 10.0 / mins
        rp = rapm["players"].get(pn, {"rapm_pts": 0.0, "rapm_se": 0.0, "rapm_z": 0.0})
        em = elo_map.get(pn, {"elo": 1500.0, "elo_peak": 1500.0, "elo_trend15": 0.0})
        fm = fight_by_player.get(pn, {})

        fb10 = st["fb"] * p10
        death10 = st["death"] * p10
        push10 = st["push"] * p10
        contrib10 = st["contrib"] * p10
        c_ratio = st["contrib"] / st["push"] if st["push"] > 0 else 0.0
        util10 = (st["heal"] + 0.5 * st["blk"]) * p10 + st["assists"] * p10 * 120.0
        ult10 = st["ult_u"] * p10
        acc = mean_safe(st["acc_vals"], 1)
        crit = mean_safe(st["crit_vals"], 1)
        solo_rate = pct(st["solo"], max(1, st["fb"]))

        # 英雄池摘要（最常玩 + 超额胜率最佳英雄）
        top_heroes = sorted(st["hero_wl"].items(), key=lambda kv: -kv[1][1])
        main_heroes = [f"{h}({g:.0f})" for h, (_, g, _) in top_heroes[:3] if g >= 0.8]
        best_fit = []
        for hn, (hw, hg, _) in top_heroes:
            if hg >= 2.0:
                p_hwr = eb_rate(hw, hg, hero_base_wr.get(hn, 0.5), 4.0)
                lift = (p_hwr - hero_base_wr.get(hn, 0.5)) * 100.0
                best_fit.append((hn, round(100.0 * hw / hg, 1), round(lift, 1), round(hg, 1)))
        best_fit.sort(key=lambda x: -x[2])

        # 原始 6 维风格分量（待全服标准化）
        raw_style = {
            "aggression": fb10 * 0.55 + fm.get("fb_rate", 8.0) * 0.45 + fm.get("high_lev_k_pct", 30.0) * 0.12,
            "frontline": push10 * 0.05 + c_ratio * 2.5,
            "ult_tempo": ult10 * 0.6 + fm.get("ult_uwc_per_u", 10.0) * 0.12 - fm.get("ult_hold_sec_avg", 30.0) * 0.025,
            "survival": -death10 * 0.5 + fm.get("loss_survive_rate", 22.0) * 0.08,
            "utility": util10 / 2500.0,
            "mechanics": acc * 0.04 + crit * 0.12 + solo_rate * 0.05,
        }

        rows.append({
            "player": pn,
            "is_ai": st["ai_games"] >= st["human_games"],
            "games": st["games"],
            "play_min": round(mins, 1),
            "raw_wr": pct(st["wins"], st["games"]),
            "eb_wr": round(eb_rate(st["wins"], st["games"], 0.5, 8.0) * 100.0, 1),
            "avg_score_diff": mean_safe(st["score_diffs"], 1),
            # 水平评分
            "rapm_pts": rp["rapm_pts"],
            "rapm_se": rp["rapm_se"],
            "elo": em["elo"],
            "elo_peak": em["elo_peak"],
            "elo_trend15": em["elo_trend15"],
            # 战线与团战联动
            "kd": round(st["elim"] / max(1, st["death"]), 2),
            "contrib_per_10m": round(contrib10, 1),
            "contrib_ratio": round(c_ratio, 3),
            "fis_per_fight": fm.get("fis_per_fight", 0.0),
            "fb_wr": fm.get("fb_wr", 0.0),
            "ult_uwc": fm.get("ult_uwc_per_u", 0.0),
            "ult_hold_sec": fm.get("ult_hold_sec_avg", 0.0),
            "main_heroes": " / ".join(main_heroes) or "-",
            "hero_fit_top": best_fit[:3],
            "_raw_style": raw_style,
            "style_z": {},
            "archetype": "",
            "skill_index": 50.0,
        })

    # 2. 对样本 >= min_games 的玩家群体标准化 6 维风格与综合实力指数
    qual = [r for r in rows if r["games"] >= min_games] or rows
    dims = ["aggression", "frontline", "ult_tempo", "survival", "utility", "mechanics"]
    dim_ms: dict[str, tuple[float, float]] = {}
    for dm in dims:
        vals = [r["_raw_style"][dm] for r in qual]
        m = statistics.mean(vals) if vals else 0.0
        s = statistics.stdev(vals) if len(vals) >= 2 else 1.0
        dim_ms[dm] = (m, max(s, 1e-6))

    rapm_vals = [r["rapm_pts"] for r in qual] or [0.0]
    elo_vals = [r["elo"] for r in qual] or [1500.0]
    rm, rs = statistics.mean(rapm_vals), (statistics.stdev(rapm_vals) if len(rapm_vals) >= 2 else 1.0)
    em_m, em_s = statistics.mean(elo_vals), (statistics.stdev(elo_vals) if len(elo_vals) >= 2 else 1.0)

    for r in rows:
        z_map: dict[str, float] = {}
        for dm in dims:
            m, s = dim_ms[dm]
            z_map[dm] = round((r["_raw_style"][dm] - m) / s, 2)
        r["style_z"] = z_map
        r["archetype"] = _classify_style(z_map)
        z_rapm = (r["rapm_pts"] - rm) / max(rs, 1.0)
        z_elo = (r["elo"] - em_m) / max(em_s, 1.0)
        eb_shift = (r["eb_wr"] - 50.0) / 10.0
        r["skill_index"] = round(50.0 + 10.0 * z_rapm + 10.0 * z_elo + 6.0 * eb_shift, 1)
        del r["_raw_style"]

    rows.sort(key=lambda r: -r["skill_index"])
    return {
        "n_matches": len(matches),
        "n_players": len(rows),
        "players": rows,
    }


def render_player_markdown(
    result: dict[str, Any],
    min_games: int = 5,
    player_filter: str | None = None,
    human_only: bool = False,
    top_n: int = 25,
) -> str:
    out: list[str] = []
    out.append("# NGOW 玩家数学建模报告（去混淆实力 / 动态 Elo / 六维风格画像）\n")
    out.append(
        f"- **覆盖范围**：`{result['n_matches']}` 场 5v5 对局，共 `{result['n_players']}` 名玩家（真人 + AI 职业 ID）\n"
        f"- **阅读说明**：`RAPM(分)` 已剥离英雄强弱与队友差异；`动态Elo` 按对局时间顺序带分差权重递推（初始 `1500`）；"
        f"`综合水平` 以 `50.0` 为全服均值；六维风格向量为相对全服的 Z-Score（`> +0.6` 为突出特质）。\n"
    )

    players = [
        p for p in result["players"]
        if (p["games"] >= min_games or not p["is_ai"])
        and (not human_only or not p["is_ai"])
        and (not player_filter or player_filter in p["player"])
    ]
    # 若筛选真人，允许哪怕 1 场也显示；AI 仍受 min_games 约束
    if not human_only:
        players = [p for p in players if (not p["is_ai"] and p["games"] >= 2) or p["games"] >= min_games]

    out.append(f"## 1. 玩家实力总榜（AI 至少 {min_games} 场，真人至少 2 场，按综合水平排序）")
    if players:
        out.append(
            md_table(
                [
                    "玩家", "类", "场", "胜率/EB", "综合水平",
                    "去混淆RAPM(±SE)", "动态Elo(峰/近15)", "K/D", "推进转化",
                    "每团FIS", "大招UWC", "风格原型", "常用英雄"
                ],
                [
                    [
                        p["player"], "AI" if p["is_ai"] else "HU", p["games"],
                        f"{p['raw_wr']}%/{p['eb_wr']}%",
                        f"{p['skill_index']:.1f}",
                        f"{p['rapm_pts']:+.1f}(±{p['rapm_se']:.0f})",
                        f"{p['elo']:.0f} ({p['elo_peak']:.0f}/{p['elo_trend15']:+.0f})",
                        f"{p['kd']:.2f}", f"{p['contrib_ratio']:.2f}",
                        f"{p['fis_per_fight']:+.1f}", f"{p['ult_uwc']:+.1f}%",
                        p["archetype"], p["main_heroes"],
                    ]
                    for p in players[:top_n]
                ],
                right_cols={2, 3, 4, 5, 6, 7, 8, 9, 10},
            )
        )
    else:
        out.append("_无满足筛选条件的玩家。_")

    out.append("\n## 2. 六维风格雷达表（Z-Score：侵略破局 / 前压推进 / 大招节奏 / 抗压生存 / 团队赋能 / 操作精准）")
    if players:
        out.append(
            md_table(
                ["玩家", "类", "风格原型", "侵略破局", "前压推进", "大招节奏", "抗压生存", "团队赋能", "操作精准", "超额本命英雄(Lift)"],
                [
                    [
                        p["player"], "AI" if p["is_ai"] else "HU", p["archetype"],
                        f"{p['style_z']['aggression']:+.2f}",
                        f"{p['style_z']['frontline']:+.2f}",
                        f"{p['style_z']['ult_tempo']:+.2f}",
                        f"{p['style_z']['survival']:+.2f}",
                        f"{p['style_z']['utility']:+.2f}",
                        f"{p['style_z']['mechanics']:+.2f}",
                        "、".join(f"{h}({lift:+.1f}%/{g:.0f}场)" for h, _wr, lift, g in p["hero_fit_top"][:2]) or "-",
                    ]
                    for p in players[:top_n]
                ],
                right_cols={3, 4, 5, 6, 7, 8},
            )
        )

    return "\n".join(out) + "\n"
