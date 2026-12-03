"""Step review, contextual Azure tutoring, and student learning feedback."""

from dataclasses import asdict
from html import escape
import re

import streamlit as st

from agents.orchestrator import analyze_typed_work
from agents.tutor_agent import create_similar_practice, tutor_turn
from core.tutoring_engine import TutoringState
from core.math_engine import validate_steps
from core.step_parser import MathParseError, parse_math_line
from services.azure_ai_service import (
    AzureConfigurationError,
    AzureServiceError,
    PracticeGenerationError,
)
from services.student_store import StudentStore
from ui.components import render_replay
from ui.navigation import set_page


def _status_text(status: str) -> str:
    return status.replace("_", " ").title()


def _prefers(profile: dict, key: str) -> bool:
    preference = profile["learning_preferences"][key]
    return preference["responses"] >= 2 and preference["helpful"] > preference["not_helpful"]


def _initial_tutor_state(profile: dict, validation: dict, language: str) -> TutoringState:
    preferences = profile["learning_preferences"]
    first_hint = preferences["understands_after_first_hint"]
    multiple_hints = preferences["needs_multiple_hints"]
    return TutoringState(
        language=language,
        misconception=str(validation.get("error_category") or ""),
        prefers_worked_examples=_prefers(profile, "worked_examples"),
        prefers_visual_explanations=_prefers(profile, "visual_explanations"),
        prefers_simpler_language=_prefers(profile, "simpler_language"),
        prefers_progressive_challenge=(
            first_hint["sessions"] >= 2
            and first_hint["successes"] / first_hint["sessions"] >= 0.6
        ),
        prefers_smaller_steps=(
            multiple_hints["total_sessions"] >= 2
            and multiple_hints["sessions"] / multiple_hints["total_sessions"] >= 0.5
        ),
    )


def _save_confirmed_reconstruction(
    store: StudentStore, user_id: int, practice_id: str, result: dict
) -> None:
    store.update_practice(
        user_id,
        practice_id,
        result=result,
        hints_used=0,
        understanding="PARTIALLY_CONFUSED",
        tutor_state={},
    )


def _tutor_state(record: dict, profile: dict, validation: dict, language: str) -> dict:
    saved = record["tutor_state"]
    if saved:
        state = dict(saved)
        state.setdefault(
            "demonstrated_steps",
            3 if record["understanding"] == "UNDERSTANDS" else 0,
        )
        state.setdefault("visible_hint", "")
        return state
    return {
        **asdict(_initial_tutor_state(profile, validation, language)),
        "demonstrated_steps": 0,
        "visible_hint": "",
    }


def _tutor_preferences(state: dict) -> dict:
    return {
        "worked_examples": bool(state.get("prefers_worked_examples")),
        "visual_explanations": bool(state.get("prefers_visual_explanations")),
        "simpler_language": bool(state.get("prefers_simpler_language")),
        "progressive_challenge": bool(state.get("prefers_progressive_challenge")),
        "smaller_steps": bool(state.get("prefers_smaller_steps")),
    }


def _tutor_context(
    result: dict, validation: dict, analysis_status: str | None = None
) -> dict:
    statuses = {check.get("status") for check in validation.get("checks", [])}
    analysis_status = analysis_status or (
        "mistake"
        if validation.get("first_error_step")
        else "uncertain"
        if validation.get("confidence") == "low" or "uncertain" in statuses
        else "consistent"
    )
    return {
        "question": str(result.get("question", "")),
        "steps": [str(step) for step in result.get("steps", [])],
        "first_error_step": validation.get("first_error_step"),
        "diagnosis": str(
            result.get("diagnosis")
            or validation.get("explanation")
            or validation.get("error_category")
            or ""
        ),
        "problem_type": str(
            result.get("problem_type")
            or validation.get("problem_type")
            or "step_transformations"
        ),
        "worksheet_instruction": str(result.get("worksheet_instruction", "")),
        "analysis_status": analysis_status,
    }


def _is_affirmation_only(response: str) -> bool:
    normalized = re.sub(r"[^a-z\s']", " ", response.casefold())
    normalized = " ".join(normalized.split())
    return normalized in {
        "yes",
        "yes i understand",
        "yes i do",
        "i understand",
        "i got it",
        "got it",
        "okay",
        "ok",
        "i know",
        "understood",
    }


