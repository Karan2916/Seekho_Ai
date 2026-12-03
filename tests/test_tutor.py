from ui.analysis import _initial_tutor_state


def _profile(first_hint_sessions=0, first_hint_successes=0, multiple_hints=0, total=0):
    return {
        "learning_preferences": {
            "understands_after_first_hint": {
                "successes": first_hint_successes,
                "sessions": first_hint_sessions,
            },
            "needs_multiple_hints": {
                "sessions": multiple_hints,
                "total_sessions": total,
            },
            "worked_examples": {"helpful": 0, "not_helpful": 0, "responses": 0},
            "visual_explanations": {"helpful": 0, "not_helpful": 0, "responses": 0},
            "simpler_language": {"helpful": 0, "not_helpful": 0, "responses": 0},
        }
    }


def test_tutor_state_uses_repeated_student_evidence_and_actual_misconception():
    profile = _profile(
        first_hint_sessions=3,
        first_hint_successes=2,
        multiple_hints=2,
        total=3,
    )
    state = _initial_tutor_state(
        profile,
        {"error_category": "Fraction denominator"},
        "en",
    )

    assert state.misconception == "Fraction denominator"
    assert state.prefers_progressive_challenge
    assert state.prefers_smaller_steps
    assert not hasattr(state, "expected_answer")
