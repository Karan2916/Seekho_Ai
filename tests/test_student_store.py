import sqlite3

import pytest

from services.student_store import (
    PracticeNotFoundError,
    RegistrationError,
    StudentStore,
)
from ui.analysis import _prefers


PASSWORD = "SecureMathPass!42"


def _register(store, username, email):
    return store.register_student(username, email, PASSWORD, PASSWORD)


def _result(question="Solve x + 2 = 5"):
    return {
        "question": question,
        "steps": ["x + 2 = 5", "x = 3"],
        "vision": {"topic": "Algebra"},
        "validation": {
            "first_error_step": 2,
            "error_category": "Inverse operations",
            "checks": [],
            "explanation": "Review the subtraction step.",
        },
        "diagnosis": "Check the inverse operation.",
    }


def test_registration_validation_unique_accounts_and_password_hashing(tmp_path):
    database = tmp_path / "mathmind.sqlite3"
    store = StudentStore(database)
    student = _register(store, "math_learner", "student@example.com")

    assert store.authenticate("MATH_LEARNER", PASSWORD)["id"] == student["id"]
    assert store.authenticate("STUDENT@example.com", PASSWORD)["id"] == student["id"]
    assert store.authenticate("math_learner", "wrong password") is None

    with sqlite3.connect(database) as connection:
        password_hash = connection.execute(
            "SELECT password_hash FROM students WHERE id=?", (student["id"],)
        ).fetchone()[0]
    assert password_hash.startswith("scrypt$")
    assert PASSWORD not in password_hash

    with pytest.raises(RegistrationError, match="already registered"):
        _register(store, "MATH_LEARNER", "another@example.com")
    with pytest.raises(RegistrationError, match="valid email"):
        _register(store, "another_user", "not-an-email")
    with pytest.raises(RegistrationError, match="password"):
        store.register_student("another_user", "another@example.com", "short", "short")
    with pytest.raises(RegistrationError, match="do not match"):
        store.register_student("another_user", "another@example.com", PASSWORD, "different")


def test_practice_history_and_images_persist_across_store_restart(tmp_path):
    database = tmp_path / "mathmind.sqlite3"
    store = StudentStore(database)
    student = _register(store, "returning_student", "returning@example.com")
    uploaded_image = b"sample-jpeg-bytes"
    result = _result()
    result["image_bytes"] = uploaded_image
    result["filename"] = "attempt.jpg"
    practice_id = store.save_practice(
        student["id"],
        result,
        image_bytes=uploaded_image,
        image_mime="image/jpeg",
    )
    store.add_tutor_event(student["id"], practice_id, "tutor", "What changes on both sides?")
    store.add_tutor_event(student["id"], practice_id, "student", "Subtract 2.")
    store.update_practice(
        student["id"],
        practice_id,
        hints_used=1,
        tutor_interactions=1,
        first_hint_success=True,
        understanding="PARTIALLY_CONFUSED",
    )

    restarted_store = StudentStore(database)
    assert restarted_store.authenticate("returning@example.com", PASSWORD)
    history = restarted_store.list_practices(student["id"])
    assert len(history) == 1
    assert history[0]["id"] == practice_id
    assert history[0]["image_bytes"] == uploaded_image
    assert "image_bytes" not in history[0]["analysis"]
    assert history[0]["analysis"]["filename"] == "attempt.jpg"
    assert history[0]["analysis"]["steps"] == ["x + 2 = 5", "x = 3"]
    assert restarted_store.get_tutor_events(student["id"], practice_id) == [
        ("tutor", "What changes on both sides?"),
        ("student", "Subtract 2."),
    ]
    profile = restarted_store.get_profile(student["id"])
    assert profile["questions_attempted"] == 1
    assert profile["mistakes_identified"] == 1
    assert profile["topics"] == {"Algebra": 1}
    assert profile["misconceptions"] == {"Inverse operations": 1}
    assert profile["hint_usage"] == 1
    assert profile["learning_preferences"]["understands_after_first_hint"] == {
        "successes": 1,
        "sessions": 1,
    }


def test_two_students_have_isolated_history_and_cannot_access_each_other(tmp_path):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    first = _register(store, "student_one", "one@example.com")
    second = _register(store, "student_two", "two@example.com")
    first_session = store.save_practice(first["id"], _result("First student's work"))
    second_session = store.save_practice(second["id"], _result("Second student's work"))

    assert [row["id"] for row in store.list_practices(first["id"])] == [first_session]
    assert [row["id"] for row in store.list_practices(second["id"])] == [second_session]
    assert store.get_practice(second["id"], first_session) is None
    assert store.get_tutor_events(second["id"], first_session) == []
    with pytest.raises(PracticeNotFoundError):
        store.update_practice(second["id"], first_session, understanding="UNDERSTANDS")
    with pytest.raises(PracticeNotFoundError):
        store.add_tutor_event(second["id"], first_session, "student", "attempt")


def test_unconfirmed_or_correct_work_is_not_marked_as_understood(tmp_path):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student = _register(store, "not_assessed", "notassessed@example.com")
    result = _result("Correct work")
    result["validation"]["first_error_step"] = None
    result["validation"]["error_category"] = None
    practice_id = store.save_practice(student["id"], result)
    record = store.get_practice(student["id"], practice_id)
    assert record["understanding"] == "NOT_ASSESSED"
    assert store.get_profile(student["id"])["understanding_progress"] == {
        "NOT_ASSESSED": 1
    }


def test_learning_feedback_uses_repeated_evidence_and_updates_preference(tmp_path):
    store = StudentStore(tmp_path / "mathmind.sqlite3")
    student = _register(store, "feedback_student", "feedback@example.com")
    for index in range(2):
        practice_id = store.save_practice(student["id"], _result(f"Question {index}"))
        store.save_feedback(
            student["id"],
            practice_id,
            {
                "worked_examples": True,
                "visual_explanations": False,
                "simpler_language": True,
                "unrecognized_field": True,
            },
        )
        profile = store.get_profile(student["id"])
        if index == 0:
            assert not _prefers(profile, "worked_examples")

    profile = store.get_profile(student["id"])
    assert _prefers(profile, "worked_examples")
    assert not _prefers(profile, "visual_explanations")
    assert profile["learning_preferences"]["worked_examples"] == {
        "helpful": 2,
        "not_helpful": 0,
        "responses": 2,
    }
    assert profile["learning_preferences"]["visual_explanations"] == {
        "helpful": 0,
        "not_helpful": 2,
        "responses": 2,
    }
    assert "unrecognized_field" not in profile["learning_preferences"]
    assert profile["grade"] == "Class 10"
