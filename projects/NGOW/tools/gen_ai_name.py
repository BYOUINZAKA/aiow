#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
a_sys_ai_name 生成工具

读取 app.ow 中的 sys_hero_hp 数组，建立 "英雄名 -> 索引" 映射，
再把 pro_players.txt（玩家名: 英雄池）转换为 Workshop 可直接粘贴的
    全局.a_sys_args_strings = 数组( 自定义字符串("玩家名:idx|idx|..."), ... );

输出格式与 规则("系统-职业选手") 的匹配逻辑严格对齐：
  - 每个玩家一条记录： 玩家名:i1|i2|...|   （行尾保留 | ，使每个索引都被 : / | 双边界包裹）
  - 多条记录用 ; 分隔，按 --max-len 贪心装箱拆分到多个 自定义字符串

用法:
    python gen_ai_name.py                      # 用默认路径，输出到 stdout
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


def build_entries(players, hero_index):
    """把 (玩家, 英雄池) 转为 '玩家名:i1|i2|...|' 字符串列表。"""
    entries = []
    for name, heroes in players:
        idxs = []
        for h in heroes:
            if h not in hero_index:
                print(f"[告警] 英雄 '{h}' 不在 sys_hero_hp 中（玩家 {name}），已跳过", file=sys.stderr)
                continue
            idxs.append(hero_index[h])
        idxs = sorted(set(idxs))
        if not idxs:
            print(f"[告警] 玩家 {name} 没有有效英雄索引，已跳过", file=sys.stderr)
            continue
        # 玩家名与索引统一用 | 分隔，行尾保留 |，使首个索引也有左边界
        entries.append(name + "|" + "".join(f"{i}|" for i in idxs))
    return entries


def pack(entries, max_len):
    """贪心装箱：用 ';' 拼接 entries，单个 自定义字符串 内容不超过 max_len。"""
    lines = []
    cur = ""
    for e in entries:
        if len(e) > max_len:
            print(f"[告警] 单条记录长度 {len(e)} 超过 max-len {max_len}，将单独成行: {e}", file=sys.stderr)
        cand = e if not cur else cur + ";" + e
        if cur and len(cand) > max_len:
            lines.append(cur)
            cur = e
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def render(lines, var_name):
    out = [f"\t\t{var_name} = 数组("]
    for k, line in enumerate(lines):
        comma = "," if k < len(lines) - 1 else ""
        out.append(f'\t\t\t自定义字符串("{line}"){comma}')
    out.append("\t\t);")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="生成 全局.a_sys_args_strings")
    ap.add_argument("-s", "--source", default=DEFAULT_SOURCE, help="app.ow 路径（解析 sys_hero_hp）")
    ap.add_argument("-i", "--input", default=DEFAULT_INPUT, help="职业选手英雄池 txt")
    ap.add_argument("-o", "--output", default=None, help="输出文件（默认 stdout）")
    ap.add_argument("-m", "--max-len", type=int, default=120, help="单个 自定义字符串 内容最大字符数")
    ap.add_argument("--var-name", default="全局.a_sys_args_strings", help="赋值左侧变量名")
    args = ap.parse_args()

    hero_index = extract_hero_index(args.source)
    players = parse_players(args.input)
    entries = build_entries(players, hero_index)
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

    print(
        f"[完成] sys_hero_hp 英雄数={len(hero_index)} 选手={len(entries)} "
        f"自定义字符串={len(lines)} 最长={max(len(l) for l in lines)} -> {where}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