def _ask_tutor(
    store: StudentStore,
    user_id: int,
    record: dict,
    profile: dict,
    validation: dict,
    language: str,
    *,
    action: str,
    hint_level: int = 0,
    student_response: str = "",
    math_validation: dict | None = None,
) -> dict:
    state = _tutor_state(record, profile, validation, language)
    exercise = state.get("similar_practice") or {}
    tutor_analysis_status = "practice" if exercise else None
    affirmation_only = (
        action == "response" and _is_affirmation_only(student_response)
    )
    if affirmation_only and not exercise:
        math_validation = {"status": "affirmation_only"}
    history = [
        ("assistant" if role == "tutor" else "user", message)
        for role, message in store.get_tutor_events(user_id, record["id"])
    ]
    turn = tutor_turn(
        action=action,
        **_tutor_context(record["analysis"], validation, tutor_analysis_status),
        history=history,
        language=language,
        hint_level=hint_level,
        progress_step=min(
            int(state.get("demonstrated_steps", 0))
            + int(action == "response"),
            1 if exercise else 3,
        ),
        progress_total=1 if exercise else 3,
        learning_preferences=_tutor_preferences(state),
        student_response=student_response,
        math_validation=math_validation,
    )
    if affirmation_only and not exercise:
        turn["understanding"] = "PARTIALLY_CONFUSED"
        turn["message"] = (
            "I hear that you feel ready. To check your understanding, show me the mathematical "
            "step you would take and why."
        )
    if action == "review":
        store.add_tutor_event(user_id, record["id"], "student", student_response.strip())
        store.add_tutor_event(user_id, record["id"], "tutor", turn["message"])
        store.update_practice(
            user_id,
            record["id"],
            tutor_interactions=record["tutor_interactions"] + 1,
            tutor_state=state,
        )
    elif action == "response" and exercise:
        assessment = (math_validation or {}).get("status")
        understanding = {
            "correct": "UNDERSTANDS",
            "incorrect": "STILL_CONFUSED",
        }.get(assessment, "PARTIALLY_CONFUSED")
        state["demonstrated_steps"] = int(assessment == "correct")
        state["understanding"] = understanding
        state["exercise_attempts"] = int(state.get("exercise_attempts", 0)) + 1
        state["last_exercise_assessment"] = assessment or "uncertain"
        state["last_exercise_validation"] = {
            "status": assessment or "uncertain",
            "explanation": (math_validation or {}).get("explanation", ""),
        }
        state["visible_hint"] = ""
        store.add_tutor_event(user_id, record["id"], "student", student_response.strip())
        store.add_tutor_event(user_id, record["id"], "tutor", turn["message"])
        store.update_practice(
            user_id,
            record["id"],
            hints_used=int(state.get("hints_used", 0)),
            tutor_interactions=record["tutor_interactions"] + 1,
            understanding=understanding,
            independent_correction=(
                assessment == "correct"
                and int(state.get("hints_used", 0)) == 0
            ),
            tutor_state=state,
        )
    elif action == "response":
        understanding = turn["understanding"]
        demonstrated_steps = int(state.get("demonstrated_steps", 0))
        if understanding == "UNDERSTANDS":
            demonstrated_steps = min(demonstrated_steps + 1, 3)
            understanding = (
                "UNDERSTANDS" if demonstrated_steps == 3 else "PARTIALLY_CONFUSED"
            )
        state.update(
            understanding=understanding,
            demonstrated_steps=demonstrated_steps,
            incorrect_responses=int(state.get("incorrect_responses", 0))
            + int(understanding == "STILL_CONFUSED"),
            hints_used=int(state.get("hints_used", 0)),
            visible_hint="",
        )
        first_hint_success = record["first_hint_success"] or (
            understanding == "UNDERSTANDS" and state["hints_used"] <= 1
        )
        store.add_tutor_event(user_id, record["id"], "student", student_response.strip())
        store.add_tutor_event(user_id, record["id"], "tutor", turn["message"])
        store.update_practice(
            user_id,
            record["id"],
            hints_used=state["hints_used"],
            tutor_interactions=record["tutor_interactions"] + 1,
            understanding=understanding,
            independent_correction=understanding == "UNDERSTANDS",
            first_hint_success=first_hint_success,
            required_multiple_hints=record["required_multiple_hints"]
            or state["hints_used"] > 1,
            tutor_state=state,
        )
    else:
        state["hints_used"] = int(state.get("hints_used", 0)) + 1
        state["visible_hint"] = turn["message"]
        store.add_tutor_event(user_id, record["id"], "tutor", turn["message"])
        store.update_practice(
            user_id,
            record["id"],
            hints_used=state["hints_used"],
            tutor_state=state,
        )
    return state


def _render_tutor_opening(
    store: StudentStore,
    user_id: int,
    record: dict,
    profile: dict,
    validation: dict,
    language: str,
) -> None:
    if store.get_tutor_events(user_id, record["id"]):
        return
    state = _tutor_state(record, profile, validation, language)
    total_steps = max(3, len(record["analysis"].get("steps", [])))
    try:
        turn = tutor_turn(
            action="opening",
            **_tutor_context(
                record["analysis"],
                validation,
                "practice" if state.get("similar_practice") else None,
            ),
            history=[],
            language=language,
            progress_step=int(state.get("demonstrated_steps", 0)),
            progress_total=1 if (state.get("similar_practice") or {}) else 3,
            learning_preferences=_tutor_preferences(state),
            math_validation=None,
        )
    except (AzureConfigurationError, AzureServiceError) as exc:
        st.error(str(exc))
        return
    store.add_tutor_event(user_id, record["id"], "tutor", turn["message"])
    store.update_practice(
        user_id,
        record["id"],
        tutor_state=_tutor_state(record, profile, validation, language),
    )


