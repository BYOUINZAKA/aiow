#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
元素统计 (Element Counter)
统计 Overwatch Workshop (.ow) 文件的元素消耗。

规则说明（基于 tasks/01-元素统计.md，并参考 NGOW 实际导入数据校准）：
- 每个规则（规则）、条件（条件）、动作（动作）各消耗 1 个元素。
- 动作/条件中的直接值（depth 0）：数字和字符串消耗 2 元素，其余免费。
- 嵌套值（depth >= 1）：每个值节点消耗 1 元素；数字和字符串额外消耗 2 元素，
  合计 3 元素。标识符（变量名/常量名）消耗 1 元素。
- 枚举型常量函数（英雄/按钮/颜色/游戏模式/队伍/玩家）的参数名不再额外计费，
  因为 Workshop 把它们视为整体常量值。

注意：
- 事件（事件）块中的内容不计入元素（事件本身被视为规则的一部分）。
- 变量（变量）、子程序（子程序）等顶层块不是规则，不计入。
- 当前版本为校准估算器：上限按游戏实测的 32768 计算；对 NGOW 的估算结果
  约为 32000，与游戏内实际 31604 相差约 1%，后续仍需在更多项目中验证迭代。
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

# Windows 控制台默认编码可能不是 UTF-8，强制重配置输出流。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


# -----------------------------------------------------------------------------
# 常量
# -----------------------------------------------------------------------------

# 地图工坊元素上限。旧文档常写 32,000，实际导入 NGOW 后游戏显示为 32,768。
MAX_ELEMENTS = 32768

# 枚举型常量函数：这些函数的标识符参数在游戏中是整体常量值，
# 不单独消耗元素（例如 英雄(温斯顿) 只按一个英雄常量计费）。
ENUM_VALUE_FUNCS = frozenset({"英雄", "按钮", "颜色", "游戏模式", "队伍", "玩家"})


# -----------------------------------------------------------------------------
# AST
# -----------------------------------------------------------------------------

@dataclass
class NumberNode:
    value: str


@dataclass
class StringNode:
    value: str


@dataclass
class IdentNode:
    name: str


@dataclass
class CallNode:
    name: str
    args: List["ValueNode"]


@dataclass
class BinaryNode:
    op: str
    left: "ValueNode"
    right: "ValueNode"


@dataclass
class TernaryNode:
    cond: "ValueNode"
    true_expr: "ValueNode"
    false_expr: "ValueNode"


@dataclass
class SubscriptNode:
    array: "ValueNode"
    index: "ValueNode"


ValueNode = NumberNode | StringNode | IdentNode | CallNode | BinaryNode | TernaryNode | SubscriptNode


@dataclass
class StatementNode:
    """条件或动作语句。"""
    kind: str  # 函数名、操作符或裸关键字
    args: List[ValueNode] = field(default_factory=list)


@dataclass
class BlockNode:
    name: str
    statements: List[StatementNode] = field(default_factory=list)


@dataclass
class RuleNode:
    name: str
    event: Optional[BlockNode] = None
    conditions: Optional[BlockNode] = None
    actions: Optional[BlockNode] = None


@dataclass
class ElementReport:
    rule_count: int = 0
    condition_count: int = 0
    action_count: int = 0
    value_cost: int = 0

    @property
    def total(self) -> int:
        return self.rule_count + self.condition_count + self.action_count + self.value_cost


# -----------------------------------------------------------------------------
# Tokenizer
# -----------------------------------------------------------------------------

OPERATORS = {
    "==", "!=", "<=", ">=", "&&", "||",
    "+=", "-=", "*=", "/=", "%=",
    "=", "+", "-", "*", "/", "%", "<", ">", "?", ":",
}
SINGLE_TOKENS = set("(){}[],;.") | OPERATORS


@dataclass
class Token:
    type: str
    value: str
    pos: int


