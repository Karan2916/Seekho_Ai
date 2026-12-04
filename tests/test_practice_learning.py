from services.azure_ai_service import PracticeGenerationError
from services.student_store import StudentStore
from ui.analysis import (
    _ask_tutor,
    _classify_post_tutor_intent,
    _create_similar_practice,
    _handle_tutor_response,
    _objective_state,
    _validate_generated_practice,
)


PASSWORD = "SecureMathPass!42"


def _session(store):
    student = store.register_student(
        "tutor_student",
        "tutor@example.com",
        PASSWORD,
        PASSWORD,
    )
    result = {
        "question": "Solve 4(x - 2) = 8",
        "steps": ["4(x - 2) = 8", "4x - 2 = 8", "4x = 10"],
        "validation": {
            "first_error_step": 2,
            "error_category": "Distributive property",
            "explanation": "The outside factor must multiply each term in the brackets.",
        },
        "diagnosis": "The constant term was not multiplied by the outside factor.",
    }
    practice_id = store.save_practice(student["id"], result)
    record = store.get_practice(student["id"], practice_id)
    profile = store.get_profile(student["id"])
    store.add_tutor_event(student["id"], practice_id, "tutor", "Which terms are inside the brackets?")
    return student, practice_id, record, profile


def test_correct_reasoning_completes_objective_and_blocks_later_hints(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    calls = []

    def fake_tutor(**kwargs):
        calls.append(kwargs)
        if kwargs["action"] == "hint":
            return {"message": "Look at the factor outside the brackets.", "understanding": "PARTIALLY_CONFUSED"}
        return {
            "message": "Correct. The factor multiplies both terms. What comes next?",
            "understanding": "UNDERSTANDS",
        }

    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor)
    _ask_tutor(
        store, student["id"], record, profile, record["analysis"]["validation"], "en",
        action="hint",
    )
    record = store.get_practice(student["id"], practice_id)
    _handle_tutor_response(
        store, student["id"], record, profile, record["analysis"]["validation"], "en",
        "4 multiplies both x and -2 because it is outside the brackets",
    )
    completed = store.get_practice(student["id"], practice_id)
    updated_profile = store.get_profile(student["id"])
    objective = completed["tutor_state"]["objectives"]["step:2"]
    assert completed["understanding"] == "UNDERSTANDS"
    assert completed["tutor_state"]["demonstrated_steps"] == 1
    assert completed["independent_correction"] is True
    assert objective["objective_completed"] is True
    assert objective["understanding_status"] == "Understood"
    assert objective["current_hint_level"] == 1
    assert objective["hints_used"] == 1
    assert "?" not in store.get_tutor_events(student["id"], practice_id)[-1][1]
    assert updated_profile["independent_corrections"] == 1
    assert updated_profile["learning_preferences"]["understands_after_first_hint"] == {
        "successes": 1,
        "sessions": 1,
    }
    _ask_tutor(
        store, student["id"], completed, profile, completed["analysis"]["validation"],
        "en", action="hint",
    )
    assert len(calls) == 2
    assert completed["tutor_state"]["hints_used"] == 1


def test_common_factor_answer_is_deterministically_accepted(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student = store.register_student("factor_student", "factor@example.com", PASSWORD, PASSWORD)
    original = "x(x-2) - 3(x-2) = 0"
    result = {
        "question": original,
        "steps": [original, "x(x-2) - 3x + 6 = 0"],
        "validation": {
            "first_error_step": 2,
            "error_category": "Factoring",
            "explanation": "Take out the shared factor.",
            "problem_type": "equation_solving",
        },
        "problem_type": "equation_solving",
        "diagnosis": "Take out the shared factor.",
    }
    practice_id = store.save_practice(student["id"], result)
    record = store.get_practice(student["id"], practice_id)
    profile = store.get_profile(student["id"])
    store.add_tutor_event(
        student["id"],
        practice_id,
        "tutor",
        "What happens when you take the common factor from " + original + "?",
    )
    calls = []

    def fake_tutor(**kwargs):
        calls.append(kwargs)
        return {
            "message": "Let's revisit the common factor. What is the next step?",
            "understanding": "STILL_CONFUSED",
        }

    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor)
    _handle_tutor_response(
        store, student["id"], record, profile, result["validation"], "en",
        "(x-2)(x-3) = 0",
    )

    completed = store.get_practice(student["id"], practice_id)
    objective = completed["tutor_state"]["objectives"]["step:2"]
    assert calls[0]["math_validation"]["status"] == "correct"
    assert completed["understanding"] == "UNDERSTANDS"
    assert objective["objective_completed"] is True
    response_event = store.get_tutor_events(student["id"], practice_id)[-1][1]
    assert response_event.startswith("Correct—")
    assert "?" not in response_event