def _validate_generated_practice(
    generated: dict,
    source_question: str,
    source_misconception: str,
    source_diagnosis: str,
) -> dict:
    task = str(generated.get("task", "")).strip()
    steps = generated.get("steps")
    answer = str(generated.get("expected_answer", "")).strip()
    concept = str(generated.get("concept", "")).strip()
    problem_type = str(generated.get("problem_type", "")).strip()
    if (
        not task
        or not concept
        or not isinstance(steps, list)
        or not steps
        or not answer
        or any(not isinstance(step, str) or not step.strip() for step in steps)
    ):
        raise ValueError("The generated exercise is incomplete.")
    if not _concept_matches(
        source_question, source_misconception, source_diagnosis, concept
    ):
        raise ValueError("The generated exercise does not test the original concept.")

    if problem_type == "expression_simplification":
        if not re.search(r"\b(simplify|evaluate|find)\b", task, re.IGNORECASE):
            raise ValueError("The generated expression does not say what the student must find.")
        if not 1 <= len(steps) <= 6:
            raise ValueError("The generated expression has an invalid number of steps.")
        for expression in [*steps, answer]:
            kind, _ = parse_math_line(expression)
            if kind != "expression":
                raise ValueError("Generated practice contains a non-expression line.")
        chain = validate_steps("", steps, "expression_simplification")
        if chain.confidence != "high" or chain.first_error_step or any(
            check.status != "correct" for check in chain.checks
        ):
            raise ValueError("The generated mathematical steps are not equivalent.")
        answer_check = validate_steps(
            "",
            [steps[-1], answer],
            "expression_simplification",
        )
        if (
            answer_check.confidence != "high"
            or answer_check.first_error_step
            or any(check.status != "correct" for check in answer_check.checks)
        ):
            raise ValueError("The generated answer does not match the expression.")
        return {
            "task": task,
            "steps": [step.strip() for step in steps],
            "expected_answer": answer,
            "concept": concept,
            "problem_type": problem_type,
            "validation": chain.to_dict(),
        }

    if problem_type == "identify_incorrect_step":
        if not re.search(r"\b(which|identify|find)\b", task, re.IGNORECASE):
            raise ValueError("The generated question does not ask which step is incorrect.")
        if len(steps) < 3 or len(steps) > 8:
            raise ValueError("The generated transformation sequence has an invalid length.")
        if not re.fullmatch(r"\d+", answer):
            raise ValueError("The expected incorrect-step answer must be a step number.")
        if any(parse_math_line(expression)[0] != "expression" for expression in steps):
            raise ValueError("The generated sequence contains an unsupported equation.")
        chain = validate_steps(task, steps, "identify_incorrect_step")
        if (
            chain.confidence != "high"
            or chain.first_error_step is None
            or chain.first_error_step != int(answer)
        ):
            raise ValueError("The expected incorrect step does not match the checked sequence.")
        return {
            "task": task,
            "steps": [step.strip() for step in steps],
            "expected_answer": answer,
            "concept": concept,
            "problem_type": problem_type,
            "validation": chain.to_dict(),
        }
    raise ValueError("The generated practice type is not supported.")


def _concept_matches(
    question: str, misconception: str, diagnosis: str, generated_concept: str
) -> bool:
    vocabulary = {
        "radical": {"radical", "root", "sqrt"},
        "exponent": {"exponent", "power", "squared", "squared"},
        "negative": {"negative", "sign", "minus"},
        "distributive": {"distributive", "distribute", "bracket", "expand"},
        "fraction": {"fraction", "numerator", "denominator", "divide"},
        "quadratic": {"quadratic", "factor", "roots"},
        "equation": {"equation", "balance", "solve"},
    }
    source = " ".join((question, misconception, diagnosis)).casefold()
    target = generated_concept.casefold()
    aliases = set()
    for terms in vocabulary.values():
        if any(term in source for term in terms):
            aliases.update(terms)
    if not aliases:
        return True
    return any(term in target for term in aliases)