def tokenize(text: str) -> List[Token]:
    """简单的 Workshop 语法分词器。"""
    tokens: List[Token] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]

        # 空白符
        if ch.isspace():
            i += 1
            continue

        # 行注释 //
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue

        # 块注释 /* */
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                i += 1
            i += 2
            continue

        # 字符串 "..."
        if ch == '"':
            start = i
            i += 1
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            i += 1  # 跳过右引号
            tokens.append(Token("string", text[start:i], start))
            continue

        # 多字符操作符
        if i + 1 < n and text[i:i + 2] in ("==", "!=", "<=", ">=", "&&", "||", "+=", "-=", "*=", "/=", "%="):
            tokens.append(Token("op", text[i:i + 2], i))
            i += 2
            continue

        # 单字符操作符 / 分隔符
        if ch in SINGLE_TOKENS:
            tokens.append(Token("op" if ch in OPERATORS else ch, ch, i))
            i += 1
            continue

        # 数字
        if ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            start = i
            has_dot = ch == "."
            i += 1
            while i < n and (text[i].isdigit() or (text[i] == "." and not has_dot)):
                if text[i] == ".":
                    has_dot = True
                i += 1
            tokens.append(Token("number", text[start:i], start))
            continue

        # 标识符 / 关键字（包含中文、变量名等）
        start = i
        while i < n and not text[i].isspace() and text[i] not in SINGLE_TOKENS and text[i] != '"':
            i += 1
        if i > start:
            tokens.append(Token("ident", text[start:i], start))
        else:
            i += 1  # 跳过未知字符

    return tokens


# -----------------------------------------------------------------------------
# Parser
# -----------------------------------------------------------------------------