def test_non_equivalent_factorization_is_not_marked_correct(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student = store.register_student("wrong_factor", "wrong-factor@example.com", PASSWORD, PASSWORD)
    original = "x(x-2) - 3(x-2) = 0"
    result = {
        "question": original,
        "steps": [original, "x(x-2) - 3x + 6 = 0"],
        "validation": {
            "first_error_step": 2,
            "error_category": "Factoring",
            "explanation": "Take out the shared factor.",
            "problem_type": "equation_solving",
        },
        "problem_type": "equation_solving",
        "diagnosis": "Take out the shared factor.",
    }
    practice_id = store.save_practice(student["id"], result)
    record = store.get_practice(student["id"], practice_id)
    profile = store.get_profile(student["id"])
    calls = []
    monkeypatch.setattr(
        "ui.analysis.tutor_turn",
        lambda **kwargs: (
            calls.append(kwargs)
            or {"message": "Check the sign.", "understanding": "UNDERSTANDS"}
        ),
    )

    _handle_tutor_response(
        store, student["id"], record, profile, result["validation"], "en",
        "(x-2)(x+3) = 0",
    )

    updated = store.get_practice(student["id"], practice_id)
    assert calls[0]["math_validation"]["status"] == "incorrect"
    assert updated["understanding"] == "STILL_CONFUSED"
    assert updated["tutor_state"]["objectives"]["step:2"]["objective_completed"] is False


def test_progressive_hints_use_existing_context_and_persist_across_reruns(
    tmp_path, monkeypatch
):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    requested_levels = []

    def fake_tutor_turn(**kwargs):
        requested_levels.append(kwargs["hint_level"])
        return {"message": f"Contextual hint {kwargs['hint_level']}", "understanding": "PARTIALLY_CONFUSED"}

    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor_turn)
    validation = record["analysis"]["validation"]
    _ask_tutor(
        store, student["id"], record, profile, validation, "en",
        action="hint", hint_level=1,
    )
    record = store.get_practice(student["id"], practice_id)
    _ask_tutor(
        store, student["id"], record, profile, validation, "en",
        action="hint", hint_level=2,
    )

    updated = store.get_practice(student["id"], practice_id)
    assert requested_levels == [1, 2]
    assert updated["hints_used"] == 2
    objective = updated["tutor_state"]["objectives"]["step:2"]
    assert objective["current_hint_level"] == 2
    assert objective["understanding_status"] == "Not assessed"
    assert objective["last_explanation_strategy"] == "simpler_explanation"
    assert updated["tutor_state"]["visible_hint"] == "Contextual hint 2"
    assert store.get_tutor_events(student["id"], practice_id)[-2:] == [
        ("tutor", "Contextual hint 1"),
        ("tutor", "Contextual hint 2"),
    ]


def test_incorrect_ai_assessment_does_not_advance_progress(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    monkeypatch.setattr(
        "ui.analysis.tutor_turn",
        lambda **kwargs: {
            "message": "Let's revisit which terms are multiplied.",
            "understanding": "STILL_CONFUSED",
        },
    )
    _handle_tutor_response(
        store, student["id"], record, profile, record["analysis"]["validation"], "en",
        "I am not sure",
    )
    updated = store.get_practice(student["id"], practice_id)
    assert updated["understanding"] == "STILL_CONFUSED"
    assert updated["tutor_state"]["demonstrated_steps"] == 0


def test_struggling_student_gets_new_strategies_and_can_remain_unresolved(
    tmp_path, monkeypatch
):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    calls = []

    def fake_tutor(**kwargs):
        calls.append(kwargs)
        return {
            "message": f"Level {kwargs['hint_level']} support. What does the sign mean?",
            "understanding": "STILL_CONFUSED",
        }

    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor)
    validation = record["analysis"]["validation"]
    _ask_tutor(store, student["id"], record, profile, validation, "en", action="hint")
    record = store.get_practice(student["id"], practice_id)
    for attempt in range(4):
        _handle_tutor_response(
            store, student["id"], record, profile, validation, "en",
            f"I still do not know, attempt {attempt}",
        )
        record = store.get_practice(student["id"], practice_id)

    objective = record["tutor_state"]["objectives"]["step:2"]
    assert objective["consecutive_incorrect_answers"] == 4
    assert objective["understanding_status"] == "Unresolved"
    assert record["understanding"] != "UNDERSTANDS"
    assert objective["objective_completed"] is False
    assert [call["hint_level"] for call in calls] == [1, 2, 3, 4, 4]
    assert [
        call["learning_preferences"]["last_explanation_strategy"] for call in calls[1:]
    ] == [
        "small_clue",
        "simpler_explanation",
        "basic_example",
        "guided_reasoning",
    ]
    assert calls[-1]["learning_preferences"]["last_explanation_strategy"] == "guided_reasoning"
    assert "teacher" in store.get_tutor_events(student["id"], practice_id)[-1][1].lower()