def _create_similar_practice(
    store: StudentStore,
    user_id: int,
    record: dict,
    language: str,
) -> str | None:
    analysis = record["analysis"]
    validation = analysis.get("validation", {})
    record_state = _tutor_state(
        record,
        store.get_profile(user_id),
        validation,
        language,
    )
    existing_exercise = record_state.get("similar_practice") or {}
    source_record = (
        store.get_practice(user_id, existing_exercise["source_practice_id"])
        if existing_exercise.get("source_practice_id")
        else None
    )
    source_analysis = source_record["analysis"] if source_record else {}
    source_validation = source_analysis.get("validation", {})
    history = [
        ("assistant" if role == "tutor" else "user", message)
        for role, message in store.get_tutor_events(user_id, record["id"])
    ]
    source_question = str(analysis.get("question", ""))
    source_misconception = str(
        source_validation.get("error_category")
        or validation.get("error_category")
        or record.get("error_category")
        or existing_exercise.get("concept")
        or ""
    )
    source_diagnosis = str(
        source_analysis.get("diagnosis")
        or source_validation.get("explanation")
        or analysis.get("diagnosis")
        or validation.get("explanation")
        or ""
    )
    generation_feedback = ""
    validated = None
    for attempt in range(3):
        try:
            generated = create_similar_practice(
                question=source_question,
                problem_type=str(
            analysis.get("problem_type")
            or validation.get("problem_type")
            or "step_transformations"
                ),
                misconception=source_misconception,
                diagnosis=source_diagnosis,
                history=history,
                retry_feedback=generation_feedback,
            )
            validated = _validate_generated_practice(
                generated,
                source_question,
                source_misconception,
                source_diagnosis,
            )
            break
        except (ValueError, PracticeGenerationError) as exc:
            generation_feedback = str(exc)
    if validated is None:
        return None

    exercise_result = {
        "question": validated["task"],
        "worksheet_instruction": validated["task"],
        "problem_type": validated["problem_type"],
        "steps": validated["steps"],
        "validation": {
            "checks": [],
            "first_error_step": None,
            "error_category": None,
            "explanation": "Try this related question independently before asking for a hint.",
            "confidence": "high",
            "problem_type": validated["problem_type"],
        },
        "diagnosis": validated["concept"],
        "vision": {"topic": validated["concept"]},
        "needs_confirmation": False,
    }
    new_practice_id = store.save_practice(user_id, exercise_result)
    new_record = store.get_practice(user_id, new_practice_id)
    state = _tutor_state(
        new_record,
        store.get_profile(user_id),
        exercise_result["validation"],
        language,
    )
    state.update(
        demonstrated_steps=0,
        similar_practice={
            "expected_answer": validated["expected_answer"],
            "concept": validated["concept"],
            "source_practice_id": (
                existing_exercise.get("source_practice_id") or record["id"]
            ),
            "task": validated["task"],
            "problem_type": validated["problem_type"],
            "steps": validated["steps"],
            "generated_validation": validated["validation"],
        },
    )
    store.update_practice(user_id, new_practice_id, tutor_state=state)
    return new_practice_id


def _classify_post_tutor_intent(response: str) -> str:
    normalized = re.sub(r"[^a-z0-9\s']", " ", response.casefold())
    normalized = " ".join(normalized.split())
    if re.search(
        r"\b(explain again|explain it again|review (?:this )?(?:concept|step)|"
        r"i (?:do not|don't|dont) understand|i'm confused|im confused|"
        r"still confused|clarify|go over (?:it|this) again)\b",
        normalized,
    ):
        return "review"
    if normalized in {"yes", "yes please", "another one", "one more", "more practice"} or re.search(
        r"\b(another (?:one|question|problem|example)|give me (?:a )?(?:question|problem|example)|"
        r"(?:practice|try) (?:a )?(?:similar|new|another)|similar question)\b",
        normalized,
    ):
        return "practice"
    return "ambiguous"


