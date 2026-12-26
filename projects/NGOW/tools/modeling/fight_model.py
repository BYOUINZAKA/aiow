#!/usr/bin/env python3
"""NGOW 团战划分与连续状态数学建模核心引擎（纯标准库实现）。

架构分层：
1. 连续时间状态重建（Timeline）：
   - 按地图复活规则（推车 10s / 占点 12s / 加时 14s）+ 返场走位延迟，重建每秒有效在场人数 (N1, N2)
   - 基于 C/U 事件追踪双方大招库存 (U1, U2)、憋大时长与带大阵亡
   - 基于 B 重生点与 K/U/C/T 坐标/推进池重建战线投影 x(t) ∈ [0, 1] 与秒级争夺态
   - 将 30s F 比分增量按每秒人数优势加权分配到秒级，用于单团得分归因
2. 数据驱动校准（Calibration）：
   - 估计对称化状态价值函数 V_30(d)、边际击杀杠杆 ΔV(d→d+1)、大招基线超额收益 UEV(d)
   - 估计无边界马尔可夫首达吸收概率 P(τ_+b < τ_-b | d_0)
   - 估计条件基准团战胜率表 P_win(pre_diff, ult_diff)（供大招反事实赢团贡献 UWC 计算）
3. 状态机混合团战划分（State-Machine Fight Segmentation）：
   - 结合静默间隔、均势重置波次切分（破解巨型粘连团）、以及零阵亡高争夺/开大团合成
   - 复合团战胜负判定（目标得分 + 击杀差 + 大招经济净交换）与多维情境标签
4. 微观（单团/单局）与宏观（跨局/英雄/玩家/情境）完整指标聚合。
"""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PUSH_MAPS = {"新皇后街", "斗兽场", "埃斯佩兰萨", "鲁纳塞彼"}

# 默认经验校准参数（由 110 场完整 NGOW 战报对称化估计得出；多局加载时可重新自动校准）
DEFAULT_WALK_DELAY = 4
DEFAULT_V30: dict[int, float] = {
    -5: -48.66,
    -4: -46.92,
    -3: -41.20,
    -2: -34.29,
    -1: -21.53,
    0: 0.00,
    1: 21.53,
    2: 34.29,
    3: 41.20,
    4: 46.92,
    5: 48.66,
}
DEFAULT_DV: dict[int, float] = {
    d: round(DEFAULT_V30[d + 1] - DEFAULT_V30[d], 3) for d in range(-5, 5)
}
DEFAULT_PTS_PER_MANSEC = 1.88
DEFAULT_ULT_EXCESS: dict[int, float] = {
    -4: 34.0,
    -3: 34.11,
    -2: 26.71,
    -1: 17.51,
    0: 13.44,
    1: 10.65,
    2: 6.41,
    3: 7.41,
    4: 5.0,
}


@dataclass
class ModelConfig:
    walk_delay: int = DEFAULT_WALK_DELAY
    # 静默硬切阈值（非争夺态下，距上一条 K/U 超过此秒数则切团）
    max_quiet_sec: int = 13
    # 均势波次重置切分：本团已出现决定性波动后，回到 5v5/均势且静默 >= 此秒数即切出新波次
    wave_reset_quiet_sec: int = 5
    # 均势重置需持续的最短秒数（过滤 1~2 秒内 5v5→4v5→4v4 的瞬时互换）
    wave_reset_hold_sec: int = 2
    # 波次决胜后重开切分：已出现决定性波动后，若经历 >= 8s 静默且双方重整恢复至 >= 4 人在场（或劣势方兵力回升 >= +2），切出新波次
    wave_reengage_quiet_sec: int = 8
    # 单团最小“已决胜/已展开”门槛（避免把开团前零星试探拆得太碎）
    wave_min_kills: int = 2
    wave_min_dur: int = 8
    # 零阵亡高争夺 30s 窗口触发门槛（无 T 日志时兜底）
    zero_death_contest_sec: int = 15
    # 战后得分归因尾窗（秒），不超过下波团战起点
    post_fight_score_tail: int = 8
    # 评估大招直接击杀与净人头的前瞻窗（秒）
    ult_direct_window: int = 10
    # 评估状态价值函数与大招超额收益的前瞻窗（秒）
    value_horizon: int = 30
    # 过滤不完整非 5v5 对局
    require_5v5: bool = True


@dataclass
class Calibration:
    v30: dict[int, float] = field(default_factory=lambda: dict(DEFAULT_V30))
    dv: dict[int, float] = field(default_factory=lambda: dict(DEFAULT_DV))
    pts_per_mansec: float = DEFAULT_PTS_PER_MANSEC
    ult_excess_by_d: dict[int, float] = field(default_factory=lambda: dict(DEFAULT_ULT_EXCESS))
    # 基准赢团率表：key = (clipped_pre_diff[-2..2], clipped_ult_diff[-2..2]) -> win_prob
    base_fight_wr: dict[tuple[int, int], float] = field(default_factory=dict)
    # 先验：有/无开大下的基准赢团率（用于反事实 UWC 兜底）
    global_ult_adv_wr: dict[int, float] = field(default_factory=dict)
    n_matches: int = 0
    r2_mansec_vs_score: float = 0.0

    def get_dv(self, pre_diff: int) -> float:
        d = max(-5, min(4, pre_diff))
        return self.dv.get(d, DEFAULT_DV[d])

    def get_v30(self, diff: int) -> float:
        d = max(-5, min(5, diff))
        return self.v30.get(d, DEFAULT_V30[d])

    def get_ult_baseline_excess(self, pre_diff: int) -> float:
        d = max(-4, min(4, pre_diff))
        return self.ult_excess_by_d.get(d, DEFAULT_ULT_EXCESS[d])

    def predict_fight_wr(self, pre_diff: int, ult_diff: int) -> float:
        pd = max(-2, min(2, pre_diff))
        ud = max(-2, min(2, ult_diff))
        if (pd, ud) in self.base_fight_wr:
            return self.base_fight_wr[(pd, ud)]
        # Logistic 平滑兜底（基于人数差与大招差）
        z = 0.55 * pd + 0.45 * ud
        return 1.0 / (1.0 + math.exp(-z))


def respawn_duration(map_name: str | None, sec: int, match_dur: int) -> int:
    """app.ow L1862: 比赛时间 <= 10 ? 14 : (tug_is_push ? 10 : 12)."""
    if match_dur >= 600 and sec >= 620:
        return 14
    return 10 if (map_name in PUSH_MAPS) else 12


def project_frontline(pos: list[float] | None, bases: dict[str, list[float]] | None) -> float | None:
    """app.ow L1677 水平距离比投影：0 = 队1重生点，0.5 = 中线，1 = 队2重生点。"""
    if not pos or not bases:
        return None
    b1, b2 = bases.get("team1"), bases.get("team2")
    if not b1 or not b2:
        return None
    d1 = math.hypot(pos[0] - b1[0], pos[2] - b1[2])
    d2 = math.hypot(pos[0] - b2[0], pos[2] - b2[2])
    denom = d1 + d2
    return (d1 / denom) if denom > 1e-6 else 0.5


def load_parsed_matches(path_or_dir: str | Path, require_5v5: bool = True) -> list[tuple[str, dict[str, Any]]]:
    p = Path(path_or_dir)
    files = [p] if p.is_file() else sorted(p.glob("*.json"))
    out: list[tuple[str, dict[str, Any]]] = []
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not d.get("events"):
            continue
        players = d.get("players") or []
        if require_5v5:
            t1 = sum(1 for x in players if x.get("team") == 1)
            t2 = sum(1 for x in players if x.get("team") == 2)
            if t1 != 5 or t2 != 5:
                continue
        out.append((f.name, d))
    return out


@dataclass
class EnrichedEvent:
    idx: int
    sec: int
    etype: str  # "kill" | "ult" | "ult_charged" | "tug"
    raw: dict[str, Any]
    team: int  # 1/2 (kill: killer_team; ult/ult_charged: player_team; tug: 0)
    victim_team: int = 0
    actor: str | None = None
    actor_hero: str | None = None
    victim: str | None = None
    victim_hero: str | None = None
    pre_alive1: int = 5
    pre_alive2: int = 5
    pre_diff: int = 0  # 从行动方（team）视角：ka - va
    post_diff: int = 0
    frontline: float | None = None
    dv: float = 0.0  # 该事件的边际人数-时间杠杆值（始终 >= 0，方向由 team 决定）
    role_tag: str = ""  # parity_pick / equalizer / snowball / cleanup / desperation / ult_open / ult_counter ...
    ult_hold_sec: int | None = None  # 仅 ult：从 C 到 U 的憋大秒数
    died_with_ult: bool = False  # 仅 kill：被击杀者当时是否满大未开
    died_with_ult_first: bool = False  # 仅 kill：该次充能周期内的首次带大阵亡（用于 0~100% 周期带大阵亡率）
    ult_direct_kills: int = 0  # 仅 ult：开大后 10s 内本人击杀数
    ult_team_net_k10: int = 0  # 仅 ult：开大后 10s 内本队净击杀
    ult_excess_mansec: float | None = None  # 仅 ult：后 30s 实际优势 - V30(pre_diff)
    ult_win_contrib: float = 0.0  # 仅 ult：在所属团战中的反事实赢团贡献（UWC）
    fp_hit2: int = 0  # +1 先达 +2，-1 先达 -2，0 截断
    fp_hit3: int = 0  # +1 先达 +3，-1 先达 -3，0 截断