class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[Token], source: str) -> None:
        self.tokens = tokens
        self.source = source
        self.pos = 0
        self.errors: List[str] = []

    def peek(self, offset: int = 0) -> Optional[Token]:
        idx = self.pos + offset
        return self.tokens[idx] if 0 <= idx < len(self.tokens) else None

    def consume(self, expected: Optional[str] = None) -> Token:
        token = self.peek()
        if token is None:
            raise ParseError(f"Unexpected end of input, expected {expected!r}")
        if expected is not None and token.value != expected:
            raise ParseError(
                f"Expected {expected!r} but got {token.value!r} at position {token.pos}"
            )
        self.pos += 1
        return token

    def match(self, *values: str) -> bool:
        token = self.peek()
        return token is not None and token.value in values

    def parse_file(self) -> List[RuleNode]:
        rules: List[RuleNode] = []
        while self.peek() is not None:
            token = self.peek()
            if token.value == "规则":
                start_pos = self.pos
                try:
                    rules.append(self.parse_rule())
                except ParseError as exc:
                    self.errors.append(str(exc))
                    self.pos = start_pos + 1
                    self._skip_to_next_rule()
            elif token.value in ("变量", "子程序", "英雄", "扩展"):
                self.skip_top_level_block()
            else:
                # 跳过无法识别的顶层内容
                self.pos += 1
        return rules

    def _skip_to_next_rule(self) -> None:
        """粗略跳过当前规则，定位到下一个顶层 规则 关键字。"""
        while self.peek() is not None and self.peek().value != "规则":
            self.pos += 1

    def skip_top_level_block(self) -> None:
        """跳过非规则顶层块（变量、子程序等）。"""
        self.consume()  # 块名
        if self.match("{"):
            self.consume("{")
            depth = 1
            while depth > 0 and self.peek() is not None:
                token = self.consume()
                if token.value == "{":
                    depth += 1
                elif token.value == "}":
                    depth -= 1

    def parse_rule(self) -> RuleNode:
        self.consume("规则")
        self.consume("(")
        name_tok = self.consume()
        name = name_tok.value if name_tok.type == "string" else name_tok.value
        self.consume(")")
        self.consume("{")

        rule = RuleNode(name=name)
        while not self.match("}") and self.peek() is not None:
            token = self.peek()
            if token.value == "事件":
                rule.event = self.parse_block("事件", count_values=False)
            elif token.value == "条件":
                rule.conditions = self.parse_block("条件", count_values=True)
            elif token.value == "动作":
                rule.actions = self.parse_block("动作", count_values=True)
            else:
                # 跳过未知内容
                self.pos += 1
        self.consume("}")
        return rule

    def parse_block(self, name: str, count_values: bool) -> BlockNode:
        self.consume(name)
        self.consume("{")
        block = BlockNode(name=name)
        while not self.match("}") and self.peek() is not None:
            if self.match(";", ","):
                self.consume()
                continue
            stmt = self.parse_statement(count_values=count_values)
            if stmt is not None:
                block.statements.append(stmt)
            if self.match(";", ","):
                self.consume()
        self.consume("}")
        return block

    def parse_statement(self, count_values: bool) -> Optional[StatementNode]:
        """解析条件或动作语句。

        支持：
        - 无参数动作：禁用查看器录制;
        - 函数调用动作/条件：小字体信息(...);
        - 比较/逻辑条件：某条件 == 真;
        - 赋值动作：全局.x = expr;
        - 复合赋值：全局.x += expr;
        - 控制流伪代码：If(...); Else If(...); Else; End; While(...);
        """
        token = self.peek()
        if token is None:
            return None

        # 控制流结束关键字
        if self.match("End"):
            self.consume("End")
            return StatementNode(kind="End", args=[])

        # Else / Else If
        if self.match("Else"):
            self.consume("Else")
            if self.match("If"):
                self.consume("If")
                args = self.parse_call_args()
                return StatementNode(kind="Else If", args=args)
            return StatementNode(kind="Else", args=[])

        # 先尝试解析为一个通用表达式。
        expr = self.parse_expr()

        # 复合赋值：+=, -=, *=, /=, %=
        if self.match("+=", "-=", "*=", "/=", "%="):
            op = self.consume().value[0]  # '+', '-', '*', '/', '%'
            right = self.parse_expr()
            return StatementNode(kind="=", args=[expr, BinaryNode(op, expr, right)])

        # 普通赋值：=
        if self.match("="):
            self.consume("=")
            right = self.parse_expr()
            return StatementNode(kind="=", args=[expr, right])

        # 无参数动作 / 裸关键字条件：单个标识符
        if isinstance(expr, IdentNode):
            return StatementNode(kind=expr.name, args=[])

        # 函数调用动作 / 条件
        if isinstance(expr, CallNode):
            return StatementNode(kind=expr.name, args=expr.args)

        # 其他表达式语句（比较、逻辑、三元等条件）
        return StatementNode(kind="expr", args=[expr])

    def parse_call_args(self) -> List[ValueNode]:
        self.consume("(")
        args: List[ValueNode] = []
        while not self.match(")") and self.peek() is not None:
            # 允许空参数，如 f(a, , b)
            if self.match(","):
                self.consume(",")
                continue
            args.append(self.parse_expr())
            if self.match(","):
                self.consume(",")
        self.consume(")")
        return args

    # -------------------------------------------------------------------------
    # 表达式解析（优先级从高到低）
    # -------------------------------------------------------------------------

    def parse_expr(self, max_prec: bool = True) -> ValueNode:
        """解析表达式。max_prec=False 用于左值，不解析比较/逻辑等低优先级运算符。"""
        if max_prec:
            return self.parse_ternary()
        return self.parse_unary()

    def parse_ternary(self) -> ValueNode:
        cond = self.parse_or()
        if self.match("?"):
            self.consume("?")
            true_expr = self.parse_ternary()
            self.consume(":")
            false_expr = self.parse_ternary()
            return TernaryNode(cond, true_expr, false_expr)
        return cond

    def parse_or(self) -> ValueNode:
        left = self.parse_and()
        while self.match("||"):
            self.consume("||")
            right = self.parse_and()
            left = BinaryNode("||", left, right)
        return left

    def parse_and(self) -> ValueNode:
        left = self.parse_cmp()
        while self.match("&&"):
            self.consume("&&")
            right = self.parse_cmp()
            left = BinaryNode("&&", left, right)
        return left

    def parse_cmp(self) -> ValueNode:
        left = self.parse_add()
        while self.match("==", "!=", "<", ">", "<=", ">="):
            op = self.consume().value
            right = self.parse_add()
            left = BinaryNode(op, left, right)
        return left

    def parse_add(self) -> ValueNode:
        left = self.parse_mul()
        while self.match("+", "-"):
            op = self.consume().value
            right = self.parse_mul()
            left = BinaryNode(op, left, right)
        return left

    def parse_mul(self) -> ValueNode:
        left = self.parse_unary()
        while self.match("*", "/", "%"):
            op = self.consume().value
            right = self.parse_unary()
            left = BinaryNode(op, left, right)
        return left

    def parse_unary(self) -> ValueNode:
        if self.match("-", "!"):
            op = self.consume().value
            operand = self.parse_unary()
            return CallNode(name=op, args=[operand])
        return self.parse_postfix()

    def parse_postfix(self) -> ValueNode:
        node = self.parse_primary()
        while True:
            if self.match("["):
                self.consume("[")
                index = self.parse_expr()
                self.consume("]")
                node = SubscriptNode(node, index)
            elif self.match("."):
                self.consume(".")
                field_tok = self.consume()
                node = BinaryNode(".", node, IdentNode(field_tok.value))
            else:
                break
        return node

    def parse_primary(self) -> ValueNode:
        token = self.peek()
        if token is None:
            raise ParseError("Unexpected end of expression")

        if token.type == "number":
            self.consume()
            return NumberNode(token.value)

        if token.type == "string":
            self.consume()
            return StringNode(token.value)

        if token.type == "ident":
            self.consume()
            name = token.value
            # 处理 Workshop 中函数名带编号的情况，如：正在使用技能 1(事件玩家)
            nxt = self.peek()
            nxt2 = self.peek(1)
            if (
                nxt is not None
                and nxt.type == "number"
                and nxt2 is not None
                and nxt2.value == "("
            ):
                name = f"{name} {nxt.value}"
                self.consume()
            if self.match("("):
                args = self.parse_call_args()
                return CallNode(name, args)
            return IdentNode(name)

        if token.value == "(":
            self.consume("(")
            node = self.parse_expr()
            self.consume(")")
            return node

        raise ParseError(f"Unexpected token {token.value!r} at position {token.pos}")


