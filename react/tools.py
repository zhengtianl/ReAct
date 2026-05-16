from __future__ import annotations

import ast
import operator
import re
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    run: Callable[[str], str]


def _safe_eval_arithmetic(expr: str) -> str:
    expr = expr.strip()
    if not expr:
        return "错误：表达式为空。"
    allowed_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
        ast.Mod: operator.mod,
    }

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in allowed_ops:
            left = _eval(node.left)
            right = _eval(node.right)
            return allowed_ops[type(node.op)](left, right)  # type: ignore[misc]
        if isinstance(node, ast.UnaryOp) and type(node.op) in allowed_ops:
            return allowed_ops[type(node.op)](_eval(node.operand))  # type: ignore[misc]
        raise ValueError("不支持的表达式")

    try:
        tree = ast.parse(expr, mode="eval")
        value = _eval(tree.body)
        return str(int(value)) if value == int(value) else str(value)
    except Exception as e:
        return f"计算失败：{e}"


def tool_calculator(expression: str) -> str:
    """计算仅含 + - * / ** % 与括号的算术表达式。"""
    cleaned = re.sub(r"\s+", "", expression)
    if re.search(r"[^0-9+\-*/().%]", cleaned):
        return "错误：仅允许数字与运算符 + - * / ** % 及括号。"
    return _safe_eval_arithmetic(expression)


def tool_finish(answer: str) -> str:
    """结束任务并给出最终答案。参数为面向用户的完整结论。"""
    return answer.strip()


DEFAULT_TOOLS: list[Tool] = [
    Tool(
        name="calculator",
        description="计算算术表达式，例如 `2 + 3 * 4` 或 `(10 - 2) / 4`。",
        run=tool_calculator,
    ),
    Tool(
        name="finish",
        description="当你已有最终答案时调用，参数为完整、简洁的最终回复文本。",
        run=tool_finish,
    ),
]


def format_tool_descriptions(tools: list[Tool]) -> str:
    lines = []
    for t in tools:
        lines.append(f"- {t.name}: {t.description}")
    return "\n".join(lines)