def test_post_tutor_natural_replies_route_to_practice_or_review():
    assert _classify_post_tutor_intent("yes") == "practice"
    assert _classify_post_tutor_intent("another one") == "practice"
    assert _classify_post_tutor_intent("give me a question") == "practice"
    assert _classify_post_tutor_intent("explain again") == "review"
    assert _classify_post_tutor_intent("I don't understand") == "review"
    assert _classify_post_tutor_intent("maybe later") == "ambiguous"


def test_similar_practice_is_saved_and_answers_are_math_checked(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    state = dict(record["tutor_state"])
    state.update(demonstrated_steps=3)
    store.update_practice(
        student["id"],
        practice_id,
        understanding="UNDERSTANDS",
        tutor_state=state,
    )
    record = store.get_practice(student["id"], practice_id)
    generated_context = {}

    def fake_generate(**kwargs):
        generated_context.update(kwargs)
        return {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-5)^2)", "5"],
            "expected_answer": "5",
            "concept": "Distributive property",
            "problem_type": "expression_simplification",
        }

    tutor_calls = []

    def fake_tutor(**kwargs):
        tutor_calls.append(kwargs)
        return {"message": "Check the principal square root.", "understanding": "STILL_CONFUSED"}

    monkeypatch.setattr("ui.analysis.create_similar_practice", fake_generate)
    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor)
    new_id = _handle_tutor_response(
        store,
        student["id"],
        record,
        profile,
        record["analysis"]["validation"],
        "en",
        "yes",
    )

    assert new_id
    exercise = store.get_practice(student["id"], new_id)
    assert exercise["question"] == "Simplify this expression."
    assert exercise["steps"] == ["sqrt((-5)^2)", "5"]
    assert exercise["tutor_state"]["similar_practice"]["expected_answer"] == "5"
    assert generated_context["misconception"] == "Distributive property"
    assert store.get_practice(student["id"], practice_id)["understanding"] == "UNDERSTANDS"

    exercise_profile = store.get_profile(student["id"])
    _handle_tutor_response(
        store,
        student["id"],
        exercise,
        exercise_profile,
        exercise["analysis"]["validation"],
        "en",
        "4 because the value is negative",
    )
    assessed = store.get_practice(student["id"], new_id)
    assert assessed["understanding"] == "STILL_CONFUSED"
    assert tutor_calls[-1]["math_validation"]["status"] == "incorrect"

    _handle_tutor_response(
        store,
        student["id"],
        assessed,
        exercise_profile,
        assessed["analysis"]["validation"],
        "en",
        "5",
    )
    assessed = store.get_practice(student["id"], new_id)
    assert assessed["understanding"] == "PARTIALLY_CONFUSED"
    assert tutor_calls[-1]["math_validation"]["status"] == "uncertain"

    _handle_tutor_response(
        store,
        student["id"],
        assessed,
        exercise_profile,
        assessed["analysis"]["validation"],
        "en",
        "5 because the principal square root is nonnegative",
    )
    assessed = store.get_practice(student["id"], new_id)
    assert assessed["understanding"] == "UNDERSTANDS"
    assert assessed["independent_correction"] is True
    assert tutor_calls[-1]["math_validation"]["status"] == "correct"


def test_review_and_ambiguous_post_tutor_responses_are_persisted(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    state = dict(record["tutor_state"])
    state["demonstrated_steps"] = 3
    store.update_practice(
        student["id"], practice_id, understanding="UNDERSTANDS", tutor_state=state
    )
    record = store.get_practice(student["id"], practice_id)
    calls = []
    monkeypatch.setattr(
        "ui.analysis.tutor_turn",
        lambda **kwargs: (
            calls.append(kwargs)
            or {"message": "Let's look at a different example.", "understanding": "PARTIALLY_CONFUSED"}
        ),
    )

    result = _handle_tutor_response(
        store, student["id"], record, profile, record["analysis"]["validation"], "en",
        "explain again",
    )
    assert result == ""
    reviewed = store.get_practice(student["id"], practice_id)
    assert reviewed["understanding"] == "UNDERSTANDS"
    assert calls[-1]["action"] == "review"
    assert store.get_tutor_events(student["id"], practice_id)[-1] == (
        "tutor", "Let's look at a different example."
    )

    _handle_tutor_response(
        store, student["id"], reviewed, profile, reviewed["analysis"]["validation"], "en",
        "maybe later",
    )
    events = store.get_tutor_events(student["id"], practice_id)
    assert events[-1] == (
        "tutor", "Would you like to practice a similar question or review this concept?"
    )


def test_generated_answer_must_match_generated_question(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, _ = _session(store)
    monkeypatch.setattr(
        "ui.analysis.create_similar_practice",
        lambda **kwargs: {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-5)^2)", "5"],
            "expected_answer": "-5",
            "concept": "Distributive property",
            "problem_type": "expression_simplification",
        },
    )
    assert _create_similar_practice(store, student["id"], record, "en") is None