# -----------------------------------------------------------------------------
# Element counting
# -----------------------------------------------------------------------------

def count_value_cost(node: ValueNode, depth: int, parent_call: Optional[str] = None) -> int:
    """递归计算值表达式的元素消耗。

    校准后的成本模型（参考 NGOW 实际导入数据 31604）：
    - depth 0：数字/字符串 2，其他 0。
    - depth >= 1：每个值节点 1；数字/字符串额外 2（共 3）；
      普通标识符 1；枚举常量函数（英雄/按钮/颜色/游戏模式/队伍/玩家）
      的标识符参数视为整体常量，不额外计费。
    """
    if isinstance(node, NumberNode):
        return 2 if depth == 0 else 3

    if isinstance(node, StringNode):
        return 2 if depth == 0 else 3

    if isinstance(node, IdentNode):
        if depth == 0:
            return 0
        if parent_call in ENUM_VALUE_FUNCS:
            return 0
        return 1

    # Workshop 中 . 仅用于变量访问（全局.x / 玩家.x / 事件玩家.x 等），
    # 整个表达式是一个变量引用节点，右侧字段名本身不计元素。
    if isinstance(node, BinaryNode) and node.op == ".":
        cost = 0 if depth == 0 else 1
        return cost + count_value_cost(node.left, depth + 1)

    # a[0] 会被 Workshop 优化为 First Of，不消耗下标 0 的元素
    if isinstance(node, SubscriptNode) and isinstance(node.index, NumberNode) and node.index.value == "0":
        cost = 0 if depth == 0 else 1
        return cost + count_value_cost(node.array, depth + 1)

    # 函数调用、二元运算、三元运算、下标等值节点
    cost = 0 if depth == 0 else 1
    child_depth = depth + 1

    if isinstance(node, CallNode):
        for arg in node.args:
            cost += count_value_cost(arg, child_depth, parent_call=node.name)
    elif isinstance(node, BinaryNode):
        cost += count_value_cost(node.left, child_depth)
        cost += count_value_cost(node.right, child_depth)
    elif isinstance(node, TernaryNode):
        cost += count_value_cost(node.cond, child_depth)
        cost += count_value_cost(node.true_expr, child_depth)
        cost += count_value_cost(node.false_expr, child_depth)
    elif isinstance(node, SubscriptNode):
        cost += count_value_cost(node.array, child_depth)
        cost += count_value_cost(node.index, child_depth)

    return cost


