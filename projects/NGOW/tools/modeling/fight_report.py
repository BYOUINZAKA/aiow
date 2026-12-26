#!/usr/bin/env python3
"""NGOW 团战宏观/微观 Markdown 与 JSON 渲染器。"""

from __future__ import annotations

from typing import Any

from common import md_table
from fight_model import Fight, MatchAnalysis

ROLE_TAG_CN = {
    "parity_pick": "均势破局",
    "equalizer": "救团扳平",
    "snowball": "顺风滚雪球",
    "cleanup": "顺风收割",
    "desperation": "劣势换人",
}
WIN_LABEL = {1: "队1胜", 2: "队2胜", 0: "平局"}


def _fmt_sec(sec: int) -> str:
    m, s = divmod(max(0, int(sec)), 60)
    return f"{m:02d}:{s:02d}"


def render_macro_fights_markdown(
    summary: dict[str, Any],
    bench: list[dict[str, Any]] | None = None,
    min_fights: int = 40,
    min_ults: int = 15,
    top_n: int = 20,
    hero_filter: str | None = None,
    player_filter: str | None = None,
) -> str:
    ov = summary["overview"]
    ce = summary["continuous_equivalence"]
    out: list[str] = []

    out.append("# NGOW 团战划分与数学建模宏观报告\n")
    out.append("## 1. 语料概览与模型拟合")
    out.append(
        md_table(
            ["指标", "数值", "说明"],
            [
                ["有效 5v5 对局数", ov["matches"], f"其中含秒级争夺跳变日志 T: {ov['matches_with_tug_edges']} 局"],
                ["划分总团战数 / 场均团数", f"{ov['total_fights']} / {ov['fights_per_match']}", "状态机融合划分（静默+波次重置+零阵亡争夺）"],
                ["团战时长 (中位 / 均值 / 最长)", f"{ov['median_fight_dur']}s / {ov['mean_fight_dur']}s / {ov['max_fight_dur']}s", f"巨型粘连团占比: {ov['mega_fight_pct']}%"],
                ["均团击杀 / 均团大招", f"{ov['mean_kills_per_fight']} / {ov['mean_ults_per_fight']}", f"零阵亡争夺团捕获: {ov['zero_death_fights']} 场"],
                ["净胜团数 → 终局净分 R²", f"{ov['r2_fight_net_vs_score']:.4f}", f"对比连续人数积分 R² = {ov['r2_mansec_vs_score']:.4f}"],
                ["30s 人数差 → 净得分 R² / 斜率", f"{ov['r2_window_mansec_vs_score']:.4f} / {ov['pts_per_mansec']} 分/人·秒", "秒级有效人数轨迹校验"],
            ],
            right_cols={1},
        )
    )

    if bench:
        out.append("\n## 2. 划分方法定量对比（状态机 vs 传统时间间隔 vs 连续模型）")
        out.append(
            md_table(
                ["划分方法", "场均团数", "中位时长", "最长团", "巨型团%", "零阵亡团", "首杀均势精度", "首杀均势召回", "终局净分 R²"],
                [
                    [
                        r["method"],
                        "-" if r["fights_per_match"] == 0 else r["fights_per_match"],
                        "-" if r["med_dur"] == 0 else f"{r['med_dur']}s",
                        "-" if r["max_dur"] == 0 else f"{r['max_dur']}s",
                        "-" if r["fights_per_match"] == 0 else f"{r['mega_pct']}%",
                        "内置漂移" if r["zero_death"] < 0 else r["zero_death"],
                        f"{r['fb_parity_prec']}%",
                        f"{r['fb_parity_recall']}%",
                        f"{r['r2_vs_score']:.4f}",
                    ]
                    for r in bench
                ],
                right_cols={1, 2, 3, 4, 5, 6, 7, 8},
            )
        )

    out.append("\n## 3. 无切团连续等价标尺（马尔可夫首达与边际杠杆）")
    dv_items = [f"`{d:+d}→{d+1:+d}`: **{ce['dv_curve'][d]:+.1f}**" for d in range(-3, 4) if d in ce["dv_curve"]]
    ue_items = [f"`d={d:+d}`: **{ce['ult_excess_by_d'][d]:+.1f}**" for d in range(-2, 3) if d in ce["ult_excess_by_d"]]
    out.append(
        f"- 总击杀 **{ce['total_kills']}**（均势破局杀 **{ce['parity_kills']}**，救团扳平杀 **{ce['equalizer_kills']}**）｜总大招 **{ce['total_ults']}**\n"
        f"- **无边界马尔可夫首达转化率**：均势破局 `0→+1` 后，先达 `+2` 概率 **{ce['markov_fp2_from_parity']}%**，先达 `+3` 概率 **{ce['markov_fp3_from_parity']}%**\n"
        f"- **击杀边际杠杆 $\\Delta V_{{30}}$（人·秒）**：" + " ｜ ".join(dv_items) + "\n"
        f"- **大招超额人·秒基线 $\\text{{UEV}}(d)$**：" + " ｜ ".join(ue_items)
    )

    out.append("\n## 4. 各种情况下的赢团率（双边对称团队视角）")
    for cat, rows in summary["situations"].items():
        out.append(f"\n### {cat}")
        out.append(
            md_table(
                ["情境条件", "样本数", "胜 / 平 / 负", "决胜赢团率", "含平折算胜率"],
                [
                    [r["condition"], r["n"], f"{r['wins']} / {r['draws']} / {r['losses']}", f"{r['win_rate']}%", f"{r['win_rate_incl_draw']}%"]
                    for r in rows
                ],
                right_cols={1, 2, 3, 4},
            )
        )

    heroes = [
        h for h in summary["heroes"]
        if h["fights"] >= min_fights and (not hero_filter or hero_filter in h["name"])
    ]
    out.append(f"\n## 5. 英雄宏观团战表现榜（至少 {min_fights} 团，按每团 K/D/U 净贡献 FIS 排序）")
    out.append("> 注：`FIS = 击杀杠杆ΔV − 阵亡杠杆ΔV + 大招赢团折算`，基于事件流可观测击杀/阵亡/大招归因；辅助类请优先同职责对比或结合「团战胜率 / 大招 UWC / 败团存活%」。\n")
    if heroes:
        out.append(
            md_table(
                ["英雄", "团数", "团战胜率", "每团FIS", "每10分FIS", "首杀率/转化", "首死率/翻盘", "均ΔV/杀", "均ΔV/死", "高杠杆杀%", "MVP%", "败团存活%"],
                [
                    [
                        h["name"], h["fights"], f"{h['fight_wr']}%", f"{h['fis_per_fight']:+.2f}", f"{h['fis_per_10m']:+.1f}",
                        f"{h['fb_rate']}% / {h['fb_wr']}%", f"{h['fd_rate']}% / {h['fd_comeback_wr']}%",
                        f"{h['avg_dv_per_k']:.2f}", f"{h['avg_dv_per_d']:.2f}", f"{h['high_lev_k_pct']}%",
                        f"{h['mvp_rate']}%", f"{h['loss_survive_rate']}%",
                    ]
                    for h in heroes[:top_n]
                ],
                right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11},
            )
        )

    ult_heroes = sorted(
        [h for h in summary["heroes"] if h["ults"] >= min_ults and (not hero_filter or hero_filter in h["name"])],
        key=lambda r: -r["ult_uwc_per_u"],
    )
    out.append(f"\n## 6. 英雄大招专项榜（至少 {min_ults} 次开大，按单次大招赢团贡献 UWC 排序）")
    if ult_heroes:
        out.append(
            md_table(
                ["英雄", "大招数", "大招赢团率", "先手大胜率", "劣势大翻盘", "UWC/大(%)", "每10分UWC", "超额人·秒(UEV)", "10s直杀/大", "10s队净杀", "均憋大(s)", "带大阵亡%"],
                [
                    [
                        h["name"], h["ults"], f"{h['ult_fight_wr']}%", f"{h['ult_open_wr']}%", f"{h['ult_disadv_wr']}%",
                        f"{h['ult_uwc_per_u']:+.1f}%", f"{h['ult_uwc_per_10m']:+.1f}%", f"{h['ult_excess_ms_avg']:+.1f}",
                        f"{h['ult_direct_k_per_u']:.2f}", f"{h['ult_net_k10_avg']:+.2f}", f"{h['ult_hold_sec_avg']:.1f}",
                        f"{h['died_with_ult_rate']}%",
                    ]
                    for h in ult_heroes[:top_n]
                ],
                right_cols={1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11},
            )
        )

    players = [
        p for p in summary["players"]
        if p["fights"] >= min_fights and (not player_filter or player_filter in p["name"])
    ]
    out.append(f"\n## 7. 玩家宏观团战表现榜（至少 {min_fights} 团，按每团净贡献 FIS 排序）")
    if players:
        out.append(
            md_table(
                ["玩家", "类型", "场数", "团数", "团战胜率", "每团FIS", "首杀/首死", "首杀转化", "高杠杆杀%", "大招赢团%", "UWC/大(%)", "超额人·秒", "憋大(s)"],
                [
                    [
                        p["name"], "AI" if p["is_ai"] else "HU", p["matches"], p["fights"], f"{p['fight_wr']}%",
                        f"{p['fis_per_fight']:+.2f}", f"{p['fb']}/{p['fd']}", f"{p['fb_wr']}%",
                        f"{p['high_lev_k_pct']}%", f"{p['ult_fight_wr']}%", f"{p['ult_uwc_per_u']:+.1f}%",
                        f"{p['ult_excess_ms_avg']:+.1f}", f"{p['ult_hold_sec_avg']:.1f}",
                    ]
                    for p in players[:top_n]
                ],
                right_cols={2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12},
            )
        )

    return "\n".join(out) + "\n"


