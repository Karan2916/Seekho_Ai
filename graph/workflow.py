"""LangGraph pipeline coordinating vision, deterministic validation, and diagnosis."""

from agents.diagnosis_agent import describe_diagnosis
from agents.math_validator import run_math_validation
from agents.vision_agent import analyze_image
from graph.routing import after_vision
from graph.state import MathMindState


def _vision_node(state: MathMindState) -> dict:
    vision = analyze_image(state["image_bytes"], state.get("filename", "upload"))
    return {
        "vision": vision,
        "question": vision["question"],
        "worksheet_instruction": vision.get("worksheet_instruction", ""),
        "problem_type": vision.get("problem_type", ""),
        "steps": [item["expression"] for item in vision["steps"]],
        "needs_confirmation": bool(vision.get("requires_confirmation")),
    }


def _validation_node(state: MathMindState) -> dict:
    return {
        "validation": run_math_validation(
            state["question"],
            state["steps"],
            state.get("problem_type", ""),
            state.get("worksheet_instruction", ""),
        )
    }


def _diagnosis_node(state: MathMindState) -> dict:
    return {"diagnosis": describe_diagnosis(state["validation"])}


def _review_node(state: MathMindState) -> dict:
    vision = state["vision"]
    uncertain_regions = [str(region).casefold() for region in vision.get("uncertain_regions", [])]
    checks = []
    for item in vision["steps"]:
        step_number = item["step_number"]
        expression = item["expression"]
        step_label = f"step {step_number}"
        is_uncertain = (
            float(item.get("confidence", 0.0)) < 0.72
            or any(
                step_label in region
                or (len(expression.strip()) >= 3 and expression.casefold() in region)
                for region in uncertain_regions
            )
        )
        checks.append(
            {
                "step_number": step_number,
                "expression": expression,
                "status": "uncertain" if is_uncertain else "not_checked",
                "explanation": (
                    "Please confirm this handwriting before mathematical validation."
                    if is_uncertain
                    else "Not checked until the identified handwriting is confirmed."
                ),
            }
        )
    localized_uncertainty = any(check["status"] == "uncertain" for check in checks)
    problem_type = state.get("problem_type") or "step_transformations"
    return {
        "validation": {
            "checks": checks,
            "first_error_step": None,
            "error_category": None,
            "explanation": (
                "I won't guess at unclear handwriting. Confirm the highlighted expression; "
                "other lines have not been marked wrong."
                if localized_uncertainty
                else "I couldn't localize the image uncertainty to one step. Confirm the question "
                "and reconstructed lines; none have been marked wrong."
            ),
            "confidence": "low",
            "problem_type": problem_type,
            "uncertain_regions": vision.get("uncertain_regions", []),
        },
        "diagnosis": "Please confirm the highlighted handwriting before we assess the transformations.",
    }


def build_workflow():
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise RuntimeError("LangGraph is not installed. Install the project requirements.") from exc

    builder = StateGraph(MathMindState)
    builder.add_node("vision", _vision_node)
    builder.add_node("validate", _validation_node)
    builder.add_node("diagnose", _diagnosis_node)
    builder.add_node("review", _review_node)
    builder.add_edge(START, "vision")
    builder.add_conditional_edges(
        "vision", after_vision, {"review": "review", "validate": "validate"}
    )
    builder.add_edge("validate", "diagnose")
    builder.add_edge("diagnose", END)
    builder.add_edge("review", END)
    return builder.compile()