def count_lvalue_index_cost(node: ValueNode) -> int:
    """计算赋值左值中数组下标的元素消耗。变量名/字段名本身不计费。"""
    if isinstance(node, SubscriptNode):
        return count_value_cost(node.index, depth=0) + count_lvalue_index_cost(node.array)
    if isinstance(node, BinaryNode) and node.op == ".":
        # 全局.x / 玩家.x / 事件玩家.x 等变量引用，不递归计费
        return 0
    return 0


def count_rule(rule: RuleNode) -> ElementReport:
    report = ElementReport()
    report.rule_count = 1

    # 控制流伪代码中 Else / End 是分隔关键字，不对应独立动作
    SKIP_ACTION_KEYWORDS = {"Else", "End"}

    if rule.conditions:
        for stmt in rule.conditions.statements:
            report.condition_count += 1
            for arg in stmt.args:
                report.value_cost += count_value_cost(arg, depth=0)

    if rule.actions:
        for stmt in rule.actions.statements:
            if stmt.kind in SKIP_ACTION_KEYWORDS:
                continue
            report.action_count += 1

            # 赋值语句：左值是变量名/变量引用，只计其中的数组下标；右值作为表达式计费
            if stmt.kind == "=" and len(stmt.args) == 2:
                left, right = stmt.args[0], stmt.args[1]
                report.value_cost += count_lvalue_index_cost(left)

                # 复合赋值（+=、-= ...）在解析时被展开为 left = left op right，
                # 但 Workshop 的 Modify Variable 动作不会把 left 再读一遍，
                # 因此只计右操作数和下标。
                if (
                    isinstance(right, BinaryNode)
                    and right.left is left
                ):
                    report.value_cost += count_value_cost(right.right, depth=0)
                else:
                    report.value_cost += count_value_cost(right, depth=0)
            else:
                for arg in stmt.args:
                    report.value_cost += count_value_cost(arg, depth=0)

    return report


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------

def format_number(n: int) -> str:
    return f"{n:,}"


def analyze_file(path: Path) -> Tuple[List[RuleNode], ElementReport, List[str]]:
    source = path.read_text(encoding="utf-8")
    tokens = tokenize(source)
    parser = Parser(tokens, source)
    rules = parser.parse_file()

    total = ElementReport()
    for rule in rules:
        report = count_rule(rule)
        total.rule_count += report.rule_count
        total.condition_count += report.condition_count
        total.action_count += report.action_count
        total.value_cost += report.value_cost

    return rules, total, parser.errors


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="统计 Overwatch Workshop (.ow) 文件的元素消耗。"
    )
    parser.add_argument("file", type=Path, help="要统计的 .ow 文件路径")
    parser.add_argument(
        "--per-rule",
        action="store_true",
        help="输出每个规则的元素统计明细",
    )
    args = parser.parse_args(argv)

    path: Path = args.file
    if not path.exists():
        print(f"错误：文件不存在 {path}", file=sys.stderr)
        return 1

    rules, total, errors = analyze_file(path)

    print(f"文件：{path}")
    print(f"规则数量：{format_number(total.rule_count)}")
    print(f"条件数量：{format_number(total.condition_count)}")
    print(f"动作数量：{format_number(total.action_count)}")
    print(f"值消耗：  {format_number(total.value_cost)}")
    print(f"总计：    {format_number(total.total)}")
    print(f"上限：    {format_number(MAX_ELEMENTS)}")
    print(f"剩余：    {format_number(MAX_ELEMENTS - total.total)}")

    if errors:
        print("\n解析警告/错误：")
        for err in errors:
            print(f"  - {err}")

    if args.per_rule and rules:
        print("\n按规则明细：")
        for rule in rules:
            report = count_rule(rule)
            print(
                f"  [{format_number(report.total):>6}] {rule.name!r}  "
                f"(规则 1 + 条件 {report.condition_count} + 动作 {report.action_count} + 值 {report.value_cost})"
            )

    return 0


if __name__ == "__main__":
    sys.exit(main())