def render_micro_fight(f: Fight) -> str:
    out: list[str] = []
    ft_cn = {"standard": "标准团", "zero_death_contest": "零阵亡争夺团", "skirmish": "零星遭遇"}.get(f.fight_type, f.fight_type)
    out.append(
        f"### Fight #{f.fight_id} [{_fmt_sec(f.start_sec)}–{_fmt_sec(f.end_sec)} | {f.duration}s | {ft_cn}] → **{WIN_LABEL[f.winner_composite]}** (复合分 {f.composite_margin:+.2f})"
    )
    fb_str = (
        "同步互换(1v1)"
        if f.simultaneous_trade
        else (
            f"队{f.first_blood_team} {f.first_blood_player}({f.first_blood_hero}) 击杀 {f.first_death_player}({f.first_death_hero})"
            if f.first_blood_team
            else "无击杀"
        )
    )
    fu_str = (
        f"队{f.first_ult_team} {f.first_ult_event.actor}({f.first_ult_event.actor_hero})"
        if f.first_ult_event
        else "双方干拉(0大)"
    )
    out.append(
        f"- **兵力与交换**：开团 `{f.pre_alive1}v{f.pre_alive2}`（峰值差 `{f.peak_abs_diff}`）｜"
        f"人头 `{f.t1_kills}:{f.t2_kills}`（{WIN_LABEL[f.winner_kill]}）｜大招 `{f.t1_ults}:{f.t2_ults}`\n"
        f"- **目标与空间**：战前比分 `{f.score1_before:.0f}:{f.score2_before:.0f}` → 本团归因得分 `+{f.score1_gain:.1f} : +{f.score2_gain:.1f}`（净 `{f.net_score_gain:+.1f}`，{WIN_LABEL[f.winner_score]}）｜"
        f"争夺估算 `{f.contest_sec_est:.1f}s`{'(精确T)' if f.has_exact_tug else '(30s推算)'}｜"
        f"战线 `{f.frontline_start:.2f} → {f.frontline_end:.2f}` (`{f.frontline_shift:+.3f}`)\n"
        f"- **关键先手**：首杀 = {fb_str} ｜ 先手大招 = {fu_str} ｜ MVP = `{f.mvp or '-'}` / LVP = `{f.lvp or '-'}`\n"
        f"- **情境标签**：`{f.tags['manpower']}` / `{f.tags['ult_pattern']}` / `{f.tags['stage']}` / `{f.tags['zone']}`"
    )

    if f.events:
        ev_rows = []
        for ev in f.events:
            if ev.etype == "kill":
                mark = []
                if f.first_blood_event and ev.idx == f.first_blood_event.idx:
                    mark.append("首杀/首死")
                mark.append(ROLE_TAG_CN.get(ev.role_tag, ev.role_tag))
                if ev.died_with_ult:
                    mark.append("带大阵亡!")
                if ev.raw.get("env"):
                    mark.append("地形")
                elif ev.raw.get("crit"):
                    mark.append("暴击")
                ev_rows.append([
                    _fmt_sec(ev.sec), f"{ev.pre_alive1}v{ev.pre_alive2}", f"队{ev.team} 击杀",
                    f"{ev.actor or '环境'}({ev.actor_hero or '-'}) → {ev.victim}({ev.victim_hero})",
                    f"ΔV={ev.dv:+.1f}", " / ".join(mark),
                ])
            elif ev.etype == "ult":
                mark = []
                if f.first_ult_event and ev.idx == f.first_ult_event.idx:
                    mark.append("先手大")
                elif ev.pre_diff <= -1:
                    mark.append("劣势反手大")
                if ev.ult_hold_sec is not None:
                    mark.append(f"憋大{ev.ult_hold_sec}s")
                ex_s = f"UEV={ev.ult_excess_mansec:+.1f}" if ev.ult_excess_mansec is not None else "UEV=-"
                ev_rows.append([
                    _fmt_sec(ev.sec), f"{ev.pre_alive1}v{ev.pre_alive2}", f"队{ev.team} 开大",
                    f"{ev.actor}({ev.actor_hero}) [10s直杀{ev.ult_direct_kills}/队净{ev.ult_team_net_k10:+d}]",
                    f"UWC={ev.ult_win_contrib*100:+.1f}% | {ex_s}", " / ".join(mark) or "常规大招",
                ])
            elif ev.etype == "tug":
                st = int(ev.raw.get("state", 0))
                ev_rows.append([
                    _fmt_sec(ev.sec), f"{ev.pre_alive1}v{ev.pre_alive2}", "争夺跳变",
                    f"{'进入争夺' if st == 1 else '离开争夺'} (pool={ev.raw.get('pool1')}:{ev.raw.get('pool2')})",
                    f"x={ev.frontline:.2f}", "T边沿",
                ])
        out.append("\n**事件时间轴**：")
        out.append(md_table(["时间", "兵力", "类型", "事件详情", "模型量化", "战术标注"], ev_rows))

    if f.player_contrib:
        p_rows = sorted(f.player_contrib.values(), key=lambda r: -r["fis"])
        out.append("\n**单团逐人贡献（FIS）**：")
        out.append(
            md_table(
                ["玩家", "队", "英雄", "K/D", "大招", "击杀ΔV", "阵亡ΔV", "大招UWC(%)", "净贡献FIS", "高光/失误"],
                [
                    [
                        r["player"] + ("" if r["is_ai"] else " ★"), f"T{r['team']}", r["hero"],
                        f"{r['kills']}/{r['deaths']}", r["ults"],
                        f"+{r['kill_dv']:.1f}", f"-{r['death_dv']:.1f}",
                        f"{r['ult_win_contrib']*100:+.1f}%" if r["ults"] else "-",
                        f"{r['fis']:+.1f}",
                        " ".join(
                            x for x in [
                                "首杀" if r["first_blood"] else "",
                                "首死" if r["first_death"] else "",
                                f"扳平×{r['equalizer_kills']}" if r["equalizer_kills"] else "",
                                "带大死" if r["died_with_ult"] else "",
                                "MVP" if f.mvp == r["player"] else "",
                                "LVP" if f.lvp == r["player"] else "",
                            ] if x
                        ) or "-",
                    ]
                    for r in p_rows
                ],
                right_cols={3, 4, 5, 6, 7, 8},
            )
        )
    return "\n".join(out)


