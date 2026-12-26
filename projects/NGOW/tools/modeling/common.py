#!/usr/bin/env python3
"""NGOW 数学建模套件公共层：数据加载、app.ow SSOT 解析、纯标准库数值与统计工具。"""

from __future__ import annotations

import json
import math
import re
import statistics
from pathlib import Path
from typing import Any

MODELING_DIR = Path(__file__).resolve().parent
TOOLS_DIR = MODELING_DIR.parent
PROJECT_DIR = TOOLS_DIR.parent
DEFAULT_PARSED_DIR = PROJECT_DIR / "match_logs" / "parsed"
DEFAULT_APP_OW = PROJECT_DIR / "app.ow"

PUSH_MAPS = {"新皇后街", "斗兽场", "埃斯佩兰萨", "鲁纳塞彼"}

# 当 app.ow 不可读时的回退职责分类（正常情况优先直接解析 app.ow 作为 SSOT）
FALLBACK_TANK_HEROES = {
    "D.Va", "奥丽莎", "拉玛刹", "查莉娅", "毛加", "渣客女王", "温斯顿",
    "破坏球", "莱因哈特", "西格玛", "路霸", "骇灾", "金驭", "D.Mon",
}
FALLBACK_HEROTYPE: dict[str, str] = {
    # 0: 增伤辅
    **{h: "增伤辅" for h in ["安娜", "禅雅塔", "卢西奥", "天使", "伊拉锐", "朱诺", "无漾", "瑞稀", "黑影", "血律", "飞天猫"]},
    # 1: 保护辅
    **{h: "保护辅" for h in ["布丽吉塔", "巴蒂斯特", "雾子", "莫伊拉", "生命之梭"]},
    # 2: 长枪
    **{h: "长枪" for h in ["半藏", "卡西迪", "堡垒", "士兵：76", "弗蕾娅", "托比昂", "索杰恩", "美", "艾什", "黑百合", "埃姆雷", "西拉"]},
    # 3: 自由人
    **{h: "自由人" for h in ["回声", "探奇", "死神", "法老之鹰", "源氏", "狂鼠", "猎空", "秩序之光", "斩仇", "安燃", "哈德逊", "末日铁拳"]},
}

SUBROLE_TO_ROLE = {
    "重装": "重装",
    "长枪": "输出",
    "自由人": "输出",
    "增伤辅": "支援",
    "保护辅": "支援",
}

HERO_CALL_RE = re.compile(r"英雄\(([^)]+)\)")


def load_hero_registry(app_ow: Path = DEFAULT_APP_OW) -> dict[str, dict[str, Any]]:
    """直接从 app.ow 解析英雄基础血量与 NGOW 五类子职责（重装/长枪/自由人/增伤辅/保护辅）。"""
    hp_map: dict[str, float] = {}
    subrole_map: dict[str, str] = {}

    if app_ow.is_file():
        text = app_ow.read_text(encoding="utf-8", errors="ignore")
        # 1. 解析全局.sys_hero_hp
        m_hp = re.search(r"全局\.sys_hero_hp\s*=\s*数组\((.*?)\);\s*$", text, re.S | re.M)
        if m_hp:
            for mh in re.finditer(r"数组\(\s*英雄\(([^)]+)\)\s*,\s*([0-9.]+)\s*\)", m_hp.group(1)):
                hp_map[mh.group(1).strip()] = float(mh.group(2))

        # 2. 解析全局.a_sys_herotype（4 个分组）
        m_ht = re.search(r"全局\.a_sys_herotype\s*=\s*数组\((.*?)\);\s*$", text, re.S | re.M)
        if m_ht:
            names = ["增伤辅", "保护辅", "长枪", "自由人"]
            groups = re.findall(r"数组\(([^;]*?)\)", m_ht.group(1))
            for idx, grp in enumerate(groups[:4]):
                for h in HERO_CALL_RE.findall(grp):
                    subrole_map[h.strip()] = names[idx]

    # 合并回退表并标注重装
    all_heroes = set(hp_map) | set(subrole_map) | FALLBACK_TANK_HEROES | set(FALLBACK_HEROTYPE)
    registry: dict[str, dict[str, Any]] = {}
    for h in sorted(all_heroes):
        if h in subrole_map:
            sub = subrole_map[h]
        elif h in FALLBACK_TANK_HEROES or hp_map.get(h, 0) >= 500:
            sub = "重装" if h != "末日铁拳" else "自由人"
        else:
            sub = FALLBACK_HEROTYPE.get(h, "其他")
        role = SUBROLE_TO_ROLE.get(sub, "其他")
        registry[h] = {
            "hero": h,
            "role": role,
            "subrole": sub,
            "base_hp": hp_map.get(h, 250.0),
        }
    return registry


def load_all_matches(
    data_dir: str | Path = DEFAULT_PARSED_DIR,
    require_5v5: bool = True,
    require_events: bool = False,
    map_filter: str | None = None,
    since: str | None = None,
    until: str | None = None,
) -> list[tuple[str, dict[str, Any]]]:
    p = Path(data_dir)
    files = [p] if p.is_file() else sorted(p.glob("*.json"))
    out: list[tuple[str, dict[str, Any]]] = []
    for f in files:
        if since and f.name < since:
            continue
        if until and f.name > until:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if map_filter and map_filter not in (d.get("map") or ""):
            continue
        if require_events and not d.get("events"):
            continue
        players = d.get("players") or []
        if require_5v5:
            t1 = sum(1 for x in players if x.get("team") == 1)
            t2 = sum(1 for x in players if x.get("team") == 2)
            if t1 != 5 or t2 != 5:
                continue
        out.append((f.name, d))
    return out


