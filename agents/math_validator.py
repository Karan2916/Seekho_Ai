"""Agent interface for deterministic SymPy validation."""

from core.math_engine import validate_steps


def run_math_validation(
    question: str,
    steps: list[str],
    problem_type: str = "",
    worksheet_instruction: str = "",
) -> dict:
    return validate_steps(question, steps, problem_type, worksheet_instruction).to_dict()