def render_micro_match_markdown(ma: MatchAnalysis, fight_ids: set[int] | None = None) -> str:
    out: list[str] = []
    out.append(f"# NGOW 微观单局团战复盘：{ma.name}\n")
    t1_fw = sum(1 for f in ma.fights if f.winner_composite == 1)
    t2_fw = sum(1 for f in ma.fights if f.winner_composite == 2)
    dr_fw = sum(1 for f in ma.fights if f.winner_composite == 0)
    out.append(
        f"- **地图**：{ma.map_name} ｜ **时长**：{ma.duration}s ｜ **比分**：队1 `{ma.score1}` : `{ma.score2}` 队2（{WIN_LABEL[ma.winner]}）\n"
        f"- **团战总览**：共 **{len(ma.fights)}** 团（队1胜 `{t1_fw}` / 队2胜 `{t2_fw}` / 平 `{dr_fw}`）｜"
        f"无切团人·秒积分：`{ma.mansec_integral:+d}` ｜ 均势破局杀：`{ma.parity_kills[1]}:{ma.parity_kills[2]}` ｜ "
        f"救团扳平杀：`{ma.equalizer_kills[1]}:{ma.equalizer_kills[2]}` ｜ 带大阵亡：`{ma.died_with_ult_count[1]}:{ma.died_with_ult_count[2]}`\n"
    )
    out.append("## 1. 全场团战波次总览")
    out.append(
        md_table(
            ["#", "时间段", "时长", "类型", "开团兵力", "人头", "大招", "净分归因", "争夺", "战线位移", "首杀方", "判定", "MVP"],
            [
                [
                    f.fight_id, f"{_fmt_sec(f.start_sec)}-{_fmt_sec(f.end_sec)}", f"{f.duration}s",
                    {"standard": "标准", "zero_death_contest": "零死争夺", "skirmish": "遭遇"}.get(f.fight_type, f.fight_type),
                    f"{f.pre_alive1}v{f.pre_alive2}", f"{f.t1_kills}:{f.t2_kills}", f"{f.t1_ults}:{f.t2_ults}",
                    f"{f.net_score_gain:+.1f}", f"{f.contest_sec_est:.0f}s", f"{f.frontline_shift:+.2f}",
                    "互换" if f.simultaneous_trade else (f"队{f.first_blood_team}" if f.first_blood_team else "-"),
                    WIN_LABEL[f.winner_composite], f.mvp or "-",
                ]
                for f in ma.fights
            ],
            right_cols={0, 2, 5, 6, 7, 8, 9},
        )
    )

    p_agg: dict[str, dict[str, Any]] = {}
    for pn, pm in ma.players.items():
        p_agg[pn] = {
            "player": pn, "team": pm["team"], "is_ai": pm["is_ai"],
            "heroes": "/".join(pm["heroes"]) or "?", "score_contrib": pm["score_contrib"],
            "kills": 0, "deaths": 0, "ults": 0, "fb": 0, "fd": 0, "par_k": 0, "eq_k": 0,
            "fis": 0.0, "uwc": 0.0, "mvp": 0, "dwu": 0,
        }
    for f in ma.fights:
        for pn, rec in f.player_contrib.items():
            if pn not in p_agg:
                continue
            pa = p_agg[pn]
            pa["kills"] += rec["kills"]
            pa["deaths"] += rec["deaths"]
            pa["ults"] += rec["ults"]
            pa["fb"] += rec["first_blood"]
            pa["fd"] += rec["first_death"]
            pa["par_k"] += rec["parity_kills"]
            pa["eq_k"] += rec["equalizer_kills"]
            pa["fis"] += rec["fis"]
            pa["uwc"] += rec["ult_win_contrib"]
            pa["dwu"] += rec["died_with_ult"]
            if f.mvp == pn:
                pa["mvp"] += 1

    out.append("\n## 2. 本局全员团战贡献汇总")
    out.append(
        md_table(
            ["队", "玩家", "英雄", "K/D", "首杀/首死", "破局/扳平", "大招/带大死", "大招总UWC", "累计FIS", "MVP次", "战线得分贡献"],
            [
                [
                    f"T{r['team']}", r["player"] + ("" if r["is_ai"] else " ★"), r["heroes"],
                    f"{r['kills']}/{r['deaths']}", f"{r['fb']}/{r['fd']}", f"{r['par_k']}/{r['eq_k']}",
                    f"{r['ults']}/{r['dwu']}", f"{r['uwc']*100:+.1f}%", f"{r['fis']:+.1f}", r["mvp"], f"{r['score_contrib']:.0f}",
                ]
                for r in sorted(p_agg.values(), key=lambda x: (x["team"], -x["fis"]))
            ],
            right_cols={3, 4, 5, 6, 7, 8, 9, 10},
        )
    )

    out.append("\n## 3. 逐团微观拆解")
    selected = [f for f in ma.fights if (not fight_ids or f.fight_id in fight_ids)]
    for f in selected:
        out.append("\n" + render_micro_fight(f))
    return "\n".join(out) + "\n"


