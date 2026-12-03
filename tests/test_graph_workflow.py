from graph.routing import after_vision
from graph.workflow import build_workflow


def test_unclear_handwriting_routes_to_confirmation_instead_of_validation():
    assert after_vision({"needs_confirmation": True}) == "review"
    assert after_vision({"needs_confirmation": False}) == "validate"


def test_langgraph_workflow_compiles():
    assert build_workflow() is not None


def test_langgraph_separates_instruction_from_radical_work(monkeypatch):
    vision = {
        "question": "",
        "worksheet_instruction": "Which step is WRONG?",
        "problem_type": "identify_incorrect_step",
        "steps": [
            {"step_number": index, "expression": expression, "confidence": 0.98}
            for index, expression in enumerate(
                ["2", "√(2²)", "√((-2)²)", "((-2)²)^(1/2)", "-2"], start=1
            )
        ],
        "uncertain_regions": [],
        "requires_confirmation": False,
    }
    monkeypatch.setattr("graph.workflow.analyze_image", lambda *_: vision)

    result = build_workflow().invoke({"image_bytes": b"offline-test", "filename": "work.png"})

    assert result["question"] == ""
    assert result["worksheet_instruction"] == "Which step is WRONG?"
    assert result["validation"]["problem_type"] == "identify_incorrect_step"
    assert result["validation"]["first_error_step"] == 5


def test_uncertain_ocr_marks_only_the_low_confidence_step(monkeypatch):
    vision = {
        "question": "Simplify",
        "worksheet_instruction": "Simplify",
        "problem_type": "expression_simplification",
        "steps": [
            {"step_number": 1, "expression": "√(2²)", "confidence": 0.98},
            {"step_number": 2, "expression": "√(2?)", "confidence": 0.31},
            {"step_number": 3, "expression": "2", "confidence": 0.96},
        ],
        "uncertain_regions": ["Step 2: unclear exponent"],
        "requires_confirmation": True,
    }
    monkeypatch.setattr("graph.workflow.analyze_image", lambda *_: vision)

    result = build_workflow().invoke({"image_bytes": b"offline-test", "filename": "work.png"})

    assert [check["status"] for check in result["validation"]["checks"]] == [
        "not_checked",
        "uncertain",
        "not_checked",
    ]
    assert result["validation"]["first_error_step"] is None


def test_consistent_radical_work_is_not_reported_as_a_mistake(monkeypatch):
    vision = {
        "question": "",
        "worksheet_instruction": "Simplify the expression",
        "problem_type": "expression_simplification",
        "steps": [
            {"step_number": 1, "expression": "√(2²)", "confidence": 0.97},
            {"step_number": 2, "expression": "2", "confidence": 0.99},
        ],
        "uncertain_regions": [],
        "requires_confirmation": False,
    }
    monkeypatch.setattr("graph.workflow.analyze_image", lambda *_: vision)

    result = build_workflow().invoke({"image_bytes": b"offline-test", "filename": "work.png"})

    assert result["validation"]["first_error_step"] is None
    assert all(check["status"] == "correct" for check in result["validation"]["checks"])
    assert "preserve" in result["diagnosis"]