def test_generated_radical_question_is_validated_as_a_sequence():
    validated = _validate_generated_practice(
        {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-3)^2)", "3"],
            "expected_answer": "3",
            "concept": "Principal square roots and negative values",
            "problem_type": "expression_simplification",
        },
        "Which step is wrong? √((-2)^2) = -2",
        "Radicals and negative values",
        "The principal square root is non-negative.",
    )
    assert validated["expected_answer"] == "3"
    assert validated["steps"] == ["sqrt((-3)^2)", "3"]
    assert validated["validation"]["confidence"] == "high"


def test_generated_incorrect_step_requires_deterministic_first_error():
    validated = _validate_generated_practice(
        {
            "task": "Which step is incorrect? Explain why.",
            "steps": ["sqrt((-3)^2)", "3", "(-3)^2", "sqrt((-3)^2)", "-3"],
            "expected_answer": "3",
            "concept": "Principal square roots and negative values",
            "problem_type": "identify_incorrect_step",
        },
        "Which step is wrong? √((-2)^2) = -2",
        "Radicals and negative values",
        "The principal square root is non-negative.",
    )
    assert validated["validation"]["first_error_step"] == 3


def test_invalid_candidate_retries_and_exhaustion_preserves_original(
    tmp_path, monkeypatch
):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, _ = _session(store)
    calls = []

    def fake_generate(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise PracticeGenerationError("The tutor response was incomplete.")
        if len(calls) == 2:
            return {
                "task": "Simplify this expression.",
                "steps": ["sqrt((-3)^2)", "3"],
                "expected_answer": "-3",
                "concept": "Distributive property",
                "problem_type": "expression_simplification",
            }
        return {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-3)^2)", "3"],
            "expected_answer": "3",
            "concept": "Distributive property",
            "problem_type": "expression_simplification",
        }

    monkeypatch.setattr("ui.analysis.create_similar_practice", fake_generate)
    new_id = _create_similar_practice(store, student["id"], record, "en")
    assert new_id
    assert len(calls) == 3
    assert calls[1]["retry_feedback"]
    assert calls[2]["retry_feedback"]
    assert store.get_practice(student["id"], practice_id)["question"] == record["question"]
    assert store.get_practice(student["id"], practice_id)["understanding"] == record["understanding"]

    before_count = len(store.list_practices(student["id"]))
    monkeypatch.setattr(
        "ui.analysis.create_similar_practice",
        lambda **kwargs: {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-3)^2)", "3"],
            "expected_answer": "-3",
            "concept": "Distributive property",
            "problem_type": "expression_simplification",
        },
    )
    assert _create_similar_practice(store, student["id"], record, "en") is None
    assert len(store.list_practices(student["id"])) == before_count
    assert store.get_practice(student["id"], practice_id)["understanding"] == record["understanding"]


def test_affirmation_does_not_establish_mastery(tmp_path, monkeypatch):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, practice_id, record, profile = _session(store)
    calls = []
    monkeypatch.setattr("ui.analysis.tutor_turn", lambda **kwargs: calls.append(kwargs))
    _handle_tutor_response(
        store, student["id"], record, profile, record["analysis"]["validation"], "en",
        "I understand",
    )
    updated = store.get_practice(student["id"], practice_id)
    assert updated["understanding"] != "UNDERSTANDS"
    assert updated["tutor_state"]["demonstrated_steps"] < 3
    assert "show me one mathematical step" in store.get_tutor_events(
        student["id"], practice_id
    )[-1][1].lower()
    assert calls == []


def test_each_tutoring_objective_has_independent_adaptive_state(tmp_path):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student, _, record, profile = _session(store)
    state = dict(record["tutor_state"])
    validation = record["analysis"]["validation"]
    first = _objective_state(state, record, validation)
    first.update(current_hint_level=3, hints_used=2, consecutive_incorrect_answers=1)

    second_validation = {**validation, "first_error_step": 3}
    second = _objective_state(state, record, second_validation)

    assert state["active_objective_id"] == "step:3"
    assert second["current_hint_level"] == 0
    assert second["hints_used"] == 0
    assert state["objectives"]["step:2"]["current_hint_level"] == 3


def test_tutor_text_renders_math_on_its_own_line(monkeypatch):
    from ui.analysis import _render_tutor_text

    rendered = []
    monkeypatch.setattr("ui.analysis.st.markdown", lambda text: rendered.append(("text", text)))
    monkeypatch.setattr("ui.analysis.st.latex", lambda text: rendered.append(("math", text)))

    _render_tutor_text("Try the next step.\n\n$$x + 2 = 5$$")

    assert rendered == [("text", "Try the next step."), ("math", "x + 2 = 5")]