@dataclass
class Fight:
    fight_id: int
    match_name: str
    map_name: str
    start_sec: int
    end_sec: int
    duration: int
    fight_type: str  # "standard" | "zero_death_contest" | "skirmish"
    events: list[EnrichedEvent]
    # 兵力与节奏
    pre_alive1: int
    pre_alive2: int
    peak_abs_diff: int
    t1_kills: int
    t2_kills: int
    t1_ults: int
    t2_ults: int
    # 首杀 / 首死 / 先手大招
    first_blood_team: int  # 0=无击杀或1s内同步互换, 1=队1, 2=队2
    first_blood_event: EnrichedEvent | None
    first_death_player: str | None
    first_death_hero: str | None
    first_blood_player: str | None
    first_blood_hero: str | None
    simultaneous_trade: bool
    first_ult_team: int  # 0/1/2
    first_ult_event: EnrichedEvent | None
    # 空间、争夺与得分归因
    contest_sec_est: float
    has_exact_tug: bool
    frontline_start: float
    frontline_end: float
    frontline_shift: float  # >0 表示向队2推进（队1推进）
    score1_before: float
    score2_before: float
    score1_gain: float
    score2_gain: float
    net_score_gain: float  # score1_gain - score2_gain
    # 胜负判定
    winner_composite: int  # 1 / 2 / 0(平局)
    winner_kill: int
    winner_score: int
    composite_margin: float  # >0 队1胜，<0 队2胜
    # 情境标签
    tags: dict[str, str]
    # 团内逐人贡献
    player_contrib: dict[str, dict[str, Any]]
    mvp: str | None
    lvp: str | None


@dataclass
class MatchAnalysis:
    name: str
    map_name: str
    duration: int
    start_sec: int
    score1: int
    score2: int
    winner: int  # 1/2/0
    has_tug_edges: bool
    players: dict[str, dict[str, Any]]  # name -> {team, is_ai, heroes, score_contrib, push_total}
    timeline_alive: list[tuple[int, int]]  # per second (a1, a2)
    timeline_diff: list[int]  # a1 - a2
    timeline_in_contest: list[bool]
    timeline_contest_prob: list[float]
    timeline_frontline: list[float]
    timeline_score1: list[float]
    timeline_score2: list[float]
    events: list[EnrichedEvent]  # formal match events (sec >= start_sec)
    fights: list[Fight]
    # 连续无切团统计
    mansec_integral: int
    parity_kills: dict[int, int]  # team -> count
    equalizer_kills: dict[int, int]
    died_with_ult_count: dict[int, int]


