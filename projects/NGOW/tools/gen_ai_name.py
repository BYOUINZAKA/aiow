#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
a_sys_ai_name 生成工具

读取 app.ow 中的 sys_hero_hp 数组，建立 "英雄名 -> 索引" 映射，
再把 pro_players.txt（玩家名: 英雄池）转换为 Workshop 可直接粘贴的
    全局.a_sys_ai_name = 数组( 自定义字符串("..."), ... );

输出格式与 规则("常量") 原地展开 & 规则("系统-职业选手") 匹配逻辑严格对齐：
  - 每个玩家一条记录： 玩家名|i1|i2|...|   （行尾保留 | ，使每个索引都被 | 双边界包裹）
  - 多条记录用 ; 分隔，按 --max-len 以完整条目为单位打包（不从条目中间切断），
    运行时直接在 全局.a_sys_ai_name 上逐段 字符串分割 + 添加至数组 原地展开，无需拼接超长字符串
  - 默认只保留 AI 实际会使用的英雄（AI_PLAYABLE_HEROES），原始 pro_players.txt 保留完整英雄池；
    传 --all-heroes 可关闭过滤

用法:
    python gen_ai_name.py                      # 用默认路径，输出到 stdout（默认过滤非 AI 英雄）
    python gen_ai_name.py --all-heroes         # 不过滤，输出全部英雄
    python gen_ai_name.py --stats              # 打印各英雄选手数量分布统计
    python gen_ai_name.py --max-len 80         # 限制每个 自定义字符串 最大字符数
    python gen_ai_name.py -o out.txt           # 写入文件