def serialize_micro_match(ma: MatchAnalysis, fight_ids: set[int] | None = None) -> dict[str, Any]:
    selected = [f for f in ma.fights if (not fight_ids or f.fight_id in fight_ids)]
    return {
        "match": ma.name,
        "map": ma.map_name,
        "duration": ma.duration,
        "score": {"team1": ma.score1, "team2": ma.score2},
        "winner": ma.winner,
        "has_tug_edges": ma.has_tug_edges,
        "mansec_integral": ma.mansec_integral,
        "parity_kills": ma.parity_kills,
        "equalizer_kills": ma.equalizer_kills,
        "fights": [
            {
                "fight_id": f.fight_id,
                "start_sec": f.start_sec,
                "end_sec": f.end_sec,
                "duration": f.duration,
                "fight_type": f.fight_type,
                "pre_alive": [f.pre_alive1, f.pre_alive2],
                "kills": [f.t1_kills, f.t2_kills],
                "ults": [f.t1_ults, f.t2_ults],
                "first_blood_team": f.first_blood_team,
                "first_blood_player": f.first_blood_player,
                "first_death_player": f.first_death_player,
                "simultaneous_trade": f.simultaneous_trade,
                "first_ult_team": f.first_ult_team,
                "contest_sec_est": f.contest_sec_est,
                "frontline_start": f.frontline_start,
                "frontline_end": f.frontline_end,
                "frontline_shift": f.frontline_shift,
                "score_gain": [f.score1_gain, f.score2_gain],
                "net_score_gain": f.net_score_gain,
                "winner_composite": f.winner_composite,
                "winner_kill": f.winner_kill,
                "winner_score": f.winner_score,
                "composite_margin": f.composite_margin,
                "tags": f.tags,
                "mvp": f.mvp,
                "lvp": f.lvp,
                "player_contrib": list(f.player_contrib.values()),
            }
            for f in selected
        ],
    }