def _build_timeline_and_events(
    match_name: str,
    d: dict[str, Any],
    cfg: ModelConfig,
    cal: Calibration | None = None,
) -> MatchAnalysis:
    cal = cal or Calibration()
    map_name = d.get("map") or "未知地图"
    bases = d.get("bases")
    flow = d.get("flow") or []
    raw_events = [e for e in (d.get("events") or []) if "sec" in e]
    start_sec = 30 if bases else 0

    max_flow_sec = max((pt["sec"] for pt in flow), default=0)
    max_ev_sec = max((e["sec"] for e in raw_events), default=0)
    dur = max(int(d.get("duration", 0)), max_flow_sec, max_ev_sec, start_sec + 1)

    players_meta: dict[str, dict[str, Any]] = {}
    tmap: dict[str, int] = {}
    for p in d.get("players") or []:
        name = p["name"]
        tmap[name] = int(p.get("team", 0))
        players_meta[name] = {
            "name": name,
            "team": int(p.get("team", 0)),
            "is_ai": bool(p.get("is_ai", False)),
            "score_contrib": float(p.get("score_contrib", 0)),
            "push_total": float(p.get("push_total", 0)),
            "heroes": [h["hero"] for h in (p.get("heroes") or [])],
            "hero_sec": {h["hero"]: int(h.get("sec", 0)) for h in (p.get("heroes") or [])},
        }

    # 按秒分组原始事件（保持原顺序）
    evs_by_sec: dict[int, list[dict[str, Any]]] = defaultdict(list)
    has_tug_edges = False
    for e in raw_events:
        if e["type"] == "tug":
            has_tug_edges = True
        evs_by_sec[int(e["sec"])].append(e)

    # 1. 秒级有效人数 + 大招库存 + 战线投影 + 争夺态重建
    dead_until: dict[str, int] = defaultdict(int)
    ult_charged_at: dict[str, int | None] = defaultdict(lambda: None)
    ult_charged_hero: dict[str, str | None] = defaultdict(lambda: None)
    ult_died_in_cycle: dict[str, bool] = defaultdict(bool)
    timeline_alive: list[tuple[int, int]] = []
    timeline_diff: list[int] = []
    timeline_in_contest: list[bool] = []
    timeline_frontline: list[float] = []

    cur_contest = False
    cur_frontline = 0.5
    enriched_all: list[EnrichedEvent] = []
    ev_counter = 0

    for sec in range(0, dur + 1):
        a1 = 5 - sum(1 for pn, tm in tmap.items() if tm == 1 and dead_until[pn] > sec)
        a2 = 5 - sum(1 for pn, tm in tmap.items() if tm == 2 and dead_until[pn] > sec)
        timeline_alive.append((a1, a2))
        timeline_diff.append(a1 - a2)

        cur_a1, cur_a2 = a1, a2
        for raw in evs_by_sec.get(sec, []):
            et = raw["type"]
            if et == "tug":
                st = int(raw.get("state", 0))
                cur_contest = st == 1
                p1 = float(raw.get("pool1", 0.0))
                p2 = float(raw.get("pool2", 0.0))
                if p1 + p2 > 0.1:
                    # 双方推进池比值反映战线重心
                    cur_frontline = 0.6 * cur_frontline + 0.4 * (p1 / (p1 + p2))
                if sec >= start_sec:
                    enriched_all.append(
                        EnrichedEvent(
                            idx=ev_counter,
                            sec=sec,
                            etype="tug",
                            raw=raw,
                            team=0,
                            pre_alive1=cur_a1,
                            pre_alive2=cur_a2,
                            frontline=round(cur_frontline, 3),
                        )
                    )
                    ev_counter += 1
                continue

            if et == "ult_charged":
                pn = raw.get("player")
                tm = tmap.get(pn, 0)
                if pn:
                    ult_charged_at[pn] = sec
                    ult_charged_hero[pn] = raw.get("hero")
                    ult_died_in_cycle[pn] = False
                fl = project_frontline(raw.get("pos"), bases)
                if fl is not None:
                    cur_frontline = 0.75 * cur_frontline + 0.25 * fl
                if sec >= start_sec:
                    enriched_all.append(
                        EnrichedEvent(
                            idx=ev_counter,
                            sec=sec,
                            etype="ult_charged",
                            raw=raw,
                            team=tm,
                            actor=pn,
                            actor_hero=raw.get("hero"),
                            pre_alive1=cur_a1,
                            pre_alive2=cur_a2,
                            pre_diff=(cur_a1 - cur_a2) if tm == 1 else (cur_a2 - cur_a1),
                            frontline=round(fl, 3) if fl is not None else round(cur_frontline, 3),
                        )
                    )
                    ev_counter += 1
                continue

            if et == "ult":
                pn = raw.get("player")
                tm = tmap.get(pn, 0)
                hold = None
                if pn and ult_charged_at[pn] is not None:
                    # 仅在同英雄（或未换人）时计入憋大时长
                    if ult_charged_hero[pn] in (None, raw.get("hero")):
                        hold = max(0, sec - ult_charged_at[pn])
                    ult_charged_at[pn] = None
                    ult_charged_hero[pn] = None
                    ult_died_in_cycle[pn] = False
                fl = project_frontline(raw.get("pos"), bases)
                if fl is not None:
                    cur_frontline = 0.65 * cur_frontline + 0.35 * fl
                if sec >= start_sec and tm in (1, 2):
                    pd = (cur_a1 - cur_a2) if tm == 1 else (cur_a2 - cur_a1)
                    enriched_all.append(
                        EnrichedEvent(
                            idx=ev_counter,
                            sec=sec,
                            etype="ult",
                            raw=raw,
                            team=tm,
                            actor=pn,
                            actor_hero=raw.get("hero"),
                            pre_alive1=cur_a1,
                            pre_alive2=cur_a2,
                            pre_diff=pd,
                            post_diff=pd,
                            frontline=round(fl, 3) if fl is not None else round(cur_frontline, 3),
                            ult_hold_sec=hold,
                        )
                    )
                    ev_counter += 1
                continue

            if et == "kill":
                victim = raw.get("victim")
                killer = raw.get("killer")
                vt = tmap.get(victim, 0)
                kt = (3 - vt) if vt in (1, 2) else tmap.get(killer, 0)
                fl = project_frontline(raw.get("victim_pos") or raw.get("killer_pos"), bases)
                if fl is not None:
                    cur_frontline = 0.6 * cur_frontline + 0.4 * fl
                # 若被击杀者换了英雄，清除旧英雄满大标记
                if victim and ult_charged_hero[victim] not in (None, raw.get("victim_hero")):
                    ult_charged_at[victim] = None
                    ult_charged_hero[victim] = None
                    ult_died_in_cycle[victim] = False
                had_ult = bool(victim and ult_charged_at[victim] is not None)
                had_ult_first = False
                if had_ult and victim and not ult_died_in_cycle[victim]:
                    had_ult_first = True
                    ult_died_in_cycle[victim] = True

                if sec >= start_sec and vt in (1, 2):
                    ka = cur_a1 if kt == 1 else cur_a2
                    va = cur_a2 if kt == 1 else cur_a1
                    pd = ka - va
                    dv = cal.get_dv(pd)
                    if pd == 0:
                        rtag = "parity_pick"
                    elif pd == -1:
                        rtag = "equalizer"
                    elif pd == 1:
                        rtag = "snowball"
                    elif pd >= 2:
                        rtag = "cleanup"
                    else:
                        rtag = "desperation"

                    enriched_all.append(
                        EnrichedEvent(
                            idx=ev_counter,
                            sec=sec,
                            etype="kill",
                            raw=raw,
                            team=kt,
                            victim_team=vt,
                            actor=killer,
                            actor_hero=raw.get("killer_hero"),
                            victim=victim,
                            victim_hero=raw.get("victim_hero"),
                            pre_alive1=cur_a1,
                            pre_alive2=cur_a2,
                            pre_diff=pd,
                            post_diff=pd + 1,
                            frontline=round(fl, 3) if fl is not None else round(cur_frontline, 3),
                            dv=dv,
                            role_tag=rtag,
                            died_with_ult=had_ult,
                            died_with_ult_first=had_ult_first,
                        )
                    )
                    ev_counter += 1

                if victim in tmap:
                    if dead_until[victim] <= sec:
                        if vt == 1:
                            cur_a1 = max(0, cur_a1 - 1)
                        elif vt == 2:
                            cur_a2 = max(0, cur_a2 - 1)
                    rd = respawn_duration(map_name, sec, dur) + cfg.walk_delay
                    dead_until[victim] = max(dead_until[victim], sec + rd)
                continue

        timeline_in_contest.append(cur_contest)
        timeline_frontline.append(cur_frontline)

    # 2. 秒级争夺概率与得分曲线重建（基于 30s F 采样 + 秒级人数差加权分配）
    timeline_contest_prob = [1.0 if c else 0.0 for c in timeline_in_contest]
    timeline_score1 = [0.0] * (dur + 1)
    timeline_score2 = [0.0] * (dur + 1)

    # 构建 (sec, team1, team2, contest_sec) 锚点序列
    anchors: list[tuple[int, float, float, int]] = [(0, 0.0, 0.0, 0)]
    for pt in flow:
        anchors.append((int(pt["sec"]), float(pt["team1"]), float(pt["team2"]), int(pt.get("contest_sec", 0))))
    end_s1 = float((d.get("score") or {}).get("team1", anchors[-1][1]))
    end_s2 = float((d.get("score") or {}).get("team2", anchors[-1][2]))
    if dur > anchors[-1][0]:
        anchors.append((dur, end_s1, end_s2, 0))

    for (t0, s1_0, s2_0, _), (t1, s1_1, s2_1, csec) in zip(anchors, anchors[1:]):
        span = max(1, t1 - t0)
        ds1 = max(0.0, s1_1 - s1_0)
        ds2 = max(0.0, s2_1 - s2_0)
        c_prob = min(1.0, max(0.0, csec / float(span)))
        # 权重：队1得分按 max(0, diff) 分配，若无正 diff 则均匀分配
        w1 = [max(0.0, float(timeline_diff[min(s, dur)])) if not timeline_in_contest[min(s, dur)] else 0.0 for s in range(t0, min(t1, dur))]
        w2 = [max(0.0, float(-timeline_diff[min(s, dur)])) if not timeline_in_contest[min(s, dur)] else 0.0 for s in range(t0, min(t1, dur))]
        sw1 = sum(w1)
        sw2 = sum(w2)
        acc1, acc2 = s1_0, s2_0
        for i, s in enumerate(range(t0, min(t1, dur))):
            if not has_tug_edges:
                timeline_contest_prob[s] = c_prob
            timeline_score1[s] = acc1
            timeline_score2[s] = acc2
            acc1 += ds1 * (w1[i] / sw1 if sw1 > 0 else 1.0 / len(w1))
            acc2 += ds2 * (w2[i] / sw2 if sw2 > 0 else 1.0 / len(w2))
        if t1 <= dur:
            timeline_score1[t1] = s1_1
            timeline_score2[t1] = s2_1

    # 3. 回填前瞻指标：击杀首达吸收概率 + 大招直接击杀/超额人·秒收益
    prefix_diff = [0]
    for x in timeline_diff:
        prefix_diff.append(prefix_diff[-1] + x)

    kills_only = [e for e in enriched_all if e.etype == "kill"]
    H = cfg.value_horizon
    for ev in enriched_all:
        if ev.etype == "kill":
            hit2, hit3 = 0, 0
            for u in range(ev.sec + 1, min(dur + 1, ev.sec + 90)):
                du = timeline_diff[u] if ev.team == 1 else -timeline_diff[u]
                if hit2 == 0:
                    if du >= 2:
                        hit2 = 1
                    elif du <= -2:
                        hit2 = -1
                if hit3 == 0:
                    if du >= 3:
                        hit3 = 1
                    elif du <= -3:
                        hit3 = -1
                if hit2 != 0 and hit3 != 0:
                    break
            ev.fp_hit2 = hit2
            ev.fp_hit3 = hit3
        elif ev.etype == "ult":
            # 10s 内直接击杀与本队净击杀
            dk = 0
            nk = 0
            for k in kills_only:
                if k.sec < ev.sec:
                    continue
                if k.sec > ev.sec + cfg.ult_direct_window:
                    break
                if k.actor == ev.actor:
                    dk += 1
                nk += 1 if k.team == ev.team else -1
            ev.ult_direct_kills = dk
            ev.ult_team_net_k10 = nk
            if ev.sec + H <= dur:
                fut = prefix_diff[ev.sec + H] - prefix_diff[ev.sec]
                if ev.team == 2:
                    fut = -fut
                ev.ult_excess_mansec = round(fut - cal.get_v30(ev.pre_diff), 2)

    # 4. 统计无切团指标
    mansec_integral = sum(timeline_diff[start_sec : dur + 1])
    parity_kills = {1: 0, 2: 0}
    equalizer_kills = {1: 0, 2: 0}
    died_with_ult_count = {1: 0, 2: 0}
    for ev in kills_only:
        if ev.pre_diff == 0:
            parity_kills[ev.team] += 1
        elif ev.pre_diff == -1:
            equalizer_kills[ev.team] += 1
        if ev.died_with_ult and ev.victim_team in (1, 2):
            died_with_ult_count[ev.victim_team] += 1

    s1_final = int((d.get("score") or {}).get("team1", 0))
    s2_final = int((d.get("score") or {}).get("team2", 0))
    winner = 1 if s1_final > s2_final else (2 if s2_final > s1_final else 0)

    ma = MatchAnalysis(
        name=match_name,
        map_name=map_name,
        duration=dur,
        start_sec=start_sec,
        score1=s1_final,
        score2=s2_final,
        winner=winner,
        has_tug_edges=has_tug_edges,
        players=players_meta,
        timeline_alive=timeline_alive,
        timeline_diff=timeline_diff,
        timeline_in_contest=timeline_in_contest,
        timeline_contest_prob=timeline_contest_prob,
        timeline_frontline=timeline_frontline,
        timeline_score1=timeline_score1,
        timeline_score2=timeline_score2,
        events=enriched_all,
        fights=[],
        mansec_integral=mansec_integral,
        parity_kills=parity_kills,
        equalizer_kills=equalizer_kills,
        died_with_ult_count=died_with_ult_count,
    )
    ma.fights = segment_fights(ma, cfg, cal, flow)
    return ma


