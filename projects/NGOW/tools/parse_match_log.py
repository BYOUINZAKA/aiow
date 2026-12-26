#!/usr/bin/env python3
"""NGOW 对局查看器日志解析器。

同时兼容：
- 新版事件流格式（[NGOW] B / F / T / C / U / K / M / P / H / S / S2）
- 过渡期快照格式（[NGOW] F / N / M / P / H / S / S2）
- 旧版键值格式（[NGOW] MATCH / FLOW / PLAYER / HERO / STAT / STAT2）
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

TS_RE = re.compile(r"^\[(\d{1,2}):(\d{2}):(\d{2})\]")
LINE_RE = re.compile(r"\[NGOW\]\s*(\w+)\s*\|\s*(.+)$")
VEC_RE = re.compile(r"^\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)$")
SNAP_RE = re.compile(
    r"^(.+):([^:(]+)\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)$"
)
META_RE = re.compile(r"^#\s*META\s*\|\s*(.+)$")


def _num(val: str | None, default: float = 0.0) -> float:
    if not val:
        return default
    try:
        return float(val.strip())
    except ValueError:
        return default


def _int(val: str | None, default: int = 0) -> int:
    return int(round(_num(val, float(default))))


def _vec(seg: str) -> tuple[float, float, float] | None:
    vm = VEC_RE.match(seg.strip())
    if not vm:
        return None
    return (_num(vm.group(1)), _num(vm.group(2)), _num(vm.group(3)))


def _kv(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for seg in body.split("|"):
        if "=" in seg:
            k, v = seg.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _parse_ts(line: str) -> tuple[str | None, int | None]:
    tm = TS_RE.match(line)
    if not tm:
        return None, None
    h, m, s = int(tm.group(1)), int(tm.group(2)), int(tm.group(3))
    return f"{h:02d}:{m:02d}:{s:02d}", h * 3600 + m * 60 + s


def _parse_actor(seg: str) -> tuple[str | None, str | None]:
    s = seg.strip()
    if not s or s == "-":
        return None, None
    if ":" in s:
        name, hero = s.rsplit(":", 1)
        return name.strip() or None, hero.strip() or None
    return s, None


def _detect_swaps(
    flow: list[dict[str, Any]],
    events: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    last_hero: dict[str, str] = {}
    swaps: list[dict[str, Any]] = []
    has_snap = any(pt.get("snap") for pt in flow)
    if has_snap:
        for pt in flow:
            for s in pt.get("snap") or []:
                name, hero = s["name"], s["hero"]
                prev = last_hero.get(name)
                if prev is not None and prev != hero:
                    swaps.append({"sec": pt["sec"], "name": name, "from": prev, "to": hero})
                last_hero[name] = hero
        return swaps

    for ev in events or []:
        pairs: list[tuple[str | None, str | None]] = []
        if ev["type"] in ("ult", "ult_charged"):
            pairs.append((ev.get("player"), ev.get("hero")))
        elif ev["type"] == "kill":
            pairs.append((ev.get("killer"), ev.get("killer_hero")))
            pairs.append((ev.get("victim"), ev.get("victim_hero")))
        for name, hero in pairs:
            if not name or not hero:
                continue
            prev = last_hero.get(name)
            if prev is not None and prev != hero:
                entry: dict[str, Any] = {"name": name, "from": prev, "to": hero}
                if "sec" in ev:
                    entry["sec"] = ev["sec"]
                elif "ts" in ev:
                    entry["ts"] = ev["ts"]
                swaps.append(entry)
            last_hero[name] = hero
    return swaps


def parse_log(text: str) -> dict[str, Any]:
    match: dict[str, Any] = {
        "map": None,
        "obj": 0,
        "duration": 0,
        "score": {"team1": 0, "team2": 0},
        "flow": [],
        "players": [],
    }
    raw_events: list[dict[str, Any]] = []
    b_ts_sec: int | None = None
    first_f_ts_sec: int | None = None
    match_ts_sec: int | None = None
    cur_p: dict[str, Any] | None = None
    cur_h: dict[str, Any] | None = None

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        meta_m = META_RE.match(stripped)
        if meta_m:
            mkv = _kv(meta_m.group(1))
            meta_obj: dict[str, Any] = {}
            if "time" in mkv:
                meta_obj["time"] = mkv["time"]
            if "commit" in mkv:
                meta_obj["commit"] = mkv["commit"]
            if "dirty" in mkv:
                meta_obj["dirty"] = mkv["dirty"].lower() in ("true", "1", "yes")
            if "app_sha" in mkv:
                meta_obj["app_sha"] = mkv["app_sha"]
            if "patch" in mkv:
                meta_obj["patch"] = mkv["patch"]
            if meta_obj:
                match["meta"] = meta_obj
            continue

        ts_str, ts_sec = _parse_ts(stripped)
        m = LINE_RE.search(stripped)
        if not m:
            continue
        tag, body = m.group(1).upper(), m.group(2)
        parts = [seg.strip() for seg in body.split("|")]

        # --- 开局重生点锚点（B）---
        if tag == "B" and len(parts) >= 2:
            v1, v2 = _vec(parts[0]), _vec(parts[1])
            if v1 and v2:
                match["bases"] = {
                    "team1": [round(c, 2) for c in v1],
                    "team2": [round(c, 2) for c in v2],
                }
            if b_ts_sec is None and ts_sec is not None:
                b_ts_sec = ts_sec
            continue

        # --- 30s 走势与旧版快照 ---
        if tag == "FLOW":
            for seg in parts:
                v = _vec(seg)
                if not v:
                    continue
                s1, s2, contest = int(round(v[0])), int(round(v[1])), int(round(v[2]))
                sec = (len(match["flow"]) + 1) * 30
                match["flow"].append({
                    "sec": sec,
                    "team1": s1,
                    "team2": s2,
                    "diff": s1 - s2,
                    "contest_sec": contest,
                })
            continue

        if tag == "F" and len(parts) >= 3:
            s1, s2, contest = math.floor(_num(parts[0])), math.floor(_num(parts[1])), _int(parts[2])
            sec = (len(match["flow"]) + 1) * 30
            if first_f_ts_sec is None and ts_sec is not None:
                first_f_ts_sec = ts_sec
            pt: dict[str, Any] = {
                "sec": sec,
                "team1": s1,
                "team2": s2,
                "diff": s1 - s2,
                "contest_sec": contest,
            }
            if ts_str is not None:
                pt["ts"] = ts_str
            match["flow"].append(pt)
            continue

        if tag == "N" and match["flow"]:
            snap_list = match["flow"][-1].setdefault("snap", [])
            for seg in parts:
                sm = SNAP_RE.match(seg)
                if not sm:
                    continue
                snap_list.append({
                    "name": sm.group(1).strip(),
                    "hero": sm.group(2).strip(),
                    "elim": _int(sm.group(3)),
                    "assists": _int(sm.group(4)),
                    "death": _int(sm.group(5)),
                })
            continue

        # --- 实时事件流（T 争夺状态跳变 / C 大招充能满 / U 开大 / K 击杀）---
        if tag == "T" and len(parts) >= 3:
            ev = {
                "type": "tug",
                "state": _int(parts[0]),
                "pool1": round(_num(parts[1]), 2),
                "pool2": round(_num(parts[2]), 2),
            }
            if ts_str is not None:
                ev["ts"] = ts_str
                ev["_ts_sec"] = ts_sec
            raw_events.append(ev)
            continue

        if tag in ("C", "U") and len(parts) >= 2:
            ev: dict[str, Any] = {
                "type": "ult_charged" if tag == "C" else "ult",
                "player": parts[0],
                "hero": parts[1],
            }
            if len(parts) >= 3:
                pos = _vec(parts[2])
                if pos:
                    ev["pos"] = [round(c, 2) for c in pos]
            if ts_str is not None:
                ev["ts"] = ts_str
                ev["_ts_sec"] = ts_sec
            raw_events.append(ev)
            continue

        if tag == "K" and len(parts) >= 2:
            if len(parts) >= 5:
                killer, killer_hero = _parse_actor(parts[0])
                kpos = _vec(parts[1])
                victim, victim_hero = _parse_actor(parts[2])
                vpos = _vec(parts[3])
                raw_ab = parts[4].strip()
                ability = None if (not raw_ab or raw_ab == "0") else raw_ab
                ev = {
                    "type": "kill",
                    "killer": killer,
                    "killer_hero": killer_hero,
                    "killer_pos": [round(c, 2) for c in kpos] if kpos else None,
                    "victim": victim,
                    "victim_hero": victim_hero,
                    "victim_pos": [round(c, 2) for c in vpos] if vpos else None,
                    "ability": ability,
                }
                damage_seg = parts[5].strip() if len(parts) >= 6 else ""
                if damage_seg:
                    is_env = damage_seg.endswith("#")
                    is_crit = damage_seg.endswith("*")
                    ev["damage"] = round(_num(damage_seg.rstrip("*#")), 1)
                    ev["crit"] = is_crit
                    if is_env:
                        ev["env"] = True
                    elif not is_crit:
                        ev["_raw_dmg"] = damage_seg
            else:
                killer, killer_hero = _parse_actor(parts[0])
                victim, victim_hero = _parse_actor(parts[1])
                raw_ab = parts[2].strip() if len(parts) >= 3 else ""
                ability = None if (not raw_ab or raw_ab == "0") else raw_ab
                ev = {
                    "type": "kill",
                    "killer": killer,
                    "killer_hero": killer_hero,
                    "victim": victim,
                    "victim_hero": victim_hero,
                    "ability": ability,
                }
            if ts_str is not None:
                ev["ts"] = ts_str
                ev["_ts_sec"] = ts_sec
            raw_events.append(ev)
            continue

        # --- 新版紧凑终局格式（M / P / H / S / S2）---
        if tag == "M" and len(parts) >= 3:
            v1, v2 = _vec(parts[1]), _vec(parts[2])
            match["map"] = parts[0]
            if match_ts_sec is None and ts_sec is not None:
                match_ts_sec = ts_sec
            if v1:
                match["obj"] = int(round(v1[0]))
                match["duration"] = int(round(v1[1]))
            if v2:
                match["score"] = {"team1": math.floor(v2[0]), "team2": math.floor(v2[1])}
            continue

        if tag == "P" and len(parts) >= 3:
            v1, v2 = _vec(parts[1]), _vec(parts[2])
            team = int(round(v1[0])) if v1 else 0
            is_ai = bool(round(v1[1])) if v1 else False
            contrib = int(round(v2[0])) if v2 else 0
            push = int(round(v2[1])) if v2 else 0
            cur_p = {
                "team": team,
                "name": parts[0],
                "is_ai": is_ai,
                "score_contrib": contrib,
                "push_total": push,
                "contrib_ratio": round(contrib / push, 3) if push > 0 else 0.0,
                "heroes": [],
            }
            cur_h = None
            match["players"].append(cur_p)
            continue

        if tag == "H" and cur_p is not None and len(parts) >= 3:
            v1, v2 = _vec(parts[1]), _vec(parts[2])
            cur_h = {
                "hero": parts[0],
                "sec": int(round(v1[0])) if v1 else 0,
                "solo_kills": int(round(v1[1])) if v1 else 0,
                "multikills": int(round(v1[2])) if v1 else 0,
                "elim": int(round(v2[0])) if v2 else 0,
                "death": int(round(v2[1])) if v2 else 0,
                "final_blow": int(round(v2[2])) if v2 else 0,
            }
            cur_p["heroes"].append(cur_h)
            continue

        if tag == "S" and cur_h is not None and len(parts) >= 3:
            v1, v2, v3 = _vec(parts[0]), _vec(parts[1]), _vec(parts[2])
            if v1:
                cur_h["hero_dmg"] = round(v1[0], 1)
                cur_h["healing"] = round(v1[1], 1)
                cur_h["dmg_taken"] = round(v1[2], 1)
            if v2:
                cur_h["dmg_blocked"] = round(v2[0], 1)
                cur_h["heal_received"] = round(v2[1], 1)
                cur_h["barrier_dmg"] = round(v2[2], 1)
            if v3:
                off_a, def_a = int(round(v3[0])), int(round(v3[1]))
                cur_h["off_assists"] = off_a
                cur_h["def_assists"] = def_a
                cur_h["assists"] = off_a + def_a
                cur_h["self_healing"] = round(v3[2], 1)
            continue

        if tag == "S2" and cur_h is not None and len(parts) >= 3:
            v1 = _vec(parts[0])
            acc = _num(parts[1])
            crit = _num(parts[2])
            if v1:
                cur_h["ult_earned"] = int(round(v1[0]))
                cur_h["ult_used"] = int(round(v1[1]))
            cur_h["accuracy_pct"] = round(acc * 100 if 0 < acc <= 1.0 else acc, 1)
            cur_h["crit_accuracy_pct"] = round(crit * 100 if 0 < crit <= 1.0 else crit, 1)
            continue

        # --- 旧版键值格式（MATCH / PLAYER / HERO / STAT / STAT2）---
        kv = _kv(body)

        if tag == "MATCH":
            match["map"] = kv.get("map")
            match["obj"] = _int(kv.get("obj"))
            match["duration"] = _int(kv.get("dur"))
            score = kv.get("score", "")
            if ":" in score:
                s1, s2 = score.split(":", 1)
                match["score"] = {"team1": _int(s1), "team2": _int(s2)}
        elif tag == "PLAYER":
            team_s = kv.get("team", "")
            team = 1 if "1" in team_s else (2 if "2" in team_s else 0)
            is_ai = kv.get("ai", "").lower() in ("true", "真", "1", "ai")
            contrib = _int(kv.get("contrib"))
            push = _int(kv.get("push"))
            cur_p = {
                "team": team,
                "name": kv.get("name", ""),
                "is_ai": is_ai,
                "score_contrib": contrib,
                "push_total": push,
                "contrib_ratio": round(contrib / push, 3) if push > 0 else 0.0,
                "heroes": [],
            }
            cur_h = None
            match["players"].append(cur_p)
        elif tag == "HERO" and cur_p is not None:
            k_d_fb = kv.get("K/D/FB", "0/0/0").split("/")
            cur_h = {
                "hero": kv.get("hero", ""),
                "sec": _int(kv.get("sec")),
                "elim": _int(k_d_fb[0]) if len(k_d_fb) > 0 else 0,
                "death": _int(k_d_fb[1]) if len(k_d_fb) > 1 else 0,
                "final_blow": _int(k_d_fb[2]) if len(k_d_fb) > 2 else 0,
                "solo_kills": _int(kv.get("solo")),
                "multikills": _int(kv.get("mk")),
            }
            cur_p["heroes"].append(cur_h)
        elif tag == "STAT" and cur_h is not None:
            cur_h["hero_dmg"] = round(_num(kv.get("dmg")), 1)
            cur_h["healing"] = round(_num(kv.get("heal")), 1)
            cur_h["dmg_taken"] = round(_num(kv.get("taken")), 1)
        elif tag == "STAT2" and cur_h is not None:
            ult = kv.get("ult", "0/0").split("/")
            acc = _num(kv.get("acc"))
            crit = _num(kv.get("crit"))
            cur_h["dmg_blocked"] = round(_num(kv.get("blk")), 1)
            cur_h["heal_received"] = round(_num(kv.get("recv")), 1)
            cur_h["assists"] = _int(kv.get("ast"))
            cur_h["ult_earned"] = _int(ult[0]) if len(ult) > 0 else 0
            cur_h["ult_used"] = _int(ult[1]) if len(ult) > 1 else 0
            cur_h["accuracy_pct"] = round(acc * 100 if 0 < acc <= 1.0 else acc, 1)
            cur_h["crit_accuracy_pct"] = round(crit * 100 if 0 < crit <= 1.0 else crit, 1)

    has_snap = any(pt.get("snap") for pt in match["flow"])
    has_b_anchor = "bases" in match or b_ts_sec is not None
    has_t0_anchor = (
        not has_b_anchor
        and not has_snap
        and bool(match["flow"])
        and match["flow"][0]["team1"] == 0
        and match["flow"][0]["team2"] == 0
        and match["flow"][0]["contest_sec"] == 0
    )
    if has_t0_anchor:
        for i, pt in enumerate(match["flow"]):
            pt["sec"] = i * 30

    if raw_events:
        t0: int | None = None
        if b_ts_sec is not None:
            t0 = b_ts_sec
        elif first_f_ts_sec is not None:
            t0 = first_f_ts_sec if has_t0_anchor else first_f_ts_sec - 30
        elif match_ts_sec is not None and match["duration"] > 0:
            t0 = match_ts_sec - match["duration"]

        # 兼容历史工坊日志 Bug：app.ow 旧版把非暴击/非环境尾标写成 空(Null)，
        # 自定义字符串将其格式化为字面 "0" 拼在事件伤害末尾（如 50->500、8.34->8.340）。
        plain_dmgs = [e["_raw_dmg"] for e in raw_events if "_raw_dmg" in e]
        plain_decs = [s for s in plain_dmgs if "." in s]
        has_null_zero_bug = (
            bool(plain_decs)
            and all(re.fullmatch(r"\d+\.\d{2}0", s) for s in plain_decs)
            and all(len(s) >= 2 and s.endswith("0") for s in plain_dmgs)
        )

        events: list[dict[str, Any]] = []
        for ev in raw_events:
            raw_dmg = ev.pop("_raw_dmg", None)
            if has_null_zero_bug and raw_dmg is not None:
                ev["damage"] = round(_num(raw_dmg[:-1]), 1)
            ev_ts_sec = ev.pop("_ts_sec", None)
            if t0 is not None and ev_ts_sec is not None:
                diff = ev_ts_sec - t0
                if diff < -43200:
                    diff += 86400
                ev["sec"] = max(0, diff)
            events.append(ev)

        kills = sum(1 for e in events if e["type"] == "kill")
        env_self = sum(1 for e in events if e["type"] == "kill" and e["killer"] is None)
        env_deaths = sum(1 for e in events if e["type"] == "kill" and e.get("env"))
        ults = sum(1 for e in events if e["type"] == "ult")
        ult_charged = sum(1 for e in events if e["type"] == "ult_charged")
        tug_edges = sum(1 for e in events if e["type"] == "tug")
        match["events"] = events
        summary_ev: dict[str, Any] = {
            "total": len(events),
            "kills": kills,
            "env_or_self_deaths": env_self,
            "ults": ults,
        }
        if env_deaths:
            summary_ev["env_deaths"] = env_deaths
        if ult_charged:
            summary_ev["ult_charged"] = ult_charged
        if tug_edges:
            summary_ev["tug_edges"] = tug_edges
        match["events_summary"] = summary_ev

    if match["flow"]:
        diffs = [pt["diff"] for pt in match["flow"]]
        swaps = _detect_swaps(match["flow"], match.get("events"))
        match["flow_summary"] = {
            "max_lead_t1": max(0, max(diffs)),
            "max_lead_t2": max(0, -min(diffs)),
            "lead_samples": {
                "team1": sum(1 for d in diffs if d > 0),
                "team2": sum(1 for d in diffs if d < 0),
                "tied": sum(1 for d in diffs if d == 0),
            },
            "total_contest_sec": sum(pt["contest_sec"] for pt in match["flow"]),
            "hero_swaps": swaps,
        }

    return match


def format_summary(match: dict[str, Any]) -> str:
    s1, s2 = match["score"]["team1"], match["score"]["team2"]
    lines = [f"地图: {match['map']} (目标点={match['obj']}) | 时长: {match['duration']}s | 比分: {s1} : {s2}"]
    if match.get("flow"):
        fs = match["flow_summary"]
        pts = " → ".join(f"{pt['sec']}s({pt['team1']}:{pt['team2']}/{pt['contest_sec']}s)" for pt in match["flow"])
        lines.append(
            f"走势(每30s 队1:队2/争夺): {pts}\n"
            f"极值: 队1最大领先=+{fs['max_lead_t1']} | 队2最大领先=+{fs['max_lead_t2']} | "
            f"领跑节点(队1/队2/平)={fs['lead_samples']['team1']}/{fs['lead_samples']['team2']}/{fs['lead_samples']['tied']} | "
            f"采样争夺累计={fs['total_contest_sec']}s"
        )
        if fs.get("hero_swaps"):
            swap_txt = "、".join(
                f"{sw['sec']}s {sw['name']}({sw['from']}→{sw['to']})"
                if "sec" in sw
                else f"{sw.get('ts', '?')} {sw['name']}({sw['from']}→{sw['to']})"
                for sw in fs["hero_swaps"]
            )
            lines.append(f"换英雄节点: {swap_txt}")
    if match.get("events_summary"):
        es = match["events_summary"]
        note_parts = []
        if es.get("env_deaths"):
            note_parts.append(f"地形 {es['env_deaths']}")
        if es["env_or_self_deaths"]:
            note_parts.append(
                f"无击杀者 {es['env_or_self_deaths']}"
                if es.get("env_deaths")
                else f"地形/自杀 {es['env_or_self_deaths']}"
            )
        env_note = f" (含{'，'.join(note_parts)})" if note_parts else ""
        chg_note = f" | 充能满 {es['ult_charged']}" if es.get("ult_charged") else ""
        tug_note = f" | 争夺跳变 {es['tug_edges']}" if es.get("tug_edges") else ""
        lines.append(f"事件流: 共 {es['total']} 条 | 击杀 {es['kills']}{env_note} | 开大 {es['ults']}{chg_note}{tug_note}")
    lines.append("")
    for team in (1, 2):
        lines.append(f"=== 队伍 {team} ===")
        for p in [x for x in match["players"] if x["team"] == team]:
            role = "AI" if p["is_ai"] else "HU"
            lines.append(
                f"  [{role}] {p['name']} | 实际贡献={p['score_contrib']} | 推进累计={p['push_total']} (转化={p['contrib_ratio']:.2f})"
            )
            for h in p["heroes"]:
                ast_str = (
                    f"助={h['off_assists']}+{h['def_assists']}"
                    if "off_assists" in h
                    else f"助={h.get('assists', 0)}"
                )
                bar_str = f" 破盾={h['barrier_dmg']:.0f}" if "barrier_dmg" in h else ""
                sh_str = f" 自疗={h['self_healing']:.0f}" if h.get("self_healing", 0) > 0 else ""
                lines.append(
                    f"      - {h['hero']} ({h['sec']}s): "
                    f"K/D={h.get('elim',0)}/{h.get('death',0)} (FB={h.get('final_blow',0)}, 单={h.get('solo_kills',0)}, 多={h.get('multikills',0)}, {ast_str}) | "
                    f"伤={h.get('hero_dmg',0):.0f}{bar_str} 疗={h.get('healing',0):.0f}{sh_str} 承={h.get('dmg_taken',0):.0f} "
                    f"挡={h.get('dmg_blocked',0):.0f} 受疗={h.get('heal_received',0):.0f} | "
                    f"大={h.get('ult_used',0)}/{h.get('ult_earned',0)} 命={h.get('accuracy_pct',0):.1f}% 暴={h.get('crit_accuracy_pct',0):.1f}%"
                )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="解析 NGOW 对局日志")
    ap.add_argument("input", help="原始日志路径，'-' 为标准输入")
    ap.add_argument("-o", "--output", help="输出 JSON 路径")
    ap.add_argument("--no-write", action="store_true", help="仅打印摘要，不写文件")
    args = ap.parse_args()

    in_path = None if args.input == "-" else Path(args.input)
    raw_text = sys.stdin.read() if in_path is None else in_path.read_text(encoding="utf-8")
    data = parse_log(raw_text)
    print(format_summary(data))

    if not args.no_write:
        out_path = Path(args.output) if args.output else (
            (in_path.parent.parent / "parsed" if in_path.parent.name == "raw" else in_path.parent) / f"{in_path.stem}.json"
            if in_path else None
        )
        if out_path:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
            print(f"\n已写入: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