def _handle_tutor_response(
    store: StudentStore,
    user_id: int,
    record: dict,
    profile: dict,
    validation: dict,
    language: str,
    response: str,
) -> str:
    state = _tutor_state(record, profile, validation, language)
    if record["understanding"] == "UNDERSTANDS" and not state.get("similar_practice"):
        intent = _classify_post_tutor_intent(response)
        if intent == "practice":
            return _create_similar_practice(store, user_id, record, language)
        if intent == "review":
            _ask_tutor(
                store,
                user_id,
                record,
                profile,
                validation,
                language,
                action="review",
                student_response=response,
            )
            return ""
        if _is_affirmation_only(response):
            store.add_tutor_event(user_id, record["id"], "student", response.strip())
            store.add_tutor_event(
                user_id,
                record["id"],
                "tutor",
                "I hear that you feel ready. To check your understanding, show me the mathematical "
                "step you would take and why.",
            )
            return ""
        store.add_tutor_event(user_id, record["id"], "student", response.strip())
        store.add_tutor_event(
            user_id,
            record["id"],
            "tutor",
            "Would you like to practice a similar question or review this concept?",
        )
        return ""

    math_validation = None
    exercise = state.get("similar_practice") or {}
    if exercise:
        if exercise.get("problem_type") == "identify_incorrect_step":
            expected_step = str(exercise.get("expected_answer", ""))
            match = re.search(r"\b(?:step\s*)?(\d+)\b", response, re.IGNORECASE)
            has_reasoning = bool(
                re.search(r"\b(because|since|as|when|changes|doesn't|does not)\b", response, re.I)
                and len(response.split()) >= 5
            )
            if not match:
                answer_status = "uncertain"
                explanation = "Include the step number and explain what changes in that step."
            elif match.group(1) != expected_step:
                answer_status = "incorrect"
                explanation = "That step number doesn't match the first invalid transformation."
            elif not has_reasoning:
                answer_status = "uncertain"
                explanation = "The step number looks right; explain why that transformation is invalid."
            else:
                answer_status = "correct"
                explanation = "The selected step matches the validated first invalid transformation."
        else:
            answer_parts = re.split(
                r"\b(?:because|since|as)\b",
                response.strip(),
                maxsplit=1,
                flags=re.IGNORECASE,
            )
            has_reasoning = len(answer_parts) == 2 and len(answer_parts[1].split()) >= 4
            try:
                answer_check = validate_steps(
                    "",
                    [answer_parts[0].strip(), exercise["expected_answer"]],
                    "expression_simplification",
                )
            except (MathParseError, KeyError, ValueError):
                answer_check = None
            if answer_check is None:
                answer_status = "uncertain"
                explanation = "Enter a mathematical answer, then briefly explain why it makes sense."
            elif answer_check.first_error_step == 2:
                answer_status = "incorrect"
                explanation = answer_check.explanation
            elif (
                answer_check.confidence == "high"
                and len(answer_check.checks) > 1
                and all(check.status == "correct" for check in answer_check.checks)
            ):
                answer_status = "correct" if has_reasoning else "uncertain"
                explanation = (
                    "The answer matches. Add a brief reason to show how you applied the concept."
                    if not has_reasoning
                    else answer_check.explanation
                )
            else:
                answer_status = "uncertain"
                explanation = answer_check.explanation
        math_validation = {
            "status": answer_status,
            "explanation": explanation,
        }
    _ask_tutor(
        store,
        user_id,
        record,
        profile,
        validation,
        language,
        action="response",
        student_response=response,
        math_validation=math_validation,
    )
    return ""


def _collect_feedback(store: StudentStore, user_id: int, practice_id: str, record: dict) -> None:
    if record["tutor_interactions"] == 0:
        return
    st.divider()
    st.subheader("What helped you today?")
    labels = {
        "worked_examples": "A worked example",
        "visual_explanations": "A visual explanation",
        "simpler_language": "A simpler explanation",
    }
    with st.form(f"learning_feedback_{practice_id}"):
        selected = st.multiselect(
            "Select the explanations that helped",
            list(labels.values()),
            default=[
                label for key, label in labels.items()
                if record["feedback"].get(key) is True
            ],
            key=f"feedback_helped_{practice_id}",
        )
        submitted = st.form_submit_button("Save learning feedback")
    if submitted:
        store.save_feedback(
            user_id,
            practice_id,
            {key: label in selected for key, label in labels.items()},
        )
        st.success("Your learning profile has been updated.")