def segment_fights(
    ma: MatchAnalysis,
    cfg: ModelConfig,
    cal: Calibration,
    flow: list[dict[str, Any]],
) -> list[Fight]:
    """状态机融合团战划分：静默硬切 + 均势波次重置切分 + 零阵亡高争夺团合成。"""
    combat_evs = [e for e in ma.events if e.etype in ("kill", "ult", "tug")]
    raw_groups: list[tuple[str, int, int, list[EnrichedEvent]]] = []

    def _has_sustained_parity_reset(t_prev: int, t_cur: int) -> bool:
        """检查 (t_prev, t_cur) 内是否出现持续 >= hold 秒的均势重置（至少 4v4 或 5v5）。"""
        hold = 0
        for s in range(t_prev + 1, min(t_cur + 1, ma.duration + 1)):
            a1, a2 = ma.timeline_alive[s]
            if a1 == a2 and a1 >= 4:
                hold += 1
                if hold >= cfg.wave_reset_hold_sec:
                    return True
            else:
                hold = 0
        return False

    def _in_exact_contest_span(t_prev: int, t_cur: int) -> bool:
        if not ma.has_tug_edges:
            return False
        return any(ma.timeline_in_contest[s] for s in range(t_prev, min(t_cur + 1, ma.duration + 1)))

    # 1. 按状态机切分 K/U/T 事件流
    cur_evs: list[EnrichedEvent] = []
    cur_kills = 0
    cur_peak_abs = 0
    cur_min_side = 5

    for ev in combat_evs:
        if not cur_evs:
            # 忽略孤立的离开争夺事件作为起点
            if ev.etype == "tug" and int(ev.raw.get("state", 0)) == 0:
                continue
            cur_evs = [ev]
            cur_kills = 1 if ev.etype == "kill" else 0
            cur_peak_abs = abs(ev.post_diff) if ev.etype == "kill" else abs(ev.pre_diff)
            cur_min_side = min(ev.pre_alive1, ev.pre_alive2)
            continue

        prev_ev = cur_evs[-1]
        dt = ev.sec - prev_ev.sec
        cur_dur = prev_ev.sec - cur_evs[0].sec
        in_contest_span = _in_exact_contest_span(prev_ev.sec, ev.sec)

        # 切分条件 A：非争夺态下长时间静默
        split_quiet = (dt > cfg.max_quiet_sec) and (not in_contest_span)

        # 切分条件 B1：均势波次重置（破解 60~400s 巨型连绵团）
        has_decisive_phase = (cur_kills >= cfg.wave_min_kills and (cur_peak_abs >= 2 or cur_dur >= cfg.wave_min_dur))
        split_wave = (
            has_decisive_phase
            and dt >= cfg.wave_reset_quiet_sec
            and _has_sustained_parity_reset(prev_ev.sec, ev.sec)
        )

        # 切分条件 B2：决胜后重整再开（即使未完全回到 5v5，但经历 >= 8s 停火且兵力低谷已显著恢复返场）
        cur_side_now = min(ev.pre_alive1, ev.pre_alive2)
        split_reengage = (
            has_decisive_phase
            and (not in_contest_span)
            and dt >= cfg.wave_reengage_quiet_sec
            and (cur_side_now >= 4 or (cur_side_now - cur_min_side) >= 2)
        )

        # 切分条件 C：存在精确 T 日志时，上一波已离开争夺 >= 5s 且当前重新进入争夺
        split_tug_reenter = (
            ma.has_tug_edges
            and ev.etype == "tug"
            and int(ev.raw.get("state", 0)) == 1
            and dt >= 5
            and (not _in_exact_contest_span(prev_ev.sec, ev.sec - 1))
            and (cur_kills >= 1 or cur_dur >= 6)
        )

        if split_quiet or split_wave or split_reengage or split_tug_reenter:
            raw_groups.append(("events", cur_evs[0].sec, cur_evs[-1].sec, cur_evs))
            if ev.etype == "tug" and int(ev.raw.get("state", 0)) == 0:
                cur_evs = []
                cur_kills = 0
                cur_peak_abs = 0
                cur_min_side = 5
            else:
                cur_evs = [ev]
                cur_kills = 1 if ev.etype == "kill" else 0
                cur_peak_abs = abs(ev.post_diff) if ev.etype == "kill" else abs(ev.pre_diff)
                cur_min_side = min(ev.pre_alive1, ev.pre_alive2)
        else:
            cur_evs.append(ev)
            if ev.etype == "kill":
                cur_kills += 1
                cur_peak_abs = max(cur_peak_abs, abs(ev.post_diff))
                post_min = min(ev.pre_alive1 - (1 if ev.victim_team == 1 else 0), ev.pre_alive2 - (1 if ev.victim_team == 2 else 0))
                cur_min_side = min(cur_min_side, max(0, post_min))

    if cur_evs:
        raw_groups.append(("events", cur_evs[0].sec, cur_evs[-1].sec, cur_evs))

    # 2. 零阵亡高争夺团合成（处理历史无 T 日志中的 0-kill 高争夺窗口，如 斗兽场 420-450s / 埃斯佩兰萨 300-330s）
    if not ma.has_tug_edges and flow:
        for i in range(1, len(flow)):
            prev, cur = flow[i - 1], flow[i]
            t0, t1 = int(prev["sec"]), int(cur["sec"])
            if t1 - t0 != 30 or t0 < ma.start_sec:
                continue
            csec = int(cur.get("contest_sec", 0))
            if csec < cfg.zero_death_contest_sec:
                continue
            # 若该 30s 窗口内没有任何已划分的团战覆盖（或仅覆盖 <5s），则合成为零阵亡争夺团
            covered = any(not (g_end < t0 + 3 or g_start > t1 - 3) for _, g_start, g_end, _ in raw_groups)
            if not covered:
                raw_groups.append(("zero_death_contest", t0, t1, []))

    raw_groups.sort(key=lambda x: x[1])

    # 3. 逐团构造 Fight 对象与微观指标
    fights: list[Fight] = []
    for idx, (g_kind, t_start, t_end, g_evs) in enumerate(raw_groups):
        # 剔除完全无击杀、无大招、且非高争夺的极短噪音（如孤立的 1s T 抖动）
        kills = [e for e in g_evs if e.etype == "kill"]
        ults = [e for e in g_evs if e.etype == "ult"]
        if g_kind != "zero_death_contest" and len(kills) == 0 and len(ults) == 0:
            if t_end - t_start < 5:
                continue

        next_start = raw_groups[idx + 1][1] if (idx + 1 < len(raw_groups)) else ma.duration
        attr_end = min(ma.duration, max(t_end, min(next_start, t_end + cfg.post_fight_score_tail)))

        pre_a1, pre_a2 = ma.timeline_alive[min(t_start, ma.duration)]
        t1_k = sum(1 for e in kills if e.team == 1)
        t2_k = sum(1 for e in kills if e.team == 2)
        t1_u = sum(1 for e in ults if e.team == 1)
        t2_u = sum(1 for e in ults if e.team == 2)

        peak_abs = max(
            (abs(ma.timeline_diff[s]) for s in range(t_start, min(t_end + 1, ma.duration + 1))),
            default=0,
        )

        # 首杀 / 首死（检查 1s 内同步互换）
        fb_team = 0
        fb_ev = None
        sim_trade = False
        fb_player = fb_hero = fd_player = fd_hero = None
        if kills:
            k0 = kills[0]
            # 检查是否存在与 k0 间隔 <= 1s 的反向击杀（同步 1换1）
            opp_same = [e for e in kills[1:] if e.sec - k0.sec <= 1 and e.team != k0.team]
            if opp_same:
                sim_trade = True
                fb_team = 0
            else:
                fb_team = k0.team
                fb_ev = k0
                fb_player, fb_hero = k0.actor, k0.actor_hero
                fd_player, fd_hero = k0.victim, k0.victim_hero

        # 先手大招
        fu_team = ults[0].team if ults else 0
        fu_ev = ults[0] if ults else None

        # 争夺秒、战线位移与得分归因
        c_est = sum(ma.timeline_contest_prob[s] for s in range(t_start, min(t_end + 1, ma.duration + 1)))
        fl_start = ma.timeline_frontline[min(t_start, ma.duration)]
        fl_end = ma.timeline_frontline[min(attr_end, ma.duration)]
        fl_shift = round(fl_end - fl_start, 3)

        s1_before = ma.timeline_score1[min(t_start, ma.duration)]
        s2_before = ma.timeline_score2[min(t_start, ma.duration)]
        s1_gain = round(max(0.0, ma.timeline_score1[attr_end] - s1_before), 1)
        s2_gain = round(max(0.0, ma.timeline_score2[attr_end] - s2_before), 1)
        net_s = round(s1_gain - s2_gain, 1)

        # 胜负判定：
        # 1) 纯人头胜负
        w_kill = 1 if t1_k > t2_k else (2 if t2_k > t1_k else 0)
        # 2) 纯得分胜负（净差 >= 8 分视为有效得分胜）
        w_score = 1 if net_s >= 8.0 else (2 if net_s <= -8.0 else 0)
        # 3) 复合胜负：结合净得分（每 25 分 ≈ 1 人头）、人头差、大招省用（少交 1 大招 ≈ +0.55 分）与战线推进
        # 零阵亡团中，净得分 + 省大招经济 + 战线推进直接裁决胜负！
        ult_eco_t1 = t2_u - t1_u  # >0 表示队1更省大招
        comp_margin = round((t1_k - t2_k) * 1.0 + (net_s / 25.0) + ult_eco_t1 * 0.55 + fl_shift * 2.0, 2)
        if comp_margin >= 0.45:
            w_comp = 1
        elif comp_margin <= -0.45:
            w_comp = 2
        else:
            w_comp = w_kill if w_kill != 0 else w_score

        # 团战类型分类
        if len(kills) == 0:
            ftype = "zero_death_contest"
        elif len(kills) == 1 and len(ults) == 0 and (t_end - t_start) <= 3:
            ftype = "skirmish"
        else:
            ftype = "standard"

        # 情境标签（从队1视角与对称双边视角供宏观查询）
        tags: dict[str, str] = {}
        # 兵力态势
        if pre_a1 == 5 and pre_a2 == 5:
            tags["manpower"] = "even_5v5"
        elif pre_a1 == pre_a2:
            tags["manpower"] = "even_partial"
        else:
            tags["manpower"] = "asymmetric"

        # 大招格局
        tot_u = t1_u + t2_u
        if tot_u == 0:
            tags["ult_pattern"] = "dry_0v0"
        elif tot_u >= 4:
            tags["ult_pattern"] = "heavy_ult_4+"
        elif t1_u == t2_u:
            tags["ult_pattern"] = "ult_even"
        else:
            tags["ult_pattern"] = "ult_asymmetric"

        # 战局分差
        sdiff = s1_before - s2_before
        if max(s1_before, s2_before) >= 800:
            tags["stage"] = "clutch_800+"
        elif abs(sdiff) <= 100:
            tags["stage"] = "close_score"
        else:
            tags["stage"] = "one_sided_score"

        # 战线区域
        if fl_start < 0.40:
            tags["zone"] = "team1_half"
        elif fl_start > 0.60:
            tags["zone"] = "team2_half"
        else:
            tags["zone"] = "midfield"

        # 4. 计算本团大招反事实赢团贡献（UWC）与逐人团战贡献（FIS）
        # 对每一方（tm=1, 2）：对比「实际交了 u_tm 个大招」与「少交 1 个大招」的基准赢团率差 + 实际胜负残差归因
        for u_ev in ults:
            tm = u_ev.team
            own_pre_d = (pre_a1 - pre_a2) if tm == 1 else (pre_a2 - pre_a1)
            own_u = t1_u if tm == 1 else t2_u
            opp_u = t2_u if tm == 1 else t1_u
            # 若没有交出我方大招时的基准赢团率 vs 当前大招格局下的基准赢团率
            p_without = cal.predict_fight_wr(own_pre_d, 0 - opp_u)
            p_with = cal.predict_fight_wr(own_pre_d, own_u - opp_u)
            actual_y = 1.0 if w_comp == tm else (0.5 if w_comp == 0 else 0.0)
            # 队内多大招时，按各次开大的直接影响（direct_kills + 超额人秒）加权分摊本队大招群贡献
            # 先算基础 Shapley 增量：50% 期望边际提升 + 50% 实际胜负超额兑现（保证胜团正贡献、败团空大负惩罚）
            raw_share = (p_with - p_without) / max(1, own_u)
            realized_delta = (actual_y - p_without) / max(1, own_u)
            # 结合个人直接击杀微调（不改变全队和）
            uwc = 0.35 * raw_share + 0.65 * realized_delta
            u_ev.ult_win_contrib = round(uwc, 4)

        # 团内逐人贡献表（FIS：以“等效人·秒”量纲统一：击杀 +ΔV，阵亡 -ΔV，大招 +0.35*超额人秒或 +25*UWC）
        p_contrib: dict[str, dict[str, Any]] = {}

        def _ensure_p(pname: str, pteam: int, phero: str | None) -> dict[str, Any]:
            if pname not in p_contrib:
                meta = ma.players.get(pname, {})
                p_contrib[pname] = {
                    "player": pname,
                    "team": pteam,
                    "is_ai": meta.get("is_ai", False),
                    "hero": phero or (meta.get("heroes") or ["?"])[0],
                    "kills": 0,
                    "deaths": 0,
                    "ults": 0,
                    "first_blood": 0,
                    "first_death": 0,
                    "parity_kills": 0,
                    "equalizer_kills": 0,
                    "died_with_ult": 0,
                    "kill_dv": 0.0,
                    "death_dv": 0.0,
                    "ult_contrib_val": 0.0,
                    "ult_win_contrib": 0.0,
                    "fis": 0.0,
                }
            return p_contrib[pname]

        for k in kills:
            if k.actor:
                rec = _ensure_p(k.actor, k.team, k.actor_hero)
                rec["kills"] += 1
                rec["kill_dv"] = round(rec["kill_dv"] + k.dv, 2)
                if k.pre_diff == 0:
                    rec["parity_kills"] += 1
                elif k.pre_diff == -1:
                    rec["equalizer_kills"] += 1
                if fb_ev is not None and k.idx == fb_ev.idx:
                    rec["first_blood"] = 1
            if k.victim:
                rec = _ensure_p(k.victim, k.victim_team, k.victim_hero)
                rec["deaths"] += 1
                rec["death_dv"] = round(rec["death_dv"] + k.dv, 2)
                if k.died_with_ult:
                    rec["died_with_ult"] += 1
                if fb_ev is not None and k.idx == fb_ev.idx:
                    rec["first_death"] = 1

        for u in ults:
            if u.actor:
                rec = _ensure_p(u.actor, u.team, u.actor_hero)
                rec["ults"] += 1
                rec["ult_win_contrib"] = round(rec["ult_win_contrib"] + u.ult_win_contrib, 4)
                # 将大招赢团贡献折算到与 ΔV 同量纲（100% 赢团翻盘 ≈ 30 人·秒）
                u_val = u.ult_win_contrib * 30.0
                rec["ult_contrib_val"] = round(rec["ult_contrib_val"] + u_val, 2)

        for rec in p_contrib.values():
            rec["fis"] = round(rec["kill_dv"] - rec["death_dv"] + rec["ult_contrib_val"], 2)

        mvp = max(p_contrib.values(), key=lambda r: r["fis"])["player"] if p_contrib else None
        lvp = min(p_contrib.values(), key=lambda r: r["fis"])["player"] if p_contrib else None

        fights.append(
            Fight(
                fight_id=len(fights) + 1,
                match_name=ma.name,
                map_name=ma.map_name,
                start_sec=t_start,
                end_sec=t_end,
                duration=max(1, t_end - t_start),
                fight_type=ftype,
                events=g_evs,
                pre_alive1=pre_a1,
                pre_alive2=pre_a2,
                peak_abs_diff=peak_abs,
                t1_kills=t1_k,
                t2_kills=t2_k,
                t1_ults=t1_u,
                t2_ults=t2_u,
                first_blood_team=fb_team,
                first_blood_event=fb_ev,
                first_death_player=fd_player,
                first_death_hero=fd_hero,
                first_blood_player=fb_player,
                first_blood_hero=fb_hero,
                simultaneous_trade=sim_trade,
                first_ult_team=fu_team,
                first_ult_event=fu_ev,
                contest_sec_est=round(c_est, 1),
                has_exact_tug=ma.has_tug_edges,
                frontline_start=round(fl_start, 3),
                frontline_end=round(fl_end, 3),
                frontline_shift=fl_shift,
                score1_before=round(s1_before, 1),
                score2_before=round(s2_before, 1),
                score1_gain=s1_gain,
                score2_gain=s2_gain,
                net_score_gain=net_s,
                winner_composite=w_comp,
                winner_kill=w_kill,
                winner_score=w_score,
                composite_margin=comp_margin,
                tags=tags,
                player_contrib=p_contrib,
                mvp=mvp,
                lvp=lvp,
            )
        )

    return fights