"""

import argparse
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SOURCE = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "app.ow"))
DEFAULT_INPUT = os.path.join(SCRIPT_DIR, "pro_players.txt")

# 游戏内置 AI 实际会选用的英雄白名单（名称与 app.ow 中 sys_hero_hp 保持一致）
AI_PLAYABLE_HEROES = frozenset({
    # 重装 (10)
    "温斯顿", "路霸", "西格玛", "奥丽莎", "莱因哈特",
    "查莉娅", "渣客女王", "毛加", "拉玛刹", "末日铁拳",
    # 输出 (14)
    "黑百合", "半藏", "士兵：76", "狂鼠", "托比昂",
    "卡西迪", "猎空", "艾什", "索杰恩", "秩序之光",
    "源氏", "美", "死神", "堡垒",
    # 支援 (9，NGOW 中黑影归入支援)
    "天使", "布丽吉塔", "巴蒂斯特", "安娜", "卢西奥",
    "雾子", "禅雅塔", "黑影", "莫伊拉",
})


def extract_hero_index(source_path):
    """从 app.ow 解析 全局.sys_hero_hp，返回 {英雄名: 索引(0-based)}。"""
    with open(source_path, encoding="utf-8") as f:
        text = f.read()

    m = re.search(r"全局\.sys_hero_hp\s*=\s*数组\(", text)
    if not m:
        raise SystemExit(f"[错误] 在 {source_path} 中找不到 全局.sys_hero_hp = 数组(")

    # 从第一个 '(' 开始做括号配平，截取整个数组字面量
    open_pos = text.rindex("(", m.start(), m.end())
    depth = 0
    end_pos = None
    for j in range(open_pos, len(text)):
        c = text[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                end_pos = j
                break
    if end_pos is None:
        raise SystemExit("[错误] sys_hero_hp 数组括号不配平，解析失败")

    block = text[open_pos : end_pos + 1]
    heroes = re.findall(r"英雄\(([^()]+)\)", block)
    if not heroes:
        raise SystemExit("[错误] sys_hero_hp 内未解析到任何 英雄(...)")

    index = {}
    for i, name in enumerate(heroes):
        name = name.strip()
        if name in index:
            print(f"[告警] sys_hero_hp 中英雄重复: {name}（索引 {index[name]} / {i}），保留首个", file=sys.stderr)
            continue
        index[name] = i
    return index


def parse_players(input_path):
    """解析 pro_players.txt，返回 [(玩家名, [英雄名, ...]), ...]，保持文件顺序。"""
    players = []
    with open(input_path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                print(f"[告警] 第 {lineno} 行缺少 ':'，已跳过: {line}", file=sys.stderr)
                continue
            name, pool = line.split(":", 1)  # 仅按第一个半角冒号切分
            name = name.strip()
            # 英雄之间用竖线分隔，兼容逗号 , ， 与顿号 、
            heroes = [h.strip() for h in re.split(r"[|,，、]", pool) if h.strip()]
            if not name or not heroes:
                print(f"[告警] 第 {lineno} 行玩家名或英雄池为空，已跳过: {line}", file=sys.stderr)
                continue
            players.append((name, heroes))
    return players


def build_entries(players, hero_index, allowed_heroes=None):
    """把 (玩家, 英雄池) 转为 '玩家名|i1|i2|...|' 字符串列表。

    若传入 allowed_heroes，则仅保留其中的英雄（原始 pro_players.txt 保持完整）；
    过滤后若某玩家无剩余有效英雄则跳过该玩家。
    """
    entries = []
    skipped_heroes = 0
    skipped_players = []
    for name, heroes in players:
        idxs = []
        for h in heroes:
            if h not in hero_index:
                print(f"[告警] 英雄 '{h}' 不在 sys_hero_hp 中（玩家 {name}），已跳过", file=sys.stderr)
                continue
            if allowed_heroes is not None and h not in allowed_heroes:
                skipped_heroes += 1
                continue
            idxs.append(hero_index[h])
        idxs = sorted(set(idxs))
        if not idxs:
            skipped_players.append(name)
            continue
        # 玩家名与索引统一用 | 分隔，行尾保留 |，使首个索引也有左边界
        entries.append(name + "|" + "".join(f"{i}|" for i in idxs))
    if skipped_players:
        print(
            f"[提示] 以下选手无有效可用英雄，已跳过: {', '.join(skipped_players)}",
            file=sys.stderr,
        )
    return entries, skipped_heroes


def print_stats(players, hero_index, allowed_heroes=None):
    """按 sys_hero_hp 顺序打印各英雄的选手数量分布。"""
    counts = {h: [] for h in hero_index}
    for name, heroes in players:
        for h in set(heroes):
            if h in counts:
                counts[h].append(name)

    for h, idx in sorted(hero_index.items(), key=lambda kv: kv[1]):
        tag = "AI可用" if (allowed_heroes is None or h in allowed_heroes) else "已过滤"
        names = counts[h]
        print(f"{idx:2d} [{tag}] {h:6s} ({len(names):2d}): {', '.join(names)}", file=sys.stderr)


def pack(entries, max_len):
    """按完整条目打包为多段 ≤ max_len 的字符串，条目间以 ';' 分隔，不从条目中间切断。

    配合 app.ow 中 规则("常量") 的原地展开循环：
      While(字符串包含(首个(全局.a_sys_ai_name), 自定义字符串(";")));
    需保证除末段外，每段至少包含 2 条记录（含 ';'），否则会提前终止展开。
    """
    chunks = []
    cur = ""
    for entry in entries:
        if len(entry) > max_len:
            raise SystemExit(f"[错误] 单条记录超过 max_len={max_len}: {entry}")
        cand = entry if not cur else f"{cur};{entry}"
        if len(cand) <= max_len:
            cur = cand
        else:
            chunks.append(cur)
            cur = entry
    if cur:
        chunks.append(cur)

    # 校验：除最后一段外，每段都必须包含 ';'，防止原地展开 While 循环提前退出
    for idx, chunk in enumerate(chunks[:-1]):
        if ";" not in chunk:
            raise SystemExit(
                f"[错误] 第 {idx} 段仅含 1 条记录（不含 ';'），会导致原地展开提前终止；请调大 --max-len"
            )
    return chunks


def render(lines, var_name):
    out = [f"\t\t{var_name} = 数组("]
    for k, line in enumerate(lines):
        comma = "," if k < len(lines) - 1 else ""
        out.append(f'\t\t\t自定义字符串("{line}"){comma}')
    out.append("\t\t);")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="生成 全局.a_sys_ai_name 分块数组")
    ap.add_argument("-s", "--source", default=DEFAULT_SOURCE, help="app.ow 路径（解析 sys_hero_hp）")
    ap.add_argument("-i", "--input", default=DEFAULT_INPUT, help="职业选手英雄池 txt")
    ap.add_argument("-o", "--output", default=None, help="输出文件（默认 stdout）")
    ap.add_argument("-m", "--max-len", type=int, default=120, help="单个 自定义字符串 内容最大字符数")
    ap.add_argument("--var-name", default="全局.a_sys_ai_name", help="赋值左侧变量名")
    ap.add_argument("--all-heroes", action="store_true", help="关闭 AI 英雄白名单过滤，保留全部英雄")
    ap.add_argument("--stats", action="store_true", help="输出各英雄的选手分布统计到 stderr")
    args = ap.parse_args()

    hero_index = extract_hero_index(args.source)
    players = parse_players(args.input)
    allowed_heroes = None if args.all_heroes else AI_PLAYABLE_HEROES
    if args.stats:
        print_stats(players, hero_index, AI_PLAYABLE_HEROES)
    entries, skipped_heroes = build_entries(players, hero_index, allowed_heroes)
    if not entries:
        raise SystemExit("[错误] 没有可输出的记录")
    lines = pack(entries, args.max_len)
    result = render(lines, args.var_name)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result + "\n")
        where = args.output
    else:
        print(result)
        where = "stdout"

    filter_note = "未过滤" if args.all_heroes else f"AI白名单={len(AI_PLAYABLE_HEROES)}, 过滤掉英雄项={skipped_heroes}"
    print(
        f"[完成] sys_hero_hp 英雄数={len(hero_index)} 选手={len(entries)}/{len(players)} "
        f"({filter_note}) 总字符={sum(len(l) for l in lines)} "
        f"自定义字符串={len(lines)} 最长={max(len(l) for l in lines)} -> {where}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
