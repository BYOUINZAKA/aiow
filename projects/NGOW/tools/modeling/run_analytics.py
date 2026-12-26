#!/usr/bin/env python3
"""NGOW 数学建模统一命令行入口（团战 / 英雄 / 玩家 / 拓展 / 空间致死 / 生态位PCA / 动力学MDP / 一键全景）。

示例用法：
  # 1. 一键生成全套 7 份建模报告与 JSON
  python projects/NGOW/tools/modeling/run_analytics.py all --out-dir projects/NGOW/match_logs/reports/modeling

  # 2. 团战模型：宏观全景 / 微观单局复盘
  python projects/NGOW/tools/modeling/run_analytics.py fight --compare
  python projects/NGOW/tools/modeling/run_analytics.py fight --micro 2026-12-24_0124_伊利奥斯 --fight 8

  # 3. 英雄模型：绝对/相对强度、对位矩阵、协同与阵容适配
  python projects/NGOW/tools/modeling/run_analytics.py hero --min-games 5
  python projects/NGOW/tools/modeling/run_analytics.py hero --hero 索杰恩

  # 4. 玩家模型：去混淆实力、动态 Elo、六维风格雷达与本命英雄
  python projects/NGOW/tools/modeling/run_analytics.py player --min-games 5
  python projects/NGOW/tools/modeling/run_analytics.py player --human-only

  # 5. 拓展模型：实时胜率曲面 & 翻盘榜 / 终极AI诊断 / 版本漂移 / 战线与地图动力学
  python projects/NGOW/tools/modeling/run_analytics.py extra

  # 6. 3D 空间几何与致死技能/斩杀线预警
  python projects/NGOW/tools/modeling/run_analytics.py spatial

  # 7. 英雄生态位 PCA 降维、同质化检测与职责自检
  python projects/NGOW/tools/modeling/run_analytics.py niche

  # 8. 双向霍克斯滚雪球动力学与大招经济学 MDP 最优交大策略
  python projects/NGOW/tools/modeling/run_analytics.py dynamics
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any

MODELING_DIR = Path(__file__).resolve().parent
if str(MODELING_DIR) not in sys.path:
    sys.path.insert(0, str(MODELING_DIR))

from common import DEFAULT_PARSED_DIR, configure_utf8_stdout, load_all_matches  # noqa: E402
from dynamics_mdp_model import analyze_dynamics_and_mdp, render_dynamics_mdp_markdown  # noqa: E402
from extra_models import analyze_extras, render_extras_markdown  # noqa: E402
from fight_model import (  # noqa: E402
    Calibration,
    ModelConfig,
    analyze_corpus,
    benchmark_segmenters,
    calibrate_corpus,
    summarize_macro,
)
from fight_report import (  # noqa: E402
    render_macro_fights_markdown,
    render_micro_match_markdown,
    serialize_micro_match,
)
from hero_model import analyze_heroes, fit_joint_rapm, render_hero_markdown  # noqa: E402
from niche_pca_model import analyze_hero_niches, render_niche_pca_markdown  # noqa: E402
from player_model import analyze_players, render_player_markdown  # noqa: E402
from spatial_lethality_model import analyze_spatial_and_lethality, render_spatial_lethality_markdown  # noqa: E402


def _add_common_filters(p: argparse.ArgumentParser) -> None:
    p.add_argument("--data-dir", type=Path, default=DEFAULT_PARSED_DIR, help="parsed/*.json 目录")
    p.add_argument("--map", dest="map_filter", help="地图子串过滤")
    p.add_argument("--since", help="起始日期前缀过滤（如 2026-12-20）")
    p.add_argument("--until", help="截止日期前缀过滤")
    p.add_argument("--walk-delay", type=int, default=4, help="复活返场走位延迟秒数（默认 4s）")
    p.add_argument("--md", type=Path, help="输出 Markdown 文件路径（UTF-8）")
    p.add_argument("--json", dest="json_out", type=Path, help="输出 JSON 文件路径（UTF-8）")


def _emit_output(md_text: str, json_payload: Any, md_path: Path | None, json_path: Path | None) -> None:
    if md_path:
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(md_text, encoding="utf-8")
        print(f"已写入 Markdown: {md_path}")
    else:
        print(md_text)
    if json_path:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(json_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已写入 JSON: {json_path}")


def _cmd_fight(args: argparse.Namespace) -> int:
    cfg = ModelConfig(walk_delay=args.walk_delay, max_quiet_sec=args.max_quiet)
    ev_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=True,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not ev_matches:
        print("未找到符合条件的 5v5 事件流对局。", file=sys.stderr)
        return 1

    if args.micro:
        mp = Path(args.micro)
        cal = calibrate_corpus(ev_matches, cfg) if len(ev_matches) >= 5 else Calibration()
        if mp.is_file():
            target = load_all_matches(mp, require_5v5=False, require_events=True)
        else:
            target = [(n, d) for n, d in ev_matches if args.micro in n]
        if not target:
            print(f"未匹配到微观目标对局：{args.micro}", file=sys.stderr)
            return 1
        if len(target) > 1:
            print(f"[提示] 匹配到 {len(target)} 局，默认展示最新一局：{target[-1][0]}", file=sys.stderr)
        analyses, _ = analyze_corpus([target[-1]], cfg, cal)
        fids = set(args.fight) if args.fight else None
        md = render_micro_match_markdown(analyses[0], fight_ids=fids)
        _emit_output(md, serialize_micro_match(analyses[0], fight_ids=fids), args.md, args.json_out)
        return 0

    analyses, cal = analyze_corpus(ev_matches, cfg)
    summary = summarize_macro(analyses, cal, human_only=args.human_only)
    bench = benchmark_segmenters(analyses) if args.compare else None
    md = render_macro_fights_markdown(
        summary, bench=bench, min_fights=args.min_fights, min_ults=args.min_ults,
        top_n=args.top, hero_filter=args.hero, player_filter=args.player,
    )
    cal_d = dataclasses.asdict(cal)
    cal_d["base_fight_wr"] = {f"{k[0]},{k[1]}": v for k, v in cal.base_fight_wr.items()}
    _emit_output(md, {"summary": summary, "benchmark": bench, "calibration": cal_d}, args.md, args.json_out)
    return 0


def _cmd_hero(args: argparse.Namespace) -> int:
    all_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=False,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not all_matches:
        print("未找到符合条件的 5v5 对局。", file=sys.stderr)
        return 1
    ev_matches = [(n, d) for n, d in all_matches if d.get("events")]
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, cal = analyze_corpus(ev_matches, cfg) if ev_matches else ([], Calibration())
    fight_macro = summarize_macro(analyses, cal) if analyses else None
    rapm = fit_joint_rapm(all_matches)
    res = analyze_heroes(
        all_matches, fight_analyses=analyses, fight_macro=fight_macro, rapm=rapm,
        min_games=args.min_games, min_pair_games=args.min_pair_games, min_duels=args.min_duels,
    )
    md = render_hero_markdown(res, min_games=args.min_games, hero_filter=args.hero, top_n=args.top)
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_player(args: argparse.Namespace) -> int:
    all_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=False,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not all_matches:
        print("未找到符合条件的 5v5 对局。", file=sys.stderr)
        return 1
    ev_matches = [(n, d) for n, d in all_matches if d.get("events")]
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, cal = analyze_corpus(ev_matches, cfg) if ev_matches else ([], Calibration())
    fight_macro = summarize_macro(analyses, cal) if analyses else None
    rapm = fit_joint_rapm(all_matches)
    res = analyze_players(all_matches, fight_macro=fight_macro, rapm=rapm, min_games=args.min_games)
    md = render_player_markdown(
        res, min_games=args.min_games, player_filter=args.player, human_only=args.human_only, top_n=args.top,
    )
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_extra(args: argparse.Namespace) -> int:
    all_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=False,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not all_matches:
        print("未找到符合条件的 5v5 对局。", file=sys.stderr)
        return 1
    ev_matches = [(n, d) for n, d in all_matches if d.get("events")]
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, _cal = analyze_corpus(ev_matches, cfg) if ev_matches else ([], Calibration())
    res = analyze_extras(all_matches, analyses, split_date=args.split_date)
    md = render_extras_markdown(res)
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_spatial(args: argparse.Namespace) -> int:
    ev_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=True,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not ev_matches:
        print("未找到符合条件的 5v5 事件流对局。", file=sys.stderr)
        return 1
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, _cal = analyze_corpus(ev_matches, cfg)
    res = analyze_spatial_and_lethality(analyses, raw_matches=ev_matches, min_kills=args.min_kills)
    md = render_spatial_lethality_markdown(res, hero_filter=args.hero)
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_niche(args: argparse.Namespace) -> int:
    all_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=False,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not all_matches:
        print("未找到符合条件的 5v5 对局。", file=sys.stderr)
        return 1
    ev_matches = [(n, d) for n, d in all_matches if d.get("events")]
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, cal = analyze_corpus(ev_matches, cfg) if ev_matches else ([], Calibration())
    fight_macro = summarize_macro(analyses, cal) if analyses else {}
    rapm = fit_joint_rapm(all_matches)
    hero_res = analyze_heroes(all_matches, fight_analyses=analyses, fight_macro=fight_macro, rapm=rapm, min_games=args.min_games)
    spatial_res = analyze_spatial_and_lethality(analyses, raw_matches=ev_matches, min_kills=10) if analyses else {}
    res = analyze_hero_niches(hero_res, fight_macro, spatial_res, min_games=args.min_games)
    md = render_niche_pca_markdown(res)
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_dynamics(args: argparse.Namespace) -> int:
    ev_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=True,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not ev_matches:
        print("未找到符合条件的 5v5 事件流对局。", file=sys.stderr)
        return 1
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, _cal = analyze_corpus(ev_matches, cfg)
    res = analyze_dynamics_and_mdp(analyses)
    md = render_dynamics_mdp_markdown(res)
    _emit_output(md, res, args.md, args.json_out)
    return 0


def _cmd_all(args: argparse.Namespace) -> int:
    all_matches = load_all_matches(
        args.data_dir, require_5v5=True, require_events=False,
        map_filter=args.map_filter, since=args.since, until=args.until,
    )
    if not all_matches:
        print("未找到符合条件的 5v5 对局。", file=sys.stderr)
        return 1
    ev_matches = [(n, d) for n, d in all_matches if d.get("events")]
    cfg = ModelConfig(walk_delay=args.walk_delay)
    analyses, cal = analyze_corpus(ev_matches, cfg) if ev_matches else ([], Calibration())
    fight_macro = summarize_macro(analyses, cal) if analyses else None
    bench = benchmark_segmenters(analyses) if analyses else None
    rapm = fit_joint_rapm(all_matches)
    hero_res = analyze_heroes(all_matches, fight_analyses=analyses, fight_macro=fight_macro, rapm=rapm, min_games=args.min_games)
    player_res = analyze_players(all_matches, fight_macro=fight_macro, rapm=rapm, min_games=args.min_games)
    extra_res = analyze_extras(all_matches, analyses, split_date=args.split_date)
    spatial_res = analyze_spatial_and_lethality(analyses, raw_matches=ev_matches) if analyses else None
    niche_res = analyze_hero_niches(hero_res, fight_macro or {}, spatial_res or {}, min_games=args.min_games) if analyses else None
    dyn_res = analyze_dynamics_and_mdp(analyses) if analyses else None

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    if fight_macro:
        (out_dir / "01_fights_macro.md").write_text(
            render_macro_fights_markdown(fight_macro, bench=bench), encoding="utf-8"
        )
    (out_dir / "02_heroes.md").write_text(render_hero_markdown(hero_res, min_games=args.min_games), encoding="utf-8")
    (out_dir / "03_players.md").write_text(render_player_markdown(player_res, min_games=args.min_games), encoding="utf-8")
    (out_dir / "04_extras.md").write_text(render_extras_markdown(extra_res), encoding="utf-8")
    if spatial_res:
        (out_dir / "05_spatial_lethality.md").write_text(render_spatial_lethality_markdown(spatial_res), encoding="utf-8")
    if niche_res:
        (out_dir / "06_niche_pca.md").write_text(render_niche_pca_markdown(niche_res), encoding="utf-8")
    if dyn_res:
        (out_dir / "07_dynamics_mdp.md").write_text(render_dynamics_mdp_markdown(dyn_res), encoding="utf-8")

    if args.with_json:
        bundle = {
            "fights": fight_macro,
            "benchmark": bench,
            "heroes": hero_res,
            "players": player_res,
            "extras": extra_res,
            "spatial_lethality": spatial_res,
            "niche_pca": niche_res,
            "dynamics_mdp": dyn_res,
        }
        (out_dir / "analytics_bundle.json").write_text(
            json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"已完成全套 7 模块建模（{len(all_matches)} 场 5v5 / {len(ev_matches)} 场事件流），报告输出至：{out_dir}")
    return 0


def main() -> int:
    configure_utf8_stdout()
    ap = argparse.ArgumentParser(description="NGOW 数学建模统一分析 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # fight
    pf = sub.add_parser("fight", help="团战划分与宏观/微观分析")
    _add_common_filters(pf)
    pf.add_argument("--micro", help="微观复盘指定对局（路径或文件名关键字）")
    pf.add_argument("--fight", type=int, nargs="+", help="微观模式下仅展开指定团战编号")
    pf.add_argument("--compare", action="store_true", help="宏观报告附加划分方法基准对比")
    pf.add_argument("--hero", help="英雄榜子串过滤")
    pf.add_argument("--player", help="玩家榜子串过滤")
    pf.add_argument("--human-only", action="store_true", help="仅统计真人操作样本")
    pf.add_argument("--min-fights", type=int, default=40)
    pf.add_argument("--min-ults", type=int, default=15)
    pf.add_argument("--max-quiet", type=int, default=13)
    pf.add_argument("--top", type=int, default=20)
    pf.set_defaults(func=_cmd_fight)

    # hero
    ph = sub.add_parser("hero", help="英雄绝对/相对强度、对位矩阵与适配阵容")
    _add_common_filters(ph)
    ph.add_argument("--hero", help="聚焦单个英雄并展开适配卡片")
    ph.add_argument("--min-games", type=int, default=5)
    ph.add_argument("--min-pair-games", type=int, default=5)
    ph.add_argument("--min-duels", type=int, default=8)
    ph.add_argument("--top", type=int, default=25)
    ph.set_defaults(func=_cmd_hero)

    # player
    pp = sub.add_parser("player", help="玩家去混淆实力、动态 Elo 与六维风格画像")
    _add_common_filters(pp)
    pp.add_argument("--player", help="玩家名子串过滤")
    pp.add_argument("--human-only", action="store_true", help="仅展示真人玩家")
    pp.add_argument("--min-games", type=int, default=5)
    pp.add_argument("--top", type=int, default=25)
    pp.set_defaults(func=_cmd_player)

    # extra
    pe = sub.add_parser("extra", help="胜率曲面/翻盘榜、终极AI诊断、版本漂移与地图动力学")
    _add_common_filters(pe)
    pe.add_argument("--split-date", help="版本漂移切分日期（默认按场次对半切分，如 2026-12-22）")
    pe.set_defaults(func=_cmd_extra)

    # spatial
    ps = sub.add_parser("spatial", help="3D 空间交战射程、高台红利、绞肉机热区与致死技能/斩杀线")
    _add_common_filters(ps)
    ps.add_argument("--hero", help="英雄子串过滤")
    ps.add_argument("--min-kills", type=int, default=25)
    ps.set_defaults(func=_cmd_spatial)

    # niche
    pn = sub.add_parser("niche", help="英雄生态位 PCA 降维、同质化检测与职责自检")
    _add_common_filters(pn)
    pn.add_argument("--min-games", type=int, default=5)
    pn.set_defaults(func=_cmd_niche)

    # dynamics
    pd = sub.add_parser("dynamics", help="霍克斯滚雪球动力学、大招脉冲曲线与大招经济学 MDP")
    _add_common_filters(pd)
    pd.set_defaults(func=_cmd_dynamics)

    # all
    pa = sub.add_parser("all", help="一键输出全套 7 份建模报告到指定目录")
    pa.add_argument("--data-dir", type=Path, default=DEFAULT_PARSED_DIR)
    pa.add_argument("--out-dir", type=Path, required=True, help="报告输出目录")
    pa.add_argument("--map", dest="map_filter")
    pa.add_argument("--since")
    pa.add_argument("--until")
    pa.add_argument("--walk-delay", type=int, default=4)
    pa.add_argument("--min-games", type=int, default=5)
    pa.add_argument("--split-date")
    pa.add_argument("--with-json", action="store_true", help="额外输出完整 analytics_bundle.json")
    pa.set_defaults(func=_cmd_all)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