def render_analysis(
    store: StudentStore,
    user_id: int,
    practice_id: str,
    profile: dict,
    language: str = "en",
) -> None:
    record = store.get_practice(user_id, practice_id)
    if not record:
        st.error("This practice session isn't available in your account.")
        return
    result = record["analysis"]
    validation = result.get("validation", {})
    current_state = _tutor_state(record, profile, validation, language)
    similar_practice = current_state.get("similar_practice") or {}
    question = str(result.get("question", "")).strip()
    instruction = str(result.get("worksheet_instruction", "")).strip()
    steps = [str(step) for step in result.get("steps", [])]
    error_step = validation.get("first_error_step")
    checks = validation.get("checks", [])
    uncertain = (
        bool(result.get("needs_confirmation"))
        or validation.get("confidence") == "low"
        or any(check.get("status") == "uncertain" for check in checks)
    )
    topic = record["topic"] or (result.get("vision") or {}).get("topic") or "Mathematics"

    upload_column, title_column, mode_column = st.columns(
        [1.15, 2.55, 1.25], vertical_alignment="center"
    )
    with upload_column:
        st.button(
            "Upload another",
            key="analysis_upload_another",
            icon=":material/arrow_back:",
            on_click=set_page,
            args=("Solve a Problem",),
        )
    with title_column:
        st.markdown(
            f'<h1 class="analysis-page-title">{escape(str(topic))} · Step Review</h1>',
            unsafe_allow_html=True,
        )
    with mode_column:
        st.markdown(
            '<div class="mode-badge"><span class="material-symbols-outlined">psychology</span>'
            'First-mistake Socratic mode</div>',
            unsafe_allow_html=True,
        )

    solution_column, tutor_column = st.columns([1.05, 0.95], gap="large")
    with solution_column:
        with st.container(key="solution_panel"):
            st.markdown(
                f'<div class="analysis-card-heading"><h2>Your Solution</h2>'
                f'<span>{escape(question or instruction or "Review your working")}</span></div>',
                unsafe_allow_html=True,
            )
            if record["image_bytes"]:
                st.image(
                    record["image_bytes"],
                    caption=f"Uploaded handwritten work · Reconstructed into {len(steps)} steps",
                    use_container_width=True,
                )
            st.markdown(
                f'<div class="equation-row"><span>'
                f'{"Practice question" if similar_practice else "Worksheet instruction" if instruction else "Original question"}</span>'
                f'<code>{escape(question if similar_practice else instruction or question or "Question inferred from your working")}</code></div>',
                unsafe_allow_html=True,
            )
            if steps:
                for index, step in enumerate(steps, start=1):
                    check = checks[index - 1] if index <= len(checks) else {}
                    status = check.get("status", "")
                    is_first_mistake = (
                        not similar_practice
                        and (error_step == index or status == "incorrect")
                    )
                    if similar_practice:
                        badge = ""
                        caption = ""
                        step_class = "solution-step"
                    elif is_first_mistake:
                        badge = (
                            '<span class="step-status step-status-warning">'
                            '<span class="material-symbols-outlined">error</span>First mistake</span>'
                        )
                        caption = str(
                            validation.get("explanation")
                            or result.get("diagnosis")
                            or "Review how this step follows from the line above."
                        )
                        step_class = "solution-step solution-step-warning"
                    elif error_step and index > error_step:
                        label = (
                            f"Follows from Step {error_step}"
                            if index == error_step + 1
                            else f"Re-check after Step {error_step}"
                        )
                        badge = f'<span class="step-status">{escape(label)}</span>'
                        caption = ""
                        step_class = "solution-step"
                    elif status == "uncertain":
                        badge = '<span class="step-status step-status-warning">Please review</span>'
                        caption = str(check.get("explanation") or "Confirm this handwriting.")
                        step_class = "solution-step solution-step-warning"
                    elif status == "not_checked":
                        badge = '<span class="step-status">Not checked</span>'
                        caption = str(check.get("explanation") or "")
                        step_class = "solution-step"
                    else:
                        badge = '<span class="step-status step-status-good">Checked</span>'
                        caption = ""
                        step_class = "solution-step"
                    note = (
                        f'<p class="solution-step-note">{escape(caption)}</p>'
                        if caption
                        else ""
                    )
                    st.markdown(
                        f'<div class="{step_class}"><div class="solution-step-main">'
                        f'<span class="step-number">{index}</span><code>{escape(step)}</code>'
                        f'{badge}</div>{note}</div>',
                        unsafe_allow_html=True,
                    )
            elif similar_practice:
                st.info("Work it out independently, then enter your simplified expression in the tutor panel.")
            else:
                st.info("No steps were reconstructed. Please upload the work again.")

            if uncertain:
                st.warning(
                    validation.get(
                        "explanation",
                        "Confirm the highlighted handwriting before mathematical checking.",
                    )
                )
                with st.form(f"confirm_reconstruction_{practice_id}"):
                    confirmed_question = st.text_input(
                        "Confirm the question or worksheet instruction",
                        value=question or instruction,
                    )
                    confirmed_steps = st.text_area(
                        "Correct the transcription if needed",
                        value="\n".join(steps),
                        height=130,
                    )
                    confirmed = st.form_submit_button("Confirm reconstruction & check")
                if confirmed:
                    corrected_steps = [
                        line.strip() for line in confirmed_steps.splitlines() if line.strip()
                    ]
                    if not confirmed_question.strip() or not corrected_steps:
                        st.error("Please confirm a question and at least one equation step.")
                    else:
                        updated = analyze_typed_work(
                            confirmed_question.strip(),
                            corrected_steps,
                            worksheet_instruction=(
                                confirmed_question.strip()
                                if not question and instruction
                                else instruction
                            ),
                        )
                        updated["vision"] = result.get("vision")
                        updated["needs_confirmation"] = False
                        _save_confirmed_reconstruction(
                            store, user_id, practice_id, updated
                        )
                        st.rerun()
            elif error_step:
                st.markdown(
                    f'<div class="diagnosis-card"><div class="eyebrow">'
                    f'WHY STEP {error_step} NEEDS A SECOND LOOK</div>'
                    f'<div class="card-copy">{escape(str(result.get("diagnosis") or validation.get("explanation", "")))}</div></div>',
                    unsafe_allow_html=True,
                )
            elif uncertain:
                st.markdown(
                    f'<div class="diagnosis-card diagnosis-card-neutral">'
                    f'{escape(str(validation.get("explanation", "Please confirm the highlighted handwriting.")))}</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="diagnosis-card diagnosis-card-neutral">'
                    f'These steps appear mathematically consistent. '
                    f'{escape(str(validation.get("explanation", "")))}</div>',
                    unsafe_allow_html=True,
                )

    with tutor_column:
        with st.container(key="tutor_panel"):
            st.markdown(
                '<div class="tutor-heading"><div class="tutor-title">'
                '<span class="tutor-icon material-symbols-outlined">psychology</span>'
                '<h2>Your AI Tutor</h2></div></div>',
                unsafe_allow_html=True,
            )
            _render_tutor_opening(
                store, user_id, record, profile, validation, language
            )
            record = store.get_practice(user_id, practice_id)
            state = _tutor_state(record, profile, validation, language)
            similar_practice = state.get("similar_practice") or {}
            total_steps = 1 if similar_practice else 3
            progress_step = min(
                max(0, int(state.get("demonstrated_steps", 0))), total_steps
            )
            progress_percent = round(progress_step / total_steps * 100)
            progress_label = (
                f"Understanding demonstrated – {progress_step} of {total_steps}"
                if error_step
                else f"Practice answer – {progress_step} of {total_steps}"
                if similar_practice
                else "Clarifying the handwriting"
                if uncertain
                else f"Understanding demonstrated – {progress_step} of {total_steps}"
            )
            st.markdown(
                '<div class="tutor-progress-label">'
                f'<span>{escape(progress_label)}</span>'
                f'<span>{progress_percent}%</span></div>'
                f'<div class="tutor-progress-track"><div class="tutor-progress-fill" '
                f'style="width:{progress_percent}%"></div></div>',
                unsafe_allow_html=True,
            )
            events = store.get_tutor_events(user_id, practice_id)
            latest_tutor = next(
                (message for role, message in reversed(events) if role == "tutor"), ""
            )
            latest_student = next(
                (message for role, message in reversed(events) if role == "student"), ""
            )
            if latest_student:
                st.markdown(
                    f'<div class="student-response-bubble"><span>Your last response</span>'
                    f'<p>{escape(latest_student)}</p></div>',
                    unsafe_allow_html=True,
                )
            if latest_tutor:
                opening_greeting = (
                    '<p class="tutor-encouragement">'
                    'Good attempt! Let’s look carefully at your first step.</p>'
                    if not latest_student
                    else ""
                )
                st.markdown(
                    f'<div class="tutor-message">{opening_greeting}'
                    f'<p>{escape(latest_tutor)}</p></div>',
                    unsafe_allow_html=True,
                )
            else:
                fallback_message = (
                    "I’m not certain about the highlighted handwriting yet. Which symbol or "
                    "expression should we confirm?"
                    if uncertain
                    else "Your checked steps appear consistent. Would you like to review a step "
                    "or practise the idea with a new example?"
                    if not error_step
                    else "Good attempt! Let’s look carefully at the first step that needs another look."
                )
                st.markdown(
                    f'<div class="tutor-message"><p>{escape(fallback_message)}</p></div>',
                    unsafe_allow_html=True,
                )
            if len(events) > 2:
                with st.expander("Earlier conversation"):
                    render_replay(
                        [(role.title(), message) for role, message in events[:-2]]
                    )

            visible_hint = str(state.get("visible_hint", ""))
            if visible_hint:
                st.markdown(
                    '<div class="hint-card"><div class="hint-card-title">'
                    '<span class="material-symbols-outlined">lightbulb</span>'
                    f'Hint {int(state.get("hints_used", 0))}</div>'
                    f'<p>{escape(visible_hint)}</p></div>',
                    unsafe_allow_html=True,
                )

            hint_column, more_hint_column = st.columns([0.75, 1.25])
            with hint_column:
                request_hint = st.button(
                    "Hint",
                    key=f"tutor_hint_{practice_id}",
                    icon=":material/lightbulb:",
                    disabled=record["understanding"] == "UNDERSTANDS",
                    use_container_width=True,
                )
            with more_hint_column:
                request_more_hint = st.button(
                    "Show another hint",
                    key=f"tutor_more_hint_{practice_id}",
                    disabled=record["understanding"] == "UNDERSTANDS",
                    use_container_width=True,
                )
            if request_hint or request_more_hint:
                try:
                    _ask_tutor(
                        store,
                        user_id,
                        record,
                        profile,
                        validation,
                        language,
                        action="hint",
                        hint_level=int(state.get("hints_used", 0)) + 1,
                    )
                except (AzureConfigurationError, AzureServiceError) as exc:
                    st.error(str(exc))
                else:
                    st.rerun()

            if record["understanding"] == "UNDERSTANDS":
                st.success("You demonstrated your understanding independently.")
                practice_choice, review_choice = st.columns(2)
                with practice_choice:
                    start_practice = st.button(
                        "Practice a similar question",
                        key=f"tutor_similar_practice_{practice_id}",
                        type="primary",
                        use_container_width=True,
                    )
                with review_choice:
                    review_concept = st.button(
                        "Review this concept",
                        key=f"tutor_review_concept_{practice_id}",
                        use_container_width=True,
                    )
                if start_practice:
                    try:
                        new_id = _create_similar_practice(
                            store, user_id, record, language
                        )
                    except (AzureConfigurationError, AzureServiceError) as exc:
                        st.warning(
                            "I couldn't prepare a reliably checked practice question right now. "
                            "Your completed session is unchanged; choose concept review or try again."
                        )
                    else:
                        if new_id:
                            st.session_state["active_practice_id"] = new_id
                            st.session_state["page"] = "Analysis"
                            st.rerun()
                        else:
                            st.warning(
                                "I couldn't prepare a reliably checked practice question after "
                                "three attempts. Your completed session is unchanged; review the "
                                "concept or try again."
                            )
                if review_concept:
                    try:
                        _ask_tutor(
                            store,
                            user_id,
                            record,
                            profile,
                            validation,
                            language,
                            action="review",
                            student_response="Please review this concept with me.",
                        )
                    except (AzureConfigurationError, AzureServiceError) as exc:
                        st.error(str(exc))
                    else:
                        st.rerun()
                with st.form(f"tutor_next_action_{practice_id}", clear_on_submit=True):
                    next_action = st.text_input(
                        "Or tell your tutor what you'd like",
                        placeholder="For example: yes, another one, or explain again",
                    )
                    choose_action = st.form_submit_button("Continue")
                if choose_action:
                    if not next_action.strip():
                        st.warning("Choose practice or concept review.")
                    else:
                        try:
                            new_id = _handle_tutor_response(
                                store,
                                user_id,
                                record,
                                profile,
                                validation,
                                language,
                                next_action,
                            )
                        except (AzureConfigurationError, AzureServiceError) as exc:
                            st.warning(
                                "I couldn't prepare a reliably checked practice question right now. "
                                "Your completed session is unchanged; choose concept review or try again."
                            )
                        else:
                            if new_id:
                                st.session_state["active_practice_id"] = new_id
                                st.session_state["page"] = "Analysis"
                            else:
                                st.warning(
                                    "I couldn't prepare a reliably checked practice question after "
                                    "three attempts. Your completed session is unchanged; review the "
                                    "concept or try again."
                                )
                            st.rerun()
            else:
                with st.form(f"tutor_response_{practice_id}", clear_on_submit=True):
                    response = st.text_area(
                        "Your response",
                        placeholder=(
                            "Enter the answer and briefly explain why…"
                            if similar_practice
                            and similar_practice.get("problem_type")
                            == "expression_simplification"
                            else "Name the step and explain why it is incorrect…"
                            if similar_practice
                            else "Write the next mathematical step or explain your thinking…"
                        ),
                        height=94,
                        key=f"tutor_answer_{practice_id}",
                    )
                    st.markdown(
                        '<div class="tutor-reassurance">Take your time — your tutor '
                        'won’t spoil the answer.</div>',
                        unsafe_allow_html=True,
                    )
                    sent = st.form_submit_button(
                        "Submit response",
                        type="primary",
                        use_container_width=True,
                    )
                if sent:
                    if not response.strip():
                        st.warning("Write your thinking first, or ask for a hint.")
                    else:
                        try:
                            _handle_tutor_response(
                                store,
                                user_id,
                                record,
                                profile,
                                validation,
                                language,
                                response,
                            )
                        except (AzureConfigurationError, AzureServiceError) as exc:
                            st.error(str(exc))
                        else:
                            st.rerun()

            refreshed = store.get_practice(user_id, practice_id)
            st.caption(
                f"Learning status: **{_status_text(refreshed['understanding'])}** · "
                f"Hints: {refreshed['hints_used']}"
            )
            if refreshed["understanding"] == "STILL_CONFUSED":
                st.info("Let’s try a different explanation and take this one step at a time.")
            _collect_feedback(store, user_id, practice_id, refreshed)

    if error_step:
        with st.expander("Mistake Replay · See the journey"):
            events = store.get_tutor_events(user_id, practice_id)
            replay = [
                ("Original question", question),
                ("Your attempt", " → ".join(steps)),
                (f"First mistake · Step {error_step}", validation.get("explanation", "")),
            ]
            replay.extend((speaker.title(), message) for speaker, message in events)
            replay.append(("Understanding status", _status_text(record["understanding"])))
            render_replay(replay)