def calibrate_corpus(matches_raw: list[tuple[str, dict[str, Any]]], cfg: ModelConfig) -> Calibration:
    """两阶段数据驱动校准：先重建时间线估计 V_30(d)/ΔV/斜率，再初步切团估计条件基准赢团率表。"""
    if len(matches_raw) < 5:
        return Calibration(n_matches=len(matches_raw))

    # 第一阶段：用默认参数重建时间线，估计对称化 V_30(d)、κ 与大招超额收益
    base_cal = Calibration()
    prelim: list[MatchAnalysis] = []
    sym_v30: dict[int, list[float]] = defaultdict(list)
    ult_exc: dict[int, list[float]] = defaultdict(list)
    xs_adiff: list[float] = []
    ys_ds: list[float] = []
    H = cfg.value_horizon

    for name, d in matches_raw:
        ma = _build_timeline_and_events(name, d, cfg, base_cal)
        prelim.append(ma)
        ps = [0]
        for x in ma.timeline_diff:
            ps.append(ps[-1] + x)
        for s in range(ma.start_sec, ma.duration - H):
            fut = ps[s + H] - ps[s]
            cur = ma.timeline_diff[s]
            sym_v30[cur].append(fut)
            sym_v30[-cur].append(-fut)
        flow = d.get("flow") or []
        for i in range(1, len(flow)):
            prev, cur = flow[i - 1], flow[i]
            t0, t1 = int(prev["sec"]), int(cur["sec"])
            if t1 - t0 != 30 or t0 < ma.start_sec or t1 > ma.duration:
                continue
            ds = (cur["team1"] - prev["team1"]) - (cur["team2"] - prev["team2"])
            xs_adiff.append(sum(ma.timeline_diff[t0:t1]) / 30.0)
            ys_ds.append(float(ds))

    v30 = dict(DEFAULT_V30)
    for dval in range(-5, 6):
        if len(sym_v30[dval]) >= 20:
            v30[dval] = round(statistics.mean(sym_v30[dval]), 3)
    dv = {dval: round(max(0.5, v30[dval + 1] - v30[dval]), 3) for dval in range(-5, 5)}

    r2 = 0.0
    pts_per_ms = DEFAULT_PTS_PER_MANSEC
    if len(xs_adiff) >= 10:
        mx, my = statistics.mean(xs_adiff), statistics.mean(ys_ds)
        vx = sum((x - mx) ** 2 for x in xs_adiff)
        vy = sum((y - my) ** 2 for y in ys_ds)
        cov = sum((x - mx) * (y - my) for x, y in zip(xs_adiff, ys_ds))
        if vx > 0 and vy > 0:
            r = cov / math.sqrt(vx * vy)
            r2 = round(r * r, 4)
            pts_per_ms = round((cov / vx) / 30.0, 3)

    # 估计条件大招超额收益与基准团战胜率表（对称化两队视角）
    wr_buckets: dict[tuple[int, int], list[float]] = defaultdict(list)
    u_adv_buckets: dict[int, list[float]] = defaultdict(list)
    for ma in prelim:
        ps = [0]
        for x in ma.timeline_diff:
            ps.append(ps[-1] + x)
        for ev in ma.events:
            if ev.etype == "ult" and ev.sec + H <= ma.duration:
                fut = ps[ev.sec + H] - ps[ev.sec]
                if ev.team == 2:
                    fut = -fut
                d_pre = max(-4, min(4, ev.pre_diff))
                ult_exc[d_pre].append(fut - v30.get(d_pre, 0.0))
        for f in ma.fights:
            for tm in (1, 2):
                pd = (f.pre_alive1 - f.pre_alive2) if tm == 1 else (f.pre_alive2 - f.pre_alive1)
                ud = (f.t1_ults - f.t2_ults) if tm == 1 else (f.t2_ults - f.t1_ults)
                y = 1.0 if f.winner_composite == tm else (0.5 if f.winner_composite == 0 else 0.0)
                wr_buckets[(max(-2, min(2, pd)), max(-2, min(2, ud)))].append(y)
                u_adv_buckets[max(-2, min(2, ud))].append(y)

    ult_excess_by_d = dict(DEFAULT_ULT_EXCESS)
    for dval in range(-4, 5):
        if len(ult_exc[dval]) >= 15:
            ult_excess_by_d[dval] = round(statistics.mean(ult_exc[dval]), 2)

    base_wr: dict[tuple[int, int], float] = {}
    for key, vals in wr_buckets.items():
        if len(vals) >= 12:
            base_wr[key] = round(statistics.mean(vals), 4)

    global_u_wr = {k: round(statistics.mean(v), 4) for k, v in u_adv_buckets.items() if len(v) >= 10}

    return Calibration(
        v30=v30,
        dv=dv,
        pts_per_mansec=pts_per_ms,
        ult_excess_by_d=ult_excess_by_d,
        base_fight_wr=base_wr,
        global_ult_adv_wr=global_u_wr,
        n_matches=len(matches_raw),
        r2_mansec_vs_score=r2,
    )


