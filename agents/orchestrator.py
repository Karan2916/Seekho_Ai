"""Small public entry point to the LangGraph image-analysis workflow."""

from graph.workflow import build_workflow

_workflow = None


def analyze_uploaded_work(image_bytes: bytes, filename: str = "upload") -> dict:
    global _workflow
    if _workflow is None:
        _workflow = build_workflow()
    return _workflow.invoke({"image_bytes": image_bytes, "filename": filename})


def analyze_typed_work(
    question: str,
    steps: list[str],
    problem_type: str = "",
    worksheet_instruction: str = "",
) -> dict:
    from agents.diagnosis_agent import describe_diagnosis
    from agents.math_validator import run_math_validation

    validation = run_math_validation(question, steps, problem_type, worksheet_instruction)
    return {
        "question": question,
        "steps": steps,
        "validation": validation,
        "diagnosis": describe_diagnosis(validation),
        "vision": None,
        "needs_confirmation": False,
        "worksheet_instruction": worksheet_instruction,
        "problem_type": validation["problem_type"],
    }
