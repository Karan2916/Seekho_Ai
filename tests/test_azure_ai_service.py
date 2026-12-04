import base64
from io import BytesIO
import json
import sys
from types import SimpleNamespace

import pytest
from PIL import Image

from config.settings import Settings
from services.azure_ai_service import (
    AzureServiceError,
    extract_handwriting,
    generate_similar_practice,
    generate_tutor_turn,
)


BASE_URL = "https://mathmind-foundry-eastus.services.ai.azure.com/openai/v1/"
DEPLOYMENT = "gpt-4.1"
API_KEY = "unit-test-secret"


def _settings():
    return Settings(
        app_env="test",
        azure_ai_endpoint=BASE_URL,
        azure_ai_api_key=API_KEY,
        azure_ai_model_deployment=DEPLOYMENT,
        azure_ai_api_version="",
        document_intelligence_endpoint="",
        document_intelligence_key="",
        key_vault_url="",
    )


def _image_bytes(image_format):
    buffer = BytesIO()
    Image.new("RGB", (8, 8), "white").save(buffer, format=image_format)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("image_format", "mime_type"),
    [("JPEG", "image/jpeg"), ("PNG", "image/png")],
)
def test_sends_responses_api_image_payload(monkeypatch, image_format, mime_type):
    image_bytes = _image_bytes(image_format)
    calls = {}

    class FakeResponses:
        def create(self, **kwargs):
            calls["request"] = kwargs
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "question": "x = 2",
                        "steps": [{"step_number": 1, "expression": "x = 2", "confidence": 0.9}],
                        "uncertain_regions": [],
                    }
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            calls["client"] = kwargs
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    result = extract_handwriting(
        image_bytes,
        image_mime=mime_type,
        config=_settings(),
    )

    assert result["steps"][0]["expression"] == "x = 2"
    assert calls["client"]["base_url"] == BASE_URL
    assert calls["client"]["api_key"] == API_KEY
    request = calls["request"]
    assert request["model"] == DEPLOYMENT
    image_content = request["input"][0]["content"][1]
    assert image_content["type"] == "input_image"
    data_uri = image_content["image_url"]
    expected_prefix = f"data:{mime_type};base64,"
    assert data_uri.startswith(expected_prefix)
    assert base64.b64decode(data_uri.removeprefix(expected_prefix)) == image_bytes
    assert request["input"][0]["content"][0]["type"] == "input_text"


def test_vision_prompt_separates_worksheet_instruction_and_radical_steps(monkeypatch):
    calls = {}
    steps = ["2", "√(2²)", "√((-2)²)", "((-2)²)^(1/2)", "-2"]

    class FakeResponses:
        def create(self, **kwargs):
            calls["request"] = kwargs
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "question": "",
                        "worksheet_instruction": "Which step is WRONG?",
                        "problem_type": "identify_incorrect_step",
                        "steps": [
                            {
                                "step_number": index,
                                "expression": expression,
                                "confidence": 0.96,
                            }
                            for index, expression in enumerate(steps, start=1)
                        ],
                        "uncertain_regions": [],
                    }
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = extract_handwriting(_image_bytes("PNG"), config=_settings())

    prompt = calls["request"]["input"][0]["content"][0]["text"]
    assert "Never put a natural-language worksheet instruction in question" in prompt
    assert result["question"] == ""
    assert result["worksheet_instruction"] == "Which step is WRONG?"
    assert [step["expression"] for step in result["steps"]] == steps
    assert result["requires_confirmation"] is False


def test_azure_failure_logs_details_without_api_key(monkeypatch, caplog):
    class FakeAzureError(Exception):
        status_code = 401

    class FakeResponses:
        def create(self, **kwargs):
            raise FakeAzureError(
                f"Unauthorized api-key={API_KEY} Authorization: Bearer leaked-token"
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    with pytest.raises(AzureServiceError, match="HTTP status 401, FakeAzureError") as error:
        extract_handwriting(_image_bytes("JPEG"), config=_settings())

    assert API_KEY not in caplog.text
    assert API_KEY not in str(error.value)
    assert "leaked-token" not in caplog.text
    assert "http_status=401" in caplog.text
    assert "error_type=FakeAzureError" in caplog.text
    assert "[REDACTED]" in caplog.text


def test_tutor_turn_uses_responses_api_with_real_context(monkeypatch):
    calls = {}

    class FakeResponses:
        def create(self, **kwargs):
            calls["request"] = kwargs
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "message": "What operation is applied to each term?",
                        "understanding": "PARTIALLY_CONFUSED",
                    }
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            calls["client"] = kwargs
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = generate_tutor_turn(
        action="hint",
        question="Solve 4(x - 2) = 8",
        steps=["4(x - 2) = 8", "4x - 2 = 8"],
        first_error_step=2,
        diagnosis="The 4 was not distributed to the constant.",
        history=[("assistant", "Which terms are inside the brackets?")],
        hint_level=2,
        progress_step=2,
        progress_total=4,
        problem_type="identify_incorrect_step",
        worksheet_instruction="Which step is wrong?",
        analysis_status="mistake",
        learning_preferences={
            "worked_examples": True,
            "visual_explanations": False,
            "simpler_language": True,
        },
        config=_settings(),
    )

    assert result["message"] == "What operation is applied to each term?"
    assert result["understanding"] == "PARTIALLY_CONFUSED"
    assert calls["client"]["base_url"] == BASE_URL
    request = calls["request"]
    assert request["model"] == DEPLOYMENT
    assert "Do not assume a particular equation" in request["instructions"]
    assert "level 1 gives one small clue" in request["instructions"]
    assert "level 3 teaches it with a small, different example" in request["instructions"]
    payload = json.loads(request["input"][0]["content"][0]["text"])
    assert payload["question"] == "Solve 4(x - 2) = 8"
    assert payload["student_steps"] == ["4(x - 2) = 8", "4x - 2 = 8"]
    assert payload["first_incorrect_step"] == 2
    assert payload["hint_level"] == 2
    assert payload["progress_step"] == 2
    assert payload["progress_total"] == 4
    assert payload["problem_type"] == "identify_incorrect_step"
    assert payload["worksheet_instruction"] == "Which step is wrong?"
    assert payload["analysis_status"] == "mistake"
    assert payload["learning_preferences"]["worked_examples"] is True
    assert payload["learning_preferences"]["simpler_language"] is True
    assert payload["recent_conversation"][0]["content"] == "Which terms are inside the brackets?"


