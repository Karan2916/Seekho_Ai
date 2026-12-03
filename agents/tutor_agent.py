"""Socratic tutor agent using the configured Azure Responses deployment."""

from services.azure_ai_service import generate_similar_practice, generate_tutor_turn


def tutor_turn(
    *,
    action: str,
    question: str,
    steps: list[str],
    first_error_step: int | None,
    diagnosis: str,
    problem_type: str = "step_transformations",
    worksheet_instruction: str = "",
    analysis_status: str = "mistake",
    history: list[tuple[str, str]],
    language: str = "en",
    hint_level: int = 0,
    progress_step: int = 0,
    progress_total: int = 3,
    learning_preferences: dict | None = None,
    student_response: str = "",
    math_validation: dict | None = None,
) -> dict:
    """Run one persisted student's tutoring turn through the configured Azure model."""
    return generate_tutor_turn(
        action=action,
        question=question,
        steps=steps,
        first_error_step=first_error_step,
        diagnosis=diagnosis,
        problem_type=problem_type,
        worksheet_instruction=worksheet_instruction,
        analysis_status=analysis_status,
        history=history,
        language=language,
        hint_level=hint_level,
        progress_step=progress_step,
        progress_total=progress_total,
        learning_preferences=learning_preferences,
        student_response=student_response,
        math_validation=math_validation,
    )


def create_similar_practice(**context) -> dict:
    """Request a same-concept practice item from the configured Azure model."""
    return generate_similar_practice(**context)