# ==============================================================================
# 纯标准库数值计算与统计学原语
# ==============================================================================

def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def logit(p: float, eps: float = 1e-4) -> float:
    p = max(eps, min(1.0 - eps, p))
    return math.log(p / (1.0 - p))


def eb_rate(successes: float, trials: float, prior: float = 0.5, strength: float = 8.0) -> float:
    """经验贝叶斯（Beta-Binomial）平滑胜率。"""
    return (successes + strength * prior) / (trials + strength) if (trials + strength) > 0 else prior


def pct(num: float, den: float, digits: int = 1) -> float:
    return round(100.0 * num / den, digits) if den > 0 else 0.0


def mean_safe(vals: list[float], digits: int = 2) -> float:
    return round(statistics.mean(vals), digits) if vals else 0.0


def pearson_r(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 3 or len(xs) != len(ys):
        return 0.0
    mx, my = statistics.mean(xs), statistics.mean(ys)
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx <= 1e-12 or vy <= 1e-12:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy)


def solve_linear_system(A: list[list[float]], b: list[float]) -> list[float]:
    """带列主元的高斯消元法求解 A x = b（n <= 200 时毫秒级完成）。"""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            continue
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
        diag = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= diag
        for r in range(n):
            if r != col and abs(M[r][col]) > 1e-15:
                f = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


def invert_symmetric_matrix(A: list[list[float]]) -> list[list[float]]:
    """高斯-约当求逆（用于岭回归标准误 SE 估计）。"""
    n = len(A)
    M = [A[i][:] + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            continue
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
        diag = M[col][col]
        for j in range(2 * n):
            M[col][j] /= diag
        for r in range(n):
            if r != col and abs(M[r][col]) > 1e-15:
                f = M[r][col]
                for j in range(2 * n):
                    M[r][j] -= f * M[col][j]
    return [row[n:] for row in M]


def fit_ridge(
    X: list[list[float]],
    y: list[float],
    penalties: list[float],
) -> tuple[list[float], list[float], float]:
    """拟合带逐列 L2 惩罚的岭回归：(X^T X + diag(penalties)) w = X^T y。

    返回 (weights, standard_errors, r2)。
    """
    n = len(X)
    if n == 0:
        return [], [], 0.0
    p = len(X[0])
    # 计算 X^T X 和 X^T y
    xtx = [[0.0] * p for _ in range(p)]
    xty = [0.0] * p
    for row, yi in zip(X, y):
        nz = [(j, v) for j, v in enumerate(row) if v != 0.0]
        for j, vj in nz:
            xty[j] += vj * yi
            for k, vk in nz:
                xtx[j][k] += vj * vk

    A = [row[:] for row in xtx]
    for j in range(p):
        A[j][j] += penalties[j]

    w = solve_linear_system(A, xty)
    preds = [sum(w[j] * row[j] for j in range(p)) for row in X]
    res = [yi - pi for yi, pi in zip(y, preds)]
    ss_res = sum(r * r for r in res)
    my = statistics.mean(y)
    ss_tot = sum((yi - my) ** 2 for yi in y)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-12 else 0.0

    # 近似自由度与经典岭回归方差 diag(σ^2 * A^{-1} (X^T X) A^{-1})
    A_inv = invert_symmetric_matrix(A)
    # 有效自由度 df = tr(A^{-1} X^T X)
    eff_df = sum(sum(A_inv[i][k] * xtx[k][i] for k in range(p)) for i in range(p))
    sigma2 = ss_res / max(1.0, n - eff_df)
    # 计算 diag(A_inv @ xtx @ A_inv)
    ses: list[float] = []
    for i in range(p):
        # tmp[k] = sum_m A_inv[i][m] * xtx[m][k]
        var_i = 0.0
        for k in range(p):
            aik = 0.0
            for m in range(p):
                if xtx[m][k] != 0.0:
                    aik += A_inv[i][m] * xtx[m][k]
            var_i += aik * A_inv[k][i]
        ses.append(math.sqrt(max(0.0, sigma2 * var_i)))

    return w, ses, round(r2, 4)


def fit_logistic_newton(
    X: list[list[float]],
    y: list[float],
    l2: float = 1e-2,
    max_iter: int = 30,
) -> list[float]:
    """Newton-Raphson 拟合 L2 正则逻辑回归（用于实时胜率曲面等模型）。"""
    n = len(X)
    p = len(X[0])
    w = [0.0] * p
    for _ in range(max_iter):
        grad = [0.0] * p
        H = [[0.0] * p for _ in range(p)]
        for row, yi in zip(X, y):
            z = sum(w[j] * row[j] for j in range(p))
            prob = sigmoid(z)
            diff = prob - yi
            wt = max(1e-6, prob * (1.0 - prob))
            for j in range(p):
                grad[j] += diff * row[j]
                for k in range(p):
                    H[j][k] += wt * row[j] * row[k]
        # 不惩罚截距项 w[0]
        for j in range(1, p):
            grad[j] += l2 * w[j]
            H[j][j] += l2
        H[0][0] += 1e-6
        step = solve_linear_system(H, grad)
        max_step = 0.0
        for j in range(p):
            w[j] -= step[j]
            max_step = max(max_step, abs(step[j]))
        if max_step < 1e-6:
            break
    return w


def md_table(headers: list[str], rows: list[list[Any]], right_cols: set[int] | None = None) -> str:
    right_cols = right_cols or set()
    sep = ["---:" if i in right_cols else "---" for i in range(len(headers))]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)


def configure_utf8_stdout() -> None:
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