def analyze_corpus(
    matches_raw: list[tuple[str, dict[str, Any]]],
    cfg: ModelConfig | None = None,
    cal: Calibration | None = None,
) -> tuple[list[MatchAnalysis], Calibration]:
    cfg = cfg or ModelConfig()
    cal = cal or calibrate_corpus(matches_raw, cfg)
    analyses = [_build_timeline_and_events(name, d, cfg, cal) for name, d in matches_raw]
    return analyses, cal


def _pct(num: float, den: float) -> float:
    return round(100.0 * num / den, 1) if den > 0 else 0.0


def _mean(vals: list[float]) -> float:
    return round(statistics.mean(vals), 2) if vals else 0.0


def summarize_macro(
    analyses: list[MatchAnalysis],
    cal: Calibration,
    human_only: bool = False,
) -> dict[str, Any]:
    """宏观全景聚合：整体团战特征、各情境赢团率、大招专项、英雄榜、玩家榜、无切团等价检验。"""
    all_fights = [f for ma in analyses for f in ma.fights]
    n_matches = len(analyses)
    n_fights = len(all_fights)
    durs = [f.duration for f in all_fights]
    kcounts = [f.t1_kills + f.t2_kills for f in all_fights]
    ucounts = [f.t1_ults + f.t2_ults for f in all_fights]
    zero_death_fights = [f for f in all_fights if f.fight_type == "zero_death_contest"]
    mega_fights = [f for f in all_fights if f.duration >= 60 or (f.t1_kills + f.t2_kills) >= 12]

    # 1. 各种情况下的赢团率（双边对称团队视角：每场团战从队1和队2各观察一次，避免队1真人偏置）
    # 结构：category -> condition_name -> [wins, draws, losses]
    situations: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))

    def _add_sit(cat: str, key: str, win_team: int, own_team: int) -> None:
        arr = situations[cat][key]
        if win_team == own_team:
            arr[0] += 1
        elif win_team == 0:
            arr[1] += 1
        else:
            arr[2] += 1

    # 专门统计：真人所在队 vs 全AI队
    for ma in analyses:
        hu_teams = {p["team"] for p in ma.players.values() if not p["is_ai"]}
        for f in ma.fights:
            w = f.winner_composite
            for tm in (1, 2):
                opp = 3 - tm
                own_a = f.pre_alive1 if tm == 1 else f.pre_alive2
                opp_a = f.pre_alive2 if tm == 1 else f.pre_alive1
                own_u = f.t1_ults if tm == 1 else f.t2_ults
                opp_u = f.t2_ults if tm == 1 else f.t1_ults
                own_s = f.score1_before if tm == 1 else f.score2_before
                opp_s = f.score2_before if tm == 1 else f.score1_before
                # 从己方视角的战线位置：0=己方重生点，1=敌方重生点
                own_fl = f.frontline_start if tm == 1 else (1.0 - f.frontline_start)

                # A. 首杀/首死维度
                if f.fight_type == "zero_death_contest":
                    _add_sit("首杀与开局", "零阵亡争夺团", w, tm)
                elif f.simultaneous_trade:
                    _add_sit("首杀与开局", "1秒同步互换(1v1)", w, tm)
                elif f.first_blood_team == tm:
                    _add_sit("首杀与开局", "拿到首杀 (FB)", w, tm)
                    if own_a == opp_a:
                        _add_sit("首杀与开局", "均势拿到首杀 (d=0 FB)", w, tm)
                elif f.first_blood_team == opp:
                    _add_sit("首杀与开局", "己方首死 (FD翻盘率)", w, tm)
                    if own_a == opp_a:
                        _add_sit("首杀与开局", "均势己方首死 (d=0 FD)", w, tm)

                # B. 开团兵力维度
                if own_a == 5 and opp_a == 5:
                    _add_sit("开团兵力", "满编 5v5 均势", w, tm)
                elif own_a == opp_a:
                    _add_sit("开团兵力", "残编均势 (4v4/3v3)", w, tm)
                elif own_a - opp_a == 1:
                    _add_sit("开团兵力", "人数领先 +1", w, tm)
                elif own_a - opp_a >= 2:
                    _add_sit("开团兵力", "人数领先 +2及以上", w, tm)
                elif own_a - opp_a == -1:
                    _add_sit("开团兵力", "人数劣势 -1 接团", w, tm)
                else:
                    _add_sit("开团兵力", "人数劣势 -2及以上", w, tm)

                # C. 大招投入维度
                u_diff = own_u - opp_u
                if own_u == 0 and opp_u == 0:
                    _add_sit("大招投入", "0v0 干拉团 (Dry Fight)", w, tm)
                elif u_diff == 0:
                    lbl = f"{own_u}v{opp_u}" if own_u <= 2 else "3v3及以上"
                    _add_sit("大招投入", f"等量大招互搏 ({lbl})", w, tm)
                elif u_diff == 1:
                    _add_sit("大招投入", "大招多交 +1", w, tm)
                elif u_diff >= 2:
                    _add_sit("大招投入", "大招多交 +2及以上", w, tm)
                elif u_diff == -1:
                    _add_sit("大招投入", "大招少交 -1 (省大/反打)", w, tm)
                else:
                    _add_sit("大招投入", "大招少交 -2及以上 (极省大)", w, tm)

                if own_u >= 1:
                    _add_sit("大招时机", "本团己方开过大招", w, tm)
                if f.first_ult_team == tm:
                    _add_sit("大招时机", "先手开大方", w, tm)
                elif f.first_ult_team == opp and own_u >= 1:
                    _add_sit("大招时机", "后手反制开大方", w, tm)
                elif f.first_ult_team == opp and own_u == 0:
                    _add_sit("大招时机", "对面开大我方干拉反打", w, tm)

                # D. 比分压力维度
                if max(own_s, opp_s) >= 800:
                    _add_sit("战局压力", "决胜局 (>=800分 Clutch)", w, tm)
                elif own_s - opp_s > 100:
                    _add_sit("战局压力", "大比分领先 (>+100)", w, tm)
                elif own_s - opp_s < -100:
                    _add_sit("战局压力", "大比分落后 (<-100)", w, tm)
                else:
                    _add_sit("战局压力", "胶着比分 (±100)", w, tm)

                # E. 空间半场维度
                if own_fl < 0.42:
                    _add_sit("战线空间", "己方半场防守团", w, tm)
                elif own_fl > 0.58:
                    _add_sit("战线空间", "敌方半场压制团", w, tm)
                else:
                    _add_sit("战线空间", "中线拉锯团", w, tm)

                # F. 真人 vs 全AI
                if tm in hu_teams and opp not in hu_teams:
                    _add_sit("阵容构成", "含真人方 vs 纯AI方", w, tm)
                elif tm not in hu_teams and opp in hu_teams:
                    _add_sit("阵容构成", "纯AI方 vs 含真人方", w, tm)

    # 格式化情境表
    situation_summary: dict[str, list[dict[str, Any]]] = {}
    for cat, buckets in situations.items():
        rows = []
        for k, (w, dr, l) in buckets.items():
            tot = w + dr + l
            dec = w + l
            rows.append({
                "condition": k,
                "n": tot,
                "wins": w,
                "draws": dr,
                "losses": l,
                "win_rate": _pct(w, dec),
                "win_rate_incl_draw": _pct(w + 0.5 * dr, tot),
            })
        rows.sort(key=lambda r: -r["n"])
        situation_summary[cat] = rows

    # 2. 无切团连续模型等价指标（全量验证）
    all_kills = [e for ma in analyses for e in ma.events if e.etype == "kill"]
    all_ults = [e for ma in analyses for e in ma.events if e.etype == "ult"]
    par_k = [e for e in all_kills if e.pre_diff == 0]
    eq_k = [e for e in all_kills if e.pre_diff == -1]
    fp2_par_w = sum(1 for e in par_k if e.fp_hit2 == 1)
    fp2_par_l = sum(1 for e in par_k if e.fp_hit2 == -1)
    fp3_par_w = sum(1 for e in par_k if e.fp_hit3 == 1)
    fp3_par_l = sum(1 for e in par_k if e.fp_hit3 == -1)

    # 匹配级 R^2：净赢团数 vs 终局净胜分
    s_diffs = [ma.score1 - ma.score2 for ma in analyses]
    fw_diffs = [
        sum(1 if f.winner_composite == 1 else (-1 if f.winner_composite == 2 else 0) for f in ma.fights)
        for ma in analyses
    ]
    ms_diffs = [ma.mansec_integral for ma in analyses]

    def _r2(xs: list[float], ys: list[float]) -> float:
        if len(xs) < 3:
            return 0.0
        mx, my = statistics.mean(xs), statistics.mean(ys)
        vx = sum((x - mx) ** 2 for x in xs)
        vy = sum((y - my) ** 2 for y in ys)
        if vx <= 0 or vy <= 0:
            return 0.0
        r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy)
        return round(r * r, 4)

    # 3. 英雄维度 & 玩家维度宏观聚合
    def _new_entity() -> dict[str, Any]:
        return {
            "matches": set(),
            "play_sec": 0,
            "fights_seen": 0,
            "fights_won": 0,
            "fights_decisive": 0,
            "kills": 0,
            "deaths": 0,
            "fb": 0,
            "fb_wins": 0,
            "fb_dec": 0,
            "fd": 0,
            "fd_wins": 0,
            "fd_dec": 0,
            "parity_k": 0,
            "parity_d": 0,
            "equalizer_k": 0,
            "cleanup_k": 0,
            "kill_dv": 0.0,
            "death_dv": 0.0,
            "fis_sum": 0.0,
            "mvp_count": 0,
            "lvp_count": 0,
            "loss_survive": 0,
            "loss_fights": 0,
            # 大招专项
            "ults": 0,
            "ult_fights": 0,
            "ult_fight_wins": 0,
            "ult_fight_dec": 0,
            "ult_open_n": 0,
            "ult_open_wins": 0,
            "ult_disadv_n": 0,
            "ult_disadv_wins": 0,
            "ult_direct_k": 0,
            "ult_net_k10": [],
            "ult_excess_ms": [],
            "ult_uwc_sum": 0.0,
            "ult_hold_secs": [],
            "died_with_ult": 0,
            "died_with_ult_cycle": 0,
            "ult_charged_cnt": 0,
        }

    hero_stats: dict[str, dict[str, Any]] = defaultdict(_new_entity)
    player_stats: dict[str, dict[str, Any]] = defaultdict(_new_entity)

    for ma in analyses:
        # 累计上场时长与参局数
        for pn, pm in ma.players.items():
            if human_only and pm["is_ai"]:
                continue
            ps = player_stats[pn]
            ps["matches"].add(ma.name)
            ps["is_ai"] = pm["is_ai"]
            for h, hsec in pm["hero_sec"].items():
                ps["play_sec"] += hsec
                hs = hero_stats[h]
                hs["matches"].add(ma.name)
                hs["play_sec"] += hsec

        # 统计充能满事件
        for ev in ma.events:
            if ev.etype == "ult_charged":
                pm = ma.players.get(ev.actor or "", {})
                if human_only and pm.get("is_ai", True):
                    continue
                if ev.actor:
                    player_stats[ev.actor]["ult_charged_cnt"] += 1
                if ev.actor_hero:
                    hero_stats[ev.actor_hero]["ult_charged_cnt"] += 1

        # 逐团归因到英雄与玩家
        for f in ma.fights:
            # 统计每位在本团出场（或有事件）的玩家
            # 玩家活跃英雄映射：优先取团内事件英雄，其次取该局主用英雄
            fight_player_hero: dict[str, str] = {}
            for pn, rec in f.player_contrib.items():
                fight_player_hero[pn] = rec["hero"]
            for pn, pm in ma.players.items():
                if human_only and pm["is_ai"]:
                    continue
                tm = pm["team"]
                hero = fight_player_hero.get(pn) or (
                    max(pm["hero_sec"].items(), key=lambda kv: kv[1])[0] if pm["hero_sec"] else None
                )
                targets = [player_stats[pn]]
                if hero:
                    targets.append(hero_stats[hero])
                for st in targets:
                    st["fights_seen"] += 1
                    if f.winner_composite in (1, 2):
                        st["fights_decisive"] += 1
                        if f.winner_composite == tm:
                            st["fights_won"] += 1
                        else:
                            st["loss_fights"] += 1
                            if pn not in f.player_contrib or f.player_contrib[pn]["deaths"] == 0:
                                st["loss_survive"] += 1

                rec = f.player_contrib.get(pn)
                if not rec:
                    continue
                for st in targets:
                    st["kills"] += rec["kills"]
                    st["deaths"] += rec["deaths"]
                    st["parity_k"] += rec["parity_kills"]
                    st["equalizer_k"] += rec["equalizer_kills"]
                    st["kill_dv"] += rec["kill_dv"]
                    st["death_dv"] += rec["death_dv"]
                    st["fis_sum"] += rec["fis"]
                    st["died_with_ult"] += rec["died_with_ult"]
                    if f.mvp == pn:
                        st["mvp_count"] += 1
                    if f.lvp == pn:
                        st["lvp_count"] += 1
                    if rec["first_blood"]:
                        st["fb"] += 1
                        if f.winner_composite in (1, 2):
                            st["fb_dec"] += 1
                            if f.winner_composite == tm:
                                st["fb_wins"] += 1
                    if rec["first_death"]:
                        st["fd"] += 1
                        if f.winner_composite in (1, 2):
                            st["fd_dec"] += 1
                            if f.winner_composite == tm:
                                st["fd_wins"] += 1
                    if rec["ults"] > 0:
                        st["ult_fights"] += 1
                        if f.winner_composite in (1, 2):
                            st["ult_fight_dec"] += 1
                            if f.winner_composite == tm:
                                st["ult_fight_wins"] += 1

            # 细粒度事件级统计（确保切英雄时准确归属到事件发生时的 hero）
            for ev in f.events:
                if ev.etype == "kill":
                    if ev.actor:
                        pm_k = ma.players.get(ev.actor, {})
                        if not (human_only and pm_k.get("is_ai", True)):
                            if ev.pre_diff >= 2:
                                player_stats[ev.actor]["cleanup_k"] += 1
                                if ev.actor_hero:
                                    hero_stats[ev.actor_hero]["cleanup_k"] += 1
                    if ev.victim:
                        pm_v = ma.players.get(ev.victim, {})
                        if not (human_only and pm_v.get("is_ai", True)):
                            if ev.pre_diff == 0:
                                player_stats[ev.victim]["parity_d"] += 1
                                if ev.victim_hero:
                                    hero_stats[ev.victim_hero]["parity_d"] += 1
                            if ev.died_with_ult_first:
                                player_stats[ev.victim]["died_with_ult_cycle"] += 1
                                if ev.victim_hero:
                                    hero_stats[ev.victim_hero]["died_with_ult_cycle"] += 1
                elif ev.etype == "ult" and ev.actor:
                    pm_u = ma.players.get(ev.actor, {})
                    if human_only and pm_u.get("is_ai", True):
                        continue
                    targets = [player_stats[ev.actor]]
                    if ev.actor_hero:
                        targets.append(hero_stats[ev.actor_hero])
                    is_win = f.winner_composite == ev.team
                    is_dec = f.winner_composite in (1, 2)
                    for st in targets:
                        st["ults"] += 1
                        st["ult_direct_k"] += ev.ult_direct_kills
                        st["ult_net_k10"].append(ev.ult_team_net_k10)
                        if ev.ult_excess_mansec is not None:
                            st["ult_excess_ms"].append(ev.ult_excess_mansec)
                        st["ult_uwc_sum"] += ev.ult_win_contrib
                        if ev.ult_hold_sec is not None:
                            st["ult_hold_secs"].append(ev.ult_hold_sec)
                        if f.first_ult_event is not None and f.first_ult_event.idx == ev.idx and is_dec:
                            st["ult_open_n"] += 1
                            if is_win:
                                st["ult_open_wins"] += 1
                        if ev.pre_diff <= -1 and is_dec:
                            st["ult_disadv_n"] += 1
                            if is_win:
                                st["ult_disadv_wins"] += 1

    def _finalize_entities(table: dict[str, dict[str, Any]], min_fights: int = 1) -> list[dict[str, Any]]:
        rows = []
        for name, st in table.items():
            if st["fights_seen"] < min_fights:
                continue
            mins = max(1e-6, st["play_sec"] / 60.0)
            per10 = 10.0 / mins if st["play_sec"] > 0 else 0.0
            n_u = st["ults"]
            n_k = st["kills"]
            n_d = st["deaths"]
            rows.append({
                "name": name,
                "is_ai": st.get("is_ai", False),
                "matches": len(st["matches"]),
                "play_min": round(mins, 1),
                "fights": st["fights_seen"],
                "fight_wr": _pct(st["fights_won"], st["fights_decisive"]),
                # 首杀 / 首死 / 破局
                "fb": st["fb"],
                "fd": st["fd"],
                "fb_rate": _pct(st["fb"], st["fights_seen"]),
                "fd_rate": _pct(st["fd"], st["fights_seen"]),
                "fb_wr": _pct(st["fb_wins"], st["fb_dec"]),
                "fd_comeback_wr": _pct(st["fd_wins"], st["fd_dec"]),
                "parity_k": st["parity_k"],
                "parity_d": st["parity_d"],
                "equalizer_k": st["equalizer_k"],
                "high_lev_k_pct": _pct(st["parity_k"] + st["equalizer_k"], n_k),
                "cleanup_k_pct": _pct(st["cleanup_k"], n_k),
                # 团战贡献与杠杆
                "kills": n_k,
                "deaths": n_d,
                "avg_dv_per_k": round(st["kill_dv"] / n_k, 2) if n_k else 0.0,
                "avg_dv_per_d": round(st["death_dv"] / n_d, 2) if n_d else 0.0,
                "fis_per_fight": round(st["fis_sum"] / max(1, st["fights_seen"]), 2),
                "fis_per_10m": round(st["fis_sum"] * per10, 1),
                "mvp_rate": _pct(st["mvp_count"], st["fights_seen"]),
                "lvp_rate": _pct(st["lvp_count"], st["fights_seen"]),
                "loss_survive_rate": _pct(st["loss_survive"], st["loss_fights"]),
                # 大招专项
                "ults": n_u,
                "ult_fight_wr": _pct(st["ult_fight_wins"], st["ult_fight_dec"]),
                "ult_open_wr": _pct(st["ult_open_wins"], st["ult_open_n"]),
                "ult_disadv_wr": _pct(st["ult_disadv_wins"], st["ult_disadv_n"]),
                "ult_direct_k_per_u": round(st["ult_direct_k"] / n_u, 2) if n_u else 0.0,
                "ult_net_k10_avg": _mean(st["ult_net_k10"]),
                "ult_excess_ms_avg": _mean(st["ult_excess_ms"]),
                "ult_uwc_per_u": round(100.0 * st["ult_uwc_sum"] / n_u, 2) if n_u else 0.0,  # 百分点/大招
                "ult_uwc_per_10m": round(100.0 * st["ult_uwc_sum"] * per10, 1),
                "ult_hold_sec_avg": _mean(st["ult_hold_secs"]),
                "died_with_ult": st["died_with_ult"],
                "died_with_ult_rate": min(100.0, _pct(st["died_with_ult_cycle"], max(1, st["ult_charged_cnt"]))) if st["ult_charged_cnt"] else 0.0,
            })
        rows.sort(key=lambda r: -r["fis_per_fight"])
        return rows

    return {
        "overview": {
            "matches": n_matches,
            "matches_with_tug_edges": sum(1 for ma in analyses if ma.has_tug_edges),
            "total_fights": n_fights,
            "fights_per_match": round(n_fights / max(1, n_matches), 2),
            "median_fight_dur": round(statistics.median(durs), 1) if durs else 0.0,
            "mean_fight_dur": _mean(durs),
            "max_fight_dur": max(durs) if durs else 0,
            "mean_kills_per_fight": _mean(kcounts),
            "mean_ults_per_fight": _mean(ucounts),
            "zero_death_fights": len(zero_death_fights),
            "mega_fight_pct": _pct(len(mega_fights), n_fights),
            "r2_fight_net_vs_score": _r2(fw_diffs, s_diffs),
            "r2_mansec_vs_score": _r2(ms_diffs, s_diffs),
            "r2_window_mansec_vs_score": cal.r2_mansec_vs_score,
            "pts_per_mansec": cal.pts_per_mansec,
        },
        "continuous_equivalence": {
            "total_kills": len(all_kills),
            "total_ults": len(all_ults),
            "parity_kills": len(par_k),
            "equalizer_kills": len(eq_k),
            "markov_fp2_from_parity": _pct(fp2_par_w, fp2_par_w + fp2_par_l),
            "markov_fp3_from_parity": _pct(fp3_par_w, fp3_par_w + fp3_par_l),
            "dv_curve": cal.dv,
            "ult_excess_by_d": cal.ult_excess_by_d,
        },
        "situations": situation_summary,
        "heroes": _finalize_entities(hero_stats, min_fights=1),
        "players": _finalize_entities(player_stats, min_fights=1),
    }


