from pathlib import Path

from streamlit.testing.v1 import AppTest

from services.student_store import StudentStore


def _input(app, label):
    return next(control for control in app.text_input if control.label == label)


def _button(app, label):
    return next(control for control in app.button if control.label == label)


def test_student_can_register_sign_out_and_sign_back_in(monkeypatch, tmp_path):
    database_path = tmp_path / "mathmind.sqlite3"
    monkeypatch.setenv("MATHMIND_DB_PATH", str(database_path))
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run(timeout=30)

    _input(app, "Full name").set_value("Learning Student")
    _input(app, "Username").set_value("learning_student")
    _input(app, "Email").set_value("learning@example.com")
    [control for control in app.text_input if control.label == "Password"][1].set_value(
        "SecureMathPass!42"
    )
    _input(app, "Confirm password").set_value("SecureMathPass!42")
    _button(app, "Create Account").click().run(timeout=30)

    assert not app.exception
    student_id = app.session_state["authenticated_user"]["id"]
    assert any("Questions attempted" in element.value for element in app.markdown)

    _button(app, "Logout").click().run(timeout=30)
    assert not app.session_state.get("authenticated_user")

    _input(app, "Email or username").set_value("learning@example.com")
    _input(app, "Password").set_value("SecureMathPass!42")
    _button(app, "Sign In").click().run(timeout=30)

    assert not app.exception
    assert app.session_state["authenticated_user"]["id"] == student_id
    assert not any("Demo Students" in element.value or "Live AI" in element.value for element in app.markdown)

    _button(app, "My Profile").click().run(timeout=30)
    assert not app.exception
    _input(app, "Full name").set_value("Learning Student Updated")
    _button(app, "Save Changes").click().run(timeout=30)
    assert not app.exception
    assert StudentStore(database_path).get_student(student_id)["full_name"] == "Learning Student Updated"

    tutor_actions = []

    def fake_tutor_turn(**kwargs):
        tutor_actions.append(kwargs)
        if kwargs["action"] == "response":
            understanding = "UNDERSTANDS"
            message = "You spotted the operation. What should happen to the constant?"
        elif kwargs["action"] == "hint":
            understanding = "PARTIALLY_CONFUSED"
            message = f"Try looking at both sides. Hint level {kwargs['hint_level']}."
        else:
            understanding = "PARTIALLY_CONFUSED"
            message = "Which operation would keep both sides balanced?"
        return {"message": message, "understanding": understanding}

    monkeypatch.setattr("ui.analysis.tutor_turn", fake_tutor_turn)
    next(control for control in app.button if control.key == "nav_solve_a_problem").click().run(timeout=30)
    next(control for control in app.radio if control.key == "problem_input_method").set_value(
        "Type question and steps"
    ).run(timeout=30)
    app.session_state["question_input"] = "Solve x + 2 = 5"
    app.session_state["steps_input"] = "x + 2 = 5\nx = 4"
    app.run(timeout=30)
    _button(app, "Analyze My Working").click().run(timeout=30)

    assert not app.exception
    store = StudentStore(database_path)
    practice = store.list_practices(student_id)
    assert app.session_state["page"] == "Analysis"
    assert len(practice) == 1
    assert practice[0]["question"] == "Solve x + 2 = 5"
    assert any("First mistake" in element.value for element in app.markdown)
    assert any("Good attempt!" in element.value for element in app.markdown)
    _button(app, "Need a hint").click().run(timeout=30)
    saved = store.get_practice(student_id, practice[0]["id"])
    assert saved["hints_used"] == 1
    assert saved["tutor_state"]["visible_hint"] == "Try looking at both sides. Hint level 1."
    next(control for control in app.text_area if control.label == "Your response").set_value(
        "I can subtract 2 from both sides"
    )
    _button(app, "Submit response").click().run(timeout=30)
    saved = store.get_practice(student_id, practice[0]["id"])
    assert saved["understanding"] == "UNDERSTANDS"
    assert saved["tutor_state"]["demonstrated_steps"] == 1
    assert saved["tutor_state"]["objectives"]["step:2"]["objective_completed"] is True
    assert not any(control.label == "Need a hint" for control in app.button)
    assert not any(control.label == "Your response" for control in app.text_area)
    assert [turn["action"] for turn in tutor_actions] == ["opening", "hint", "response"]
    assert tutor_actions[0]["progress_step"] == 0
    assert tutor_actions[0]["progress_total"] == 1
    assert set(tutor_actions[0]["learning_preferences"]) == {
        "worked_examples",
        "visual_explanations",
        "simpler_language",
        "progressive_challenge",
        "smaller_steps",
        "current_hint_level",
        "consecutive_incorrect_answers",
        "understanding_status",
        "last_explanation_strategy",
        "objective_completed",
    }

    _button(app, "My Learning").click().run(timeout=30)
    assert not app.exception
    _button(app, "Practice History").click().run(timeout=30)
    assert not app.exception
    assert any("Showing 1 of 1 practice sessions" in element.value for element in app.caption)
    _button(app, "Dashboard").click().run(timeout=30)
    assert not app.exception

    consistent_result = {
        "question": "√(2²)",
        "worksheet_instruction": "Simplify the expression",
        "problem_type": "expression_simplification",
        "steps": ["√(2²)", "2"],
        "validation": {
            "checks": [
                {"step_number": 1, "expression": "√(2²)", "status": "correct"},
                {"step_number": 2, "expression": "2", "status": "correct"},
            ],
            "first_error_step": None,
            "error_category": None,
            "explanation": "The checked transformations preserve the mathematical value.",
            "confidence": "high",
            "problem_type": "expression_simplification",
        },
        "vision": {"topic": "Radicals"},
        "diagnosis": "",
        "needs_confirmation": False,
    }
    consistent_id = store.save_practice(student_id, consistent_result)
    app.session_state["active_practice_id"] = consistent_id
    app.session_state["page"] = "Analysis"
    app.run(timeout=30)
    assert not app.exception
    assert tutor_actions[-1]["analysis_status"] == "consistent"
    assert any("Understanding demonstrated" in element.value for element in app.markdown)
    assert any(control.label == "Your response" for control in app.text_area)
    assert any(control.label == "Submit response" for control in app.button)
    assert any(control.label == "Need a hint" for control in app.button)

    completed_state = {
        "demonstrated_steps": 3,
        "understanding": "UNDERSTANDS",
        "similar_practice": {},
        "visible_hint": "",
    }
    store.update_practice(
        student_id,
        consistent_id,
        understanding="UNDERSTANDS",
        tutor_state=completed_state,
    )
    app.run(timeout=30)
    assert not app.exception
    assert any(control.label == "Practice a similar question" for control in app.button)
    assert any(control.label == "Review this concept" for control in app.button)
    _button(app, "Review this concept").click().run(timeout=30)
    assert tutor_actions[-1]["action"] == "review"
    assert StudentStore(database_path).get_practice(student_id, consistent_id)["understanding"] == "UNDERSTANDS"

    monkeypatch.setattr(
        "ui.analysis.create_similar_practice",
        lambda **kwargs: {
            "task": "Simplify this expression.",
            "steps": ["sqrt((-5)^2)", "5"],
            "expected_answer": "5",
            "concept": "Principal square roots",
            "problem_type": "expression_simplification",
        },
    )
    _button(app, "Practice a similar question").click().run(timeout=30)
    assert not app.exception
    new_practice_id = app.session_state["active_practice_id"]
    assert new_practice_id != consistent_id
    store = StudentStore(database_path)
    new_practice = store.get_practice(student_id, new_practice_id)
    assert new_practice["question"] == "Simplify this expression."
    assert new_practice["steps"] == ["sqrt((-5)^2)", "5"]
    assert any("Simplify this expression." in element.value for element in app.markdown)

    next(control for control in app.text_area if control.label == "Your response").set_value("4")
    _button(app, "Submit response").click().run(timeout=30)
    new_practice = store.get_practice(student_id, new_practice_id)
    assert new_practice["understanding"] == "STILL_CONFUSED"
    assert new_practice["tutor_state"]["last_exercise_assessment"] == "incorrect"
    next(control for control in app.text_area if control.label == "Your response").set_value(
        "5 because the principal square root is nonnegative"
    )
    _button(app, "Submit response").click().run(timeout=30)
    new_practice = store.get_practice(student_id, new_practice_id)
    assert new_practice["understanding"] == "UNDERSTANDS"
    assert new_practice["tutor_state"]["last_exercise_assessment"] == "correct"
    assert store.get_practice(student_id, consistent_id)["understanding"] == "UNDERSTANDS"

    next(control for control in app.multiselect if control.label == "Select the explanations that helped").set_value(
        ["A worked example", "A visual explanation"]
    )
    _button(app, "Save learning feedback").click().run(timeout=30)
    saved_feedback = store.get_practice(student_id, new_practice_id)["feedback"]
    assert saved_feedback == {
        "worked_examples": True,
        "visual_explanations": True,
        "simpler_language": False,
    }

    uncertain_result = {
        **consistent_result,
        "question": "",
        "steps": ["√(2²)", "√(2?)", "2"],
        "validation": {
            "checks": [
                {"step_number": 1, "expression": "√(2²)", "status": "not_checked"},
                {
                    "step_number": 2,
                    "expression": "√(2?)",
                    "status": "uncertain",
                    "explanation": "Please confirm the exponent.",
                },
                {"step_number": 3, "expression": "2", "status": "not_checked"},
            ],
            "first_error_step": None,
            "error_category": None,
            "explanation": "Please confirm Step 2 before checking the transformations.",
            "confidence": "low",
            "problem_type": "expression_simplification",
        },
        "needs_confirmation": True,
    }
    uncertain_id = store.save_practice(student_id, uncertain_result)
    app.session_state["active_practice_id"] = uncertain_id
    app.run(timeout=30)
    assert not app.exception
    assert tutor_actions[-1]["analysis_status"] == "uncertain"
    assert any("Clarifying the handwriting" in element.value for element in app.markdown)
    assert any(control.label == "Your response" for control in app.text_area)
    assert any(control.label == "Submit response" for control in app.button)
    assert any(control.label == "Need a hint" for control in app.button)
