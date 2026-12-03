"""Conservative deterministic checks for equation and expression transformations."""

import re
from dataclasses import asdict, dataclass
from typing import Optional

from sympy import EmptySet, FiniteSet, S, simplify, solveset

from core.step_parser import MathParseError, equation_symbols, parse_equation, parse_math_line

_INSTRUCTION_PATTERNS = {
    "identify_incorrect_step": re.compile(
        r"\b(which\s+step\s+is\s+wrong|find\s+the\s+error|identify\s+the\s+"
        r"(?:wrong|incorrect)\s+step|which\s+step\s+is\s+incorrect)\b",
        re.IGNORECASE,
    ),
    "equation_solving": re.compile(
        r"\b(solve|find(?:\s+the\s+value\s+of)?)\b", re.IGNORECASE
    ),
    "expression_simplification": re.compile(
        r"\b(simplify|evaluate|calculate|work\s+out)\b", re.IGNORECASE
    ),
    "proof": re.compile(r"\b(prove|show\s+that|verify)\b", re.IGNORECASE),
}


@dataclass
class StepCheck:
    step_number: int
    expression: str
    status: str
    explanation: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ValidationResult:
    checks: list[StepCheck]
    first_error_step: Optional[int]
    error_category: Optional[str]
    explanation: str
    confidence: str
    problem_type: str = "step_transformations"

    def to_dict(self) -> dict:
        return {
            "checks": [check.to_dict() for check in self.checks],
            "first_error_step": self.first_error_step,
            "error_category": self.error_category,
            "explanation": self.explanation,
            "confidence": self.confidence,
            "problem_type": self.problem_type,
        }


def _instruction_type(question: str) -> Optional[str]:
    for problem_type, pattern in _INSTRUCTION_PATTERNS.items():
        if pattern.search(question):
            return problem_type
    return None


def _math_source(question: str) -> str:
    source = question.strip()
    instruction_only = _instruction_type(source)
    if not instruction_only:
        return source
    prefix = re.match(
        r"^\s*(?:solve|simplify|evaluate|calculate|work\s+out|prove|verify|"
        r"show\s+that|find(?:\s+the\s+value\s+of)?)\b",
        source,
        re.IGNORECASE,
    )
    if prefix:
        source = source[prefix.end() :].strip(" \t:?.")
        source = re.sub(
            r"^(?:(?:the\s+)?following(?:\s+(?:expression|equation|problem|statement))?|"
            r"the\s+(?:expression|equation|problem|statement))\s*[:,]?\s*",
            "",
            source,
            flags=re.IGNORECASE,
        )
        if source.casefold() in {
            "",
            "the following",
            "the expression",
            "the equation",
            "the following expression",
            "the following equation",
            "that the following statement is true",
        }:
            return ""
        if (
            len(source.split()) > 1
            and not re.search(r"[0-9=+\-*/^√⁰¹²³⁴⁵⁶⁷⁸⁹()]", source)
        ):
            return ""
        return source
    return ""


def classify_problem(question: str, steps: list[str], declared_type: str = "") -> str:
    """Classify the worksheet task without parsing its natural-language instruction as math."""
    supported = {
        "expression_simplification",
        "equation_solving",
        "step_transformations",
        "identify_incorrect_step",
        "proof",
    }
    instruction_type = _instruction_type(question)
    if instruction_type:
        return instruction_type
    if declared_type in supported:
        return declared_type
    try:
        line_type, _ = parse_math_line(question)
    except MathParseError:
        line_type = ""
    if line_type == "equation":
        return "equation_solving"
    if line_type == "expression":
        return "expression_simplification"
    if steps:
        try:
            line_type, _ = parse_math_line(steps[0])
        except MathParseError:
            return "step_transformations"
        return "equation_solving" if line_type == "equation" else "expression_simplification"
    return "step_transformations"


def _same_solution_set(first, second) -> Optional[bool]:
    if first == second:
        return True
    if isinstance(first, (FiniteSet, type(EmptySet))) and isinstance(
        second, (FiniteSet, type(EmptySet))
    ):
        return first == second
    try:
        left_empty = first.symmetric_difference(second).is_empty
        right_empty = second.symmetric_difference(first).is_empty
        if left_empty is True and right_empty is True:
            return True
        if left_empty is False or right_empty is False:
            return False
    except (AttributeError, NotImplementedError, TypeError):
        pass
    return None


