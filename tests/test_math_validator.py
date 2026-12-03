import pytest

from core.math_engine import validate_steps
from core.step_parser import MathParseError, parse_equation


def test_equivalent_algebraic_transformations_are_accepted():
    result = validate_steps(
        "2(x+3)=14",
        ["2(x+3)=14", "2x+6=14", "2x=8", "x=4"],
    )
    assert result.first_error_step is None
    assert all(step.status == "correct" for step in result.checks)


def test_finds_first_distributive_property_error():
    result = validate_steps(
        "2(x+3)=14",
        ["2(x+3)=14", "2x+3=14", "2x=11", "x=5.5"],
    )
    assert result.first_error_step == 2
    assert result.error_category == "Distributive property"
    assert result.checks[1].status == "incorrect"


def test_detects_sign_handling_error():
    result = validate_steps("x+3=7", ["x+3=7", "x-3=7", "x=10"])
    assert result.first_error_step == 2
    assert result.error_category == "Sign handling"


def test_detects_arithmetic_error():
    result = validate_steps("x=2+3", ["x=2+3", "x=6"])
    assert result.first_error_step == 2
    assert result.error_category == "Arithmetic or equation manipulation"


def test_multiple_errors_report_only_earliest():
    result = validate_steps(
        "2(x+3)=14",
        ["2(x+3)=14", "2x+3=14", "2x=12", "x=9"],
    )
    assert result.first_error_step == 2
    assert result.checks[1].status == "incorrect"
    assert result.checks[2].status == "not_checked"


def test_invalid_math_syntax_is_flagged_uncertain_not_guessed():
    result = validate_steps("x+1=2", ["x+1=2", "x=__import__('os').system('whoami')"])
    assert result.first_error_step is None
    assert result.checks[-1].status == "uncertain"


def test_parser_rejects_non_math_syntax_without_evaluating_it():
    with pytest.raises(MathParseError):
        parse_equation("x=__import__('os').system('whoami')")


def test_ambiguous_non_linear_transform_is_reviewed():
    result = validate_steps("x^2=4", ["x^2=4", "x=2"])
    assert result.first_error_step == 2


def test_identify_wrong_step_instruction_is_not_parsed_as_an_equation():
    result = validate_steps(
        "Which step is WRONG?",
        ["2", "√(2²)", "√((-2)²)", "((-2)²)^(1/2)", "-2"],
        "identify_incorrect_step",
    )
    assert result.problem_type == "identify_incorrect_step"
    assert result.first_error_step == 5
    assert [check.status for check in result.checks] == [
        "correct",
        "correct",
        "correct",
        "correct",
        "incorrect",
    ]
    assert result.error_category == "Radicals and negative values"


def test_standalone_radical_expressions_can_be_checked_without_equals_signs():
    result = validate_steps(
        "Simplify the expression",
        ["√(2²)", "√((-2)²)", "((-2)²)^(1/2)"],
    )
    assert result.problem_type == "expression_simplification"
    assert result.first_error_step is None
    assert all(check.status == "correct" for check in result.checks)


def test_expression_validator_preserves_negative_exponent_precedence():
    result = validate_steps("Simplify", ["-2²", "(-2)²", "4"])
    assert result.first_error_step == 2
    assert result.checks[1].status == "incorrect"


def test_quadratic_equivalence_uses_full_real_solution_sets():
    valid = validate_steps(
        "Solve x² = 9",
        ["x² = 9", "x² - 9 = 0", "(x - 3)(x + 3) = 0"],
    )
    invalid = validate_steps("Solve x² = 4", ["x² = 4", "x = 2"])
    assert valid.first_error_step is None
    assert invalid.first_error_step == 2


def test_instruction_with_embedded_equation_and_fraction_expressions():
    equation = validate_steps(
        "Solve the following equation: x² = 4",
        ["x² = 4", "x² - 4 = 0"],
    )
    fractions = validate_steps(
        "Simplify the expression",
        ["(x + 1) / 2", "x / 2 + 1 / 2"],
    )
    assert equation.first_error_step is None
    assert equation.problem_type == "equation_solving"
    assert fractions.first_error_step is None
    assert all(check.status == "correct" for check in fractions.checks)


def test_unreadable_expression_marks_only_that_line_uncertain():
    result = validate_steps(
        "Which step is wrong?",
        ["2", "√(__)", "-2"],
    )
    assert result.first_error_step is None
    assert result.checks[0].status == "correct"
    assert result.checks[1].status == "uncertain"
    assert result.checks[2].status == "not_checked"
