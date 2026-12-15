#!/usr/bin/env python3
"""NGOW 对局查看器日志解析器（[NGOW] MATCH / FLOW / PLAYER / HERO / STAT / STAT2）。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

LINE_RE = re.compile(r"\[NGOW\]\s*(\w+)\s*\|\s*(.+)$")
VEC_RE = re.compile(r"^\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)$")


def _num(val: str | None, default: float = 0.0) -> float:
    if not val:
        return default
    try:
        return float(val.strip())
    except ValueError:
        return default


def _int(val: str | None, default: int = 0) -> int:
    return int(round(_num(val, float(default))))


def _kv(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for seg in body.split("|"):
        if "=" in seg:
            k, v = seg.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_log(text: str) -> dict[str, Any]:
    match: dict[str, Any] = {"map": None, "obj": 0, "duration": 0, "score": {"team1": 0, "team2": 0}, "flow": [], "players": []}
    cur_p: dict[str, Any] | None = None
    cur_h: dict[str, Any] | None = None

    for raw in text.splitlines():
        m = LINE_RE.search(raw.strip())
        if not m:
            continue
        tag, body = m.group(1).upper(), m.group(2)

        if tag == "FLOW":
            for seg in body.split("|"):
                vm = VEC_RE.match(seg.strip())
                if not vm:
                    continue
                s1, s2, contest = _int(vm.group(1)), _int(vm.group(2)), _int(vm.group(3))
                sec = (len(match["flow"]) + 1) * 30
                match["flow"].append({
                    "sec": sec,
                    "team1": s1,
                    "team2": s2,
                    "diff": s1 - s2,
                    "contest_sec": contest,
                })
            continue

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

    if match["flow"]:
        diffs = [pt["diff"] for pt in match["flow"]]
        match["flow_summary"] = {
            "max_lead_t1": max(0, max(diffs)),
            "max_lead_t2": max(0, -min(diffs)),
            "lead_samples": {
                "team1": sum(1 for d in diffs if d > 0),
                "team2": sum(1 for d in diffs if d < 0),
                "tied": sum(1 for d in diffs if d == 0),
            },
            "total_contest_sec": sum(pt["contest_sec"] for pt in match["flow"]),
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
    lines.append("")
    for team in (1, 2):
        lines.append(f"=== 队伍 {team} ===")
        for p in [x for x in match["players"] if x["team"] == team]:
            role = "AI" if p["is_ai"] else "HU"
            lines.append(
                f"  [{role}] {p['name']} | 实际贡献={p['score_contrib']} | 推进累计={p['push_total']} (转化={p['contrib_ratio']:.2f})"
            )
            for h in p["heroes"]:
                lines.append(
                    f"      - {h['hero']} ({h['sec']}s): "
                    f"K/D={h.get('elim',0)}/{h.get('death',0)} (FB={h.get('final_blow',0)}, 单={h.get('solo_kills',0)}, 多={h.get('multikills',0)}, 助={h.get('assists',0)}) | "
                    f"伤={h.get('hero_dmg',0):.0f} 疗={h.get('healing',0):.0f} 承={h.get('dmg_taken',0):.0f} "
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
            out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\n已写入: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