def test_tutor_turn_rejects_malformed_or_unsupported_classification(monkeypatch):
    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                output_text='{"message":"Good thought.","understanding":"MASTERY"}'
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    with pytest.raises(AzureServiceError, match="missing the expected feedback"):
        generate_tutor_turn(
            action="response",
            question="x = 2",
            steps=["x = 2"],
            first_error_step=1,
            diagnosis="Check the equation.",
            history=[],
            student_response="I think x is two.",
            config=_settings(),
        )


def test_tutor_completion_acknowledges_correct_reasoning_without_another_question(monkeypatch):
    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "message": "Correct. The factor multiplies both terms. What comes next?",
                        "understanding": "UNDERSTANDS",
                    }
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = generate_tutor_turn(
        action="response",
        question="Solve 4(x - 2) = 8",
        steps=["4(x - 2) = 8", "4x - 8 = 8"],
        first_error_step=2,
        diagnosis="The factor applies to both terms.",
        history=[],
        student_response="4 multiplies both terms because it is outside the brackets.",
        math_validation={"status": "correct"},
        config=_settings(),
    )

    assert result["understanding"] == "UNDERSTANDS"
    assert "?" not in result["message"]
    assert len(result["message"].split(". ")) <= 2


def test_generates_new_similar_practice_from_misconception_context(monkeypatch):
    calls = {}

    class FakeResponses:
        def create(self, **kwargs):
            calls["request"] = kwargs
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "task": "Simplify this expression.",
                        "steps": ["sqrt((-5)^2)", "5"],
                        "expected_answer": "5",
                        "concept": "Principal square roots and negative values",
                        "problem_type": "expression_simplification",
                    }
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = generate_similar_practice(
        question="Which step is wrong? √((-2)^2) = -2",
        problem_type="identify_incorrect_step",
        misconception="Radicals and negative values",
        diagnosis="The principal square root is non-negative.",
        history=[("assistant", "What does principal square root mean?")],
        config=_settings(),
    )

    payload = json.loads(calls["request"]["input"][0]["content"][0]["text"])
    assert result["task"] == "Simplify this expression."
    assert result["steps"] == ["sqrt((-5)^2)", "5"]
    assert result["expected_answer"] == "5"
    assert payload["misconception"] == "Radicals and negative values"
    assert "not a copy of the original" in calls["request"]["instructions"]


def test_similar_practice_rejects_invalid_or_incomplete_model_output(monkeypatch):
    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(output_text='{"task":"Simplify x"}')

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    with pytest.raises(AzureServiceError, match="missing a valid practice question"):
        generate_similar_practice(
            question="Simplify x + 1",
            problem_type="expression_simplification",
            misconception="Combining like terms",
            diagnosis="",
            history=[],
            config=_settings(),
        )


@pytest.mark.parametrize(
    ("validation_status", "expected_understanding"),
    [("correct", "UNDERSTANDS"), ("incorrect", "STILL_CONFUSED"), ("uncertain", "PARTIALLY_CONFUSED")],
)
def test_tutor_respects_deterministic_math_assessment(
    monkeypatch, validation_status, expected_understanding
):
    class FakeResponses:
        def create(self, **kwargs):
            return SimpleNamespace(
                output_text=json.dumps(
                    {"message": "Let's check that step.", "understanding": "UNDERSTANDS"}
                )
            )

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    result = generate_tutor_turn(
        action="response",
        question="Simplify sqrt((-5)^2)",
        steps=[],
        first_error_step=None,
        diagnosis="Principal square roots",
        history=[],
        student_response="4",
        math_validation={"status": validation_status},
        config=_settings(),
    )
    assert result["understanding"] == expected_understanding
