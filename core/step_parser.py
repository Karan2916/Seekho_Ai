"""A deliberately small, non-evaluating parser for student math expressions."""

import ast
import re
from typing import Any

from sympy import Add, Integer, Mul, Pow, Rational, Symbol

_TOKEN = re.compile(r"\s*(\d+(?:\.\d+)?|[A-Za-z]+|[()+\-*/=^])")
_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


class MathParseError(ValueError):
    """Raised when an expression uses syntax outside the supported math subset."""


def _insert_implicit_multiplication(text: str) -> str:
    text = re.sub(
        r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+",
        lambda match: "^" + match.group().translate(_SUPERSCRIPT_DIGITS),
        text,
    )
    text = text.replace("×", "*").replace("÷", "/").replace("−", "-")
    text = re.sub(r"√\s*(\d+(?:\.\d+)?|[A-Za-z][A-Za-z0-9_]*)", r"sqrt(\1)", text)
    text = text.replace("√", "sqrt")
    if len(text) > 512:
        raise MathParseError("This equation is too long to check safely.")
    tokens = _TOKEN.findall(text)
    if not tokens or "".join(tokens) != re.sub(r"\s+", "", text):
        raise MathParseError("Use numbers, variables, parentheses, and + − × ÷ =.")
    output: list[str] = []
    for token in tokens:
        if output:
            previous = output[-1]
            previous_is_value = (
                previous == ")"
                or previous[0].isdigit()
                or bool(_IDENTIFIER.fullmatch(previous))
            )
            current_starts_value = token == "(" or token[0].isdigit() or bool(
                _IDENTIFIER.fullmatch(token)
            )
            if previous_is_value and current_starts_value and not (
                previous == "sqrt" and token == "("
            ):
                # Adjacent number tokens are invalid (except a decimal, which is one token).
                if previous[0].isdigit() and token[0].isdigit():
                    raise MathParseError("Invalid number format.")
                output.append("*")
        output.append(token)
    return "".join(output).replace("^", "**")


def _from_ast(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if isinstance(node.value, float):
            return Rational(str(node.value))
        return Integer(node.value)
    if isinstance(node, ast.Name) and _IDENTIFIER.fullmatch(node.id):
        return Symbol(node.id)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _from_ast(node.operand)
        return operand if isinstance(node.op, ast.UAdd) else -operand
    if isinstance(node, ast.BinOp):
        left, right = _from_ast(node.left), _from_ast(node.right)
        if isinstance(node.op, ast.Add):
            return Add(left, right)
        if isinstance(node.op, ast.Sub):
            return Add(left, -right)
        if isinstance(node.op, ast.Mult):
            return Mul(left, right)
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.Pow):
            if right.is_number is not True:
                raise MathParseError("Variable exponents are not supported yet.")
            if abs(right) > 12:
                raise MathParseError("Please use an exponent between -12 and 12.")
            return Pow(left, right)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "sqrt"
        and len(node.args) == 1
        and not node.keywords
    ):
        from sympy import sqrt

        return sqrt(_from_ast(node.args[0]))
    raise MathParseError("That expression uses unsupported mathematical syntax.")


def parse_expression(text: str):
    """Parse arithmetic using an AST whitelist; student input is never evaluated."""
    text = re.sub(
        r"^\s*(simplify|evaluate|calculate|work\s+out)\s+",
        "",
        text.strip(),
        flags=re.IGNORECASE,
    )
    normalized = _insert_implicit_multiplication(text)
    try:
        tree = ast.parse(normalized, mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise MathParseError("I couldn't read that expression. Check the symbols and brackets.") from exc
    try:
        return _from_ast(tree.body)
    except ZeroDivisionError as exc:
        raise MathParseError("Division by zero is not defined.") from exc


def parse_equation(text: str) -> tuple[Any, Any]:
    text = re.sub(
        r"^\s*(solve|simplify|evaluate|calculate|work\s+out)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    if text.count("=") != 1:
        raise MathParseError("Write one equation using a single '=' sign.")
    left, right = text.split("=", 1)
    if not left.strip() or not right.strip():
        raise MathParseError("Both sides of the equation need an expression.")
    return parse_expression(left), parse_expression(right)


def parse_math_line(text: str) -> tuple[str, Any]:
    """Parse one safe equation or standalone expression."""
    if text.count("=") == 1:
        left, right = parse_equation(text)
        return "equation", (left, right)
    if "=" in text:
        raise MathParseError("Write at most one equals sign in a mathematical line.")
    return "expression", parse_expression(text)


def equation_symbols(text: str) -> set[Symbol]:
    left, right = parse_equation(text)
    return left.free_symbols | right.free_symbols