def _equivalent(first: str, second: str) -> Optional[bool]:
    try:
        first_kind, first_value = parse_math_line(first)
        second_kind, second_value = parse_math_line(second)
    except MathParseError:
        return None
    if first_kind != second_kind:
        return None
    if first_kind == "expression":
        difference = simplify(first_value - second_value)
        if difference == 0 or difference.is_zero is True:
            return True
        if difference.is_zero is False:
            return False
        return None

    first_symbols, second_symbols = equation_symbols(first), equation_symbols(second)
    symbols = first_symbols | second_symbols
    if len(symbols) > 1:
        return None
    symbol = next(iter(symbols), None)
    try:
        first_left, first_right = first_value
        second_left, second_right = second_value
        domain = S.Reals if symbol is not None else S.Complexes
        first_set = solveset(first_left - first_right, symbol, domain=domain) if symbol else (
            S.Reals if simplify(first_left - first_right) == 0 else EmptySet
        )
        second_set = solveset(second_left - second_right, symbol, domain=domain) if symbol else (
            S.Reals if simplify(second_left - second_right) == 0 else EmptySet
        )
        return _same_solution_set(first_set, second_set)
    except (NotImplementedError, ValueError, TypeError):
        return None


def _result(
    checks: list[StepCheck],
    first_error: Optional[int],
    category: Optional[str],
    explanation: str,
    confidence: str,
    problem_type: str,
) -> ValidationResult:
    return ValidationResult(
        checks, first_error, category, explanation, confidence, problem_type
    )


def validate_steps(
    question: str,
    steps: list[str],
    problem_type: str = "",
    worksheet_instruction: str = "",
) -> ValidationResult:
    """Compare adjacent equations or expressions and stop at the earliest invalid transition."""
    normalized_steps = [step.strip() for step in steps if step and step.strip()]
    instruction_context = " ".join(
        part for part in (worksheet_instruction.strip(), question.strip()) if part
    )
    classification = classify_problem(instruction_context, normalized_steps, problem_type)
    if not normalized_steps:
        return _result(
            [], None, None, "No mathematical steps were provided.", "low", classification
        )

    checks = [
        StepCheck(index, step, "not_checked", "Waiting for an earlier line to be checked.")
        for index, step in enumerate(normalized_steps, start=1)
    ]
    parsed_steps: list[tuple[str, object]] = []
    parse_failure: tuple[int, str] | None = None
    for index, step in enumerate(normalized_steps):
        try:
            parsed_steps.append(parse_math_line(step))
        except MathParseError as exc:
            parse_failure = (index, str(exc))
            break

    source = _math_source(question)
    if source:
        try:
            parse_math_line(source)
        except MathParseError:
            # A worksheet directive is context, not a mathematical source line.
            if _instruction_type(source) or worksheet_instruction.strip():
                source = ""

    if not source:
        previous = normalized_steps[0]
        checks[0].status = "correct"
        checks[0].explanation = "Starting line; compare the following transformations to this expression."
        start_index = 1
    else:
        previous = source
        start_index = 0

    first_error = None
    for index in range(start_index, len(parsed_steps)):
        current = normalized_steps[index]
        comparison = _equivalent(previous, current)
        if comparison is False:
            first_error = index + 1
            checks[index].status = "incorrect"
            if parsed_steps[index][0] == "expression":
                explanation = (
                    "This expression is not equivalent to the previous line. Recheck how the "
                    "operation changes the value, especially any negative sign or radical."
                )
            else:
                explanation = (
                    "This step changes the equation's solution set, so it no longer follows "
                    "from the line above."
                )
            checks[index].explanation = explanation
            for later in checks[index + 1 :]:
                later.status = "not_checked"
                later.explanation = "Not checked because an earlier step changed the mathematics."
            break
        if comparison is None:
            checks[index].status = "uncertain"
            checks[index].explanation = (
                "I can't verify this transformation with the supported mathematical checks."
            )
            for later in checks[index + 1 :]:
                later.explanation = "Not checked until this transformation is reviewed."
            return _result(
                checks,
                None,
                None,
                f"Step {index + 1} needs review; I won't guess whether it is wrong.",
                "low",
                classification,
            )
        checks[index].status = "correct"
        checks[index].explanation = ""
        previous = current

    if parse_failure:
        failed_index, parse_message = parse_failure
        checks[failed_index].status = "uncertain"
        checks[failed_index].explanation = parse_message
        for later in checks[failed_index + 1 :]:
            later.explanation = "Not checked until the unclear expression is confirmed."
        return _result(
            checks,
            None,
            None,
            f"Please confirm Step {failed_index + 1} before I assess the transformations.",
            "low",
            classification,
        )

    if first_error is None:
        if len(normalized_steps) == 1:
            explanation = "The expression is readable. Add another line if you want me to check a transformation."
        elif classification == "identify_incorrect_step":
            explanation = "No incorrect transformation was identified in the checked steps."
        else:
            explanation = "The checked transformations preserve the mathematical value or solution set."
        return _result(checks, None, None, explanation, "high", classification)

    from core.misconception_detector import diagnose_misconception

    previous_line = normalized_steps[first_error - 2] if first_error > 1 else question
    category, explanation = diagnose_misconception(previous_line, normalized_steps[first_error - 1])
    return _result(checks, first_error, category, explanation, "high", classification)