def benchmark_segmenters(analyses: list[MatchAnalysis]) -> list[dict[str, Any]]:
    """定量对比状态机划分 vs 传统纯时间间隔（Gap 10s / 15s）vs 连续人数积分。"""
    s_diffs = [ma.score1 - ma.score2 for ma in analyses]

    def _r2(xs: list[float], ys: list[float]) -> float:
        if len(xs) < 3:
            return 0.0
        mx, my = statistics.mean(xs), statistics.mean(ys)
        vx = sum((x - mx) ** 2 for x in xs)
        vy = sum((y - my) ** 2 for y in ys)
        if vx <= 0 or vy <= 0:
            return 0.0
        r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy)
        return round(r * r, 4)

    total_par_kills = sum(1 for ma in analyses for e in ma.events if e.etype == "kill" and e.pre_diff == 0)

    # 1. 状态机模型
    sm_fights = [f for ma in analyses for f in ma.fights]
    sm_durs = [f.duration for f in sm_fights]
    sm_mega = sum(1 for f in sm_fights if f.duration >= 60 or (f.t1_kills + f.t2_kills) >= 12)
    sm_fb_evs = [f.first_blood_event for f in sm_fights if f.first_blood_event is not None]
    sm_fb_par = sum(1 for e in sm_fb_evs if e.pre_diff == 0)
    sm_fw = [sum(1 if f.winner_composite == 1 else (-1 if f.winner_composite == 2 else 0) for f in ma.fights) for ma in analyses]
    sm_zd = sum(1 for f in sm_fights if f.fight_type == "zero_death_contest")

    rows = [{
        "method": "State-Machine (本模型)",
        "fights_per_match": round(len(sm_fights) / max(1, len(analyses)), 2),
        "med_dur": round(statistics.median(sm_durs), 1) if sm_durs else 0.0,
        "max_dur": max(sm_durs) if sm_durs else 0,
        "mega_pct": _pct(sm_mega, len(sm_fights)),
        "zero_death": sm_zd,
        "fb_parity_prec": _pct(sm_fb_par, len(sm_fb_evs)),
        "fb_parity_recall": _pct(sm_fb_par, total_par_kills),
        "r2_vs_score": _r2(sm_fw, s_diffs),
    }]

    # 2. 传统 Gap 10s / 15s
    for T in (10, 15):
        g_durs = []
        g_mega = 0
        g_fb_tot = 0
        g_fb_par = 0
        g_fw = []
        for ma in analyses:
            ks = [e for e in ma.events if e.etype == "kill"]
            if not ks:
                g_fw.append(0)
                continue
            groups = []
            cur = [ks[0]]
            for k in ks[1:]:
                if k.sec - cur[-1].sec > T:
                    groups.append(cur)
                    cur = [k]
                else:
                    cur.append(k)
            groups.append(cur)
            net = 0
            for g in groups:
                dur = max(1, g[-1].sec - g[0].sec)
                g_durs.append(dur)
                if dur >= 60 or len(g) >= 12:
                    g_mega += 1
                g_fb_tot += 1
                if g[0].pre_diff == 0:
                    g_fb_par += 1
                k1 = sum(1 for e in g if e.team == 1)
                k2 = sum(1 for e in g if e.team == 2)
                if k1 > k2:
                    net += 1
                elif k2 > k1:
                    net -= 1
            g_fw.append(net)
        rows.append({
            "method": f"Gap T={T}s (纯击杀间隔)",
            "fights_per_match": round(len(g_durs) / max(1, len(analyses)), 2),
            "med_dur": round(statistics.median(g_durs), 1) if g_durs else 0.0,
            "max_dur": max(g_durs) if g_durs else 0,
            "mega_pct": _pct(g_mega, len(g_durs)),
            "zero_death": 0,
            "fb_parity_prec": _pct(g_fb_par, g_fb_tot),
            "fb_parity_recall": _pct(g_fb_par, total_par_kills),
            "r2_vs_score": _r2(g_fw, s_diffs),
        })

    # 3. 连续无切团人数积分
    ms_diffs = [ma.mansec_integral for ma in analyses]
    rows.append({
        "method": "Continuous Man-Sec (无切团)",
        "fights_per_match": 0.0,
        "med_dur": 0.0,
        "max_dur": 0,
        "mega_pct": 0.0,
        "zero_death": -1,
        "fb_parity_prec": 100.0,
        "fb_parity_recall": 100.0,
        "r2_vs_score": _r2(ms_diffs, s_diffs),
    })
    return rows
