"""Azure AI Foundry vision/chat adapter; errors are sanitized before reaching the UI."""

import base64
import json
import logging
import re

from config.settings import Settings, settings

logger = logging.getLogger(__name__)


class AzureConfigurationError(RuntimeError):
    pass


class AzureServiceError(RuntimeError):
    pass


class PracticeGenerationError(AzureServiceError):
    """The model returned an unreadable or incomplete practice candidate."""


def _client(config: Settings):
    if not config.live_ai_ready:
        missing = ", ".join(config.missing_live_settings())
        raise AzureConfigurationError(
            f"Azure vision is not configured. Add {missing} to mathmind/.env, then restart."
        )
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise AzureConfigurationError(
            "The Azure model adapter is unavailable. Install the project requirements."
        ) from exc
    return OpenAI(
        base_url=config.azure_ai_endpoint,
        api_key=config.azure_ai_api_key,
        timeout=45,
        max_retries=1,
    )


def _safe_error_message(exc: Exception, api_key: str) -> str:
    message = str(exc).strip() or "No error message was provided."
    message = re.sub(r"[\r\n\t]+", " ", message)
    if api_key:
        message = message.replace(api_key, "[REDACTED]")
    message = re.sub(
        r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+",
        r"\1[REDACTED]",
        message,
    )
    message = re.sub(
        r"(?i)(api[-_ ]?key\s*[:=]\s*)[^\s,;]+",
        r"\1[REDACTED]",
        message,
    )
    return message


def extract_handwriting(
    image_bytes: bytes,
    ocr_text: str = "",
    image_mime: str = "image/jpeg",
    config: Settings = settings,
) -> dict:
    """Use a vision-enabled deployment to return structured math and uncertainty."""
    model = _client(config)
    encoded = base64.b64encode(image_bytes).decode("ascii")
    instruction = (
        "You are a careful math handwriting transcription and reasoning service. Read the "
        "uploaded image and optional OCR text. Separate the worksheet_instruction (for example "
        "'Which step is wrong?' or 'Simplify') from the mathematical question/expression, the "
        "student's ordered work, and any final answer. Never put a natural-language worksheet "
        "instruction in question. If the sheet has only an instruction and worked lines, keep "
        "question empty and return the instruction separately. Do not require equals signs: a "
        "line may be a standalone expression. Preserve radicals, exponents, signs, brackets and "
        "fractions exactly; use √(...) or sqrt(...), ^ for powers, and mark uncertain symbols. "
        "Classify problem_type as one of expression_simplification, equation_solving, "
        "step_transformations, identify_incorrect_step, proof. Return ONLY valid JSON with keys "
        "question (string), worksheet_instruction (string), problem_type (string), "
        "steps (array of {step_number: integer, expression: string, confidence: number}), "
        "uncertain_regions (array of strings), subject (string), topic (string). Preserve the "
        "student's exact work; do not correct it or infer missing symbols. Put an instruction "
        "such as 'Which step is WRONG?' in worksheet_instruction, not question. If one symbol "
        "or line is unclear, identify only that region and lower that step's confidence; do not "
        "mark unrelated lines uncertain. "
        f"OCR text (may be wrong): {ocr_text or '[not available]'}"
    )
    try:
        response = model.responses.create(
            model=config.azure_ai_model_deployment,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": instruction},
                        {
                            "type": "input_image",
                            "image_url": f"data:{image_mime};base64,{encoded}",
                        },
                    ],
                }
            ],
        )
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        if not isinstance(status, int):
            status = getattr(getattr(exc, "response", None), "status_code", None)
        if not isinstance(status, int):
            status = "unavailable"
        safe_message = _safe_error_message(exc, config.azure_ai_api_key)
        error_type = type(exc).__name__
        logger.error(
            "Azure vision request failed (http_status=%s, error_type=%s, error_message=%s)",
            status,
            error_type,
            safe_message,
        )
        raise AzureServiceError(
            f"Azure vision request failed (HTTP status {status}, {error_type}): {safe_message}"
        ) from None

    try:
        content = response.output_text
        parsed = json.loads(
            str(content).strip().removeprefix("```json").removesuffix("```").strip()
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise AzureServiceError(
            "The vision service returned an unreadable response. Please retry."
        ) from exc
    if not isinstance(parsed, dict) or not isinstance(parsed.get("steps"), list):
        raise AzureServiceError("The vision service response was missing the expected solution steps.")
    parsed["steps"] = [
        {
            "step_number": int(item.get("step_number", index)),
            "expression": str(item["expression"]).strip(),
            "confidence": max(0.0, min(1.0, float(item.get("confidence", 0.0)))),
        }
        for index, item in enumerate(parsed["steps"], start=1)
        if isinstance(item, dict) and item.get("expression")
    ]
    parsed["question"] = str(parsed.get("question", "")).strip()
    parsed["worksheet_instruction"] = str(parsed.get("worksheet_instruction", "")).strip()
    parsed["problem_type"] = str(parsed.get("problem_type", "")).strip()
    parsed["uncertain_regions"] = [
        str(item) for item in parsed.get("uncertain_regions", []) if str(item).strip()
    ]
    parsed["requires_confirmation"] = bool(
        parsed.get("requires_confirmation") or parsed["uncertain_regions"]
    )
    if not parsed["question"] and not parsed["worksheet_instruction"]:
        parsed["question"] = parsed["steps"][0]["expression"] if parsed["steps"] else ""
    if not (parsed["question"] or parsed["worksheet_instruction"]) or not parsed["steps"]:
        raise AzureServiceError("The image didn't contain a clear question and solution. Try a sharper photo.")
    low_confidence = [step for step in parsed["steps"] if step["confidence"] < 0.72]
    if low_confidence and not parsed["uncertain_regions"]:
        parsed["uncertain_regions"] = [
            f"Step {step['step_number']}: {step['expression']}" for step in low_confidence
        ]
    if low_confidence:
        parsed["requires_confirmation"] = True
    return parsed


def generate_tutor_turn(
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
    config: Settings = settings,
) -> dict:
    """Generate one contextual Socratic tutor turn using the configured Responses deployment."""
    if action not in {"opening", "hint", "response", "review"}:
        raise ValueError("Unsupported tutor action.")
    if action == "response" and not student_response.strip():
        raise ValueError("A student response is required.")

    client = _client(config)
    conversation = [
        {"role": role, "content": content}
        for role, content in history[-12:]
        if role in {"assistant", "user"} and content.strip()
    ]
    context = {
        "question": question,
        "student_steps": steps,
        "first_incorrect_step": first_error_step,
        "diagnosis": diagnosis,
        "problem_type": problem_type,
        "worksheet_instruction": worksheet_instruction,
        "analysis_status": analysis_status,
        "language": language,
        "action": action,
        "hint_level": max(0, min(hint_level, 4)),
        "progress_step": max(0, progress_step),
        "progress_total": max(1, progress_total),
        "learning_preferences": learning_preferences or {},
        "student_response": student_response.strip(),
        "math_validation": math_validation or {},
        "recent_conversation": conversation,
    }
    instructions = (
        "You are MathMind, an encouraging Socratic mathematics tutor. Use the actual mathematical "
        "question, worksheet instruction, work, and analysis status supplied by the application. "
        "Use a first-incorrect-step diagnosis only when one is explicitly identified. Do not assume "
        "a particular equation or misconception. Never reveal the final answer or complete "
        "solution while the student is still working. Keep every reply concise: at most three "
        "short sentences, with one focused question at most. Use beginner-friendly words and avoid "
        "technical terms unless you explain them. Put important inline math in $...$ and a standalone "
        "equation on its own line as $$...$$. "
        "Use the supplied problem type and worksheet instruction as context. If analysis_status "
        "is uncertain, ask a focused clarification about the identified handwriting and do not "
        "judge it incorrect. If analysis_status is consistent, say the checked lines appear "
        "consistent and offer a review/practice question; do not invent a mistake. Only focus on "
        "a first incorrect step when analysis_status is mistake and one is supplied. "
        "Use current_hint_level, consecutive_incorrect_answers, understanding_status, and "
        "last_explanation_strategy from learning_preferences to adapt support. Hint progression "
        "must be genuinely different: level 1 gives one small clue; level 2 explains the needed "
        "idea in simpler beginner language; level 3 teaches it with a small, different example; "
        "level 4 returns to the student's problem and guides one small reasoning step at a time. "
        "Do not repeat or merely rephrase the last explanation strategy; use recent_conversation "
        "to avoid repeating the same clue. If the student struggles with a prerequisite, explain "
        "that prerequisite briefly before returning to the problem. "
        "For review actions, explain the same concept in a different way or give a brief new "
        "example without giving away the answer to an active exercise. "
        "For practice analysis_status, encourage an independent attempt and do not reveal its "
        "expected answer. "
        "When progress_step reaches progress_total, acknowledge the demonstrated reasoning and "
        "offer these clear next choices: 'Practice a similar question' or 'Review this concept'. "
        "Do not end with an open-ended yes/no question. "
        "For a hint, give only the current level of help and end with one simple question. For an "
        "incorrect response, acknowledge the specific misconception, simplify using the next "
        "strategy, and ask one small question; never repeat the previous hint or reveal the full "
        "solution. If understanding_status is Unresolved, tell the student briefly that a teacher "
        "can help, without falsely claiming progress. For a correct response, acknowledge it, "
        "briefly say why the reasoning works, and do not ask another question or suggest another "
        "hint. A simple affirmation is not evidence of mathematical understanding. "
        "If math_validation is provided, follow its status exactly and do not override "
        "the deterministic result. Classify understanding as UNDERSTANDS only when the student's response "
        "demonstrates correct reasoning for the current step; otherwise use PARTIALLY_CONFUSED "
        "or STILL_CONFUSED. Do not infer correctness from confidence or vague agreement. Reply "
        "only as JSON with exactly these string keys: message, understanding. The understanding "
        "value must be one of UNDERSTANDS, PARTIALLY_CONFUSED, STILL_CONFUSED. For opening and "
        "hint actions, use PARTIALLY_CONFUSED. Respond in the requested language."
    )
    try:
        response = client.responses.create(
            model=config.azure_ai_model_deployment,
            instructions=instructions,
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": json.dumps(context, ensure_ascii=False),
                        }
                    ],
                }
            ],
        )
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        if not isinstance(status, int):
            status = getattr(getattr(exc, "response", None), "status_code", None)
        if not isinstance(status, int):
            status = "unavailable"
        safe_message = _safe_error_message(exc, config.azure_ai_api_key)
        error_type = type(exc).__name__
        logger.error(
            "Azure tutor request failed (http_status=%s, error_type=%s, error_message=%s)",
            status,
            error_type,
            safe_message,
        )
        raise AzureServiceError(
            f"Azure tutor request failed (HTTP status {status}, {error_type}): {safe_message}"
        ) from None

    try:
        content = str(response.output_text).strip()
        parsed = json.loads(
            content.removeprefix("```json").removesuffix("```").strip()
        )
    except (ValueError, TypeError, AttributeError) as exc:
        raise AzureServiceError("The tutor returned an unreadable response. Please retry.") from exc
    if (
        not isinstance(parsed, dict)
        or not isinstance(parsed.get("message"), str)
        or not parsed["message"].strip()
        or parsed.get("understanding")
        not in {"UNDERSTANDS", "PARTIALLY_CONFUSED", "STILL_CONFUSED"}
    ):
        raise AzureServiceError("The tutor response was missing the expected feedback.")
    if action != "response":
        parsed["understanding"] = "PARTIALLY_CONFUSED"
    if math_validation:
        validation_status = math_validation.get("status")
        if validation_status == "correct":
            parsed["understanding"] = "UNDERSTANDS"
        elif validation_status == "incorrect":
            parsed["understanding"] = "STILL_CONFUSED"
        else:
            parsed["understanding"] = "PARTIALLY_CONFUSED"
    if action == "response" and parsed["understanding"] == "UNDERSTANDS":
        sentences = re.split(r"(?<=[.!?])\s+", parsed["message"].strip())
        acknowledgement = [
            sentence for sentence in sentences if sentence.strip() and not sentence.strip().endswith("?")
        ][:2]
        parsed["message"] = " ".join(acknowledgement).strip() or (
            "Good work—your reasoning shows that you understand this step."
        )
    return {"message": parsed["message"].strip(), "understanding": parsed["understanding"]}


def generate_similar_practice(
    *,
    question: str,
    problem_type: str,
    misconception: str,
    diagnosis: str,
    history: list[tuple[str, str]],
    retry_feedback: str = "",
    config: Settings = settings,
) -> dict:
    """Generate an unseen same-concept exercise and a machine-checkable private answer."""
    client = _client(config)
    context = {
        "original_question": question,
        "problem_type": problem_type,
        "misconception": misconception,
        "diagnosis": diagnosis,
        "retry_feedback": retry_feedback,
        "recent_conversation": [
            {"role": role, "content": content}
            for role, content in history[-8:]
            if role in {"assistant", "user"} and content.strip()
        ],
    }
    instructions = (
        "Generate one new practice exercise that tests the same concept/misconception, not a "
        "copy of the original. Return ONLY JSON with string keys task, steps (array of math "
        "expressions, no numbering), expected_answer, concept, problem_type. Use either "
        "expression_simplification with task 'Simplify this expression' and steps containing "
        "one or more equivalent transformations from question to answer, or "
        "identify_incorrect_step with task 'Which step is incorrect? Explain why.' and a sequence "
        "of at least three standalone expressions where exactly one transformation is wrong. "
        "For simplification expected_answer is one mathematical expression. For identify step, "
        "expected_answer is the one-based index of the first invalid step. Use only expressions "
        "supported by the safe parser: numbers, variables, parentheses, + - * / ^, sqrt(...), "
        "or √(...). Ensure every proposed line is readable and the expected answer matches the "
        "sequence. Do not include solutions in task. Avoid unsupported variable equations."
    )
    try:
        response = client.responses.create(
            model=config.azure_ai_model_deployment,
            instructions=instructions,
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": json.dumps(context, ensure_ascii=False),
                        }
                    ],
                }
            ],
        )
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        if not isinstance(status, int):
            status = getattr(getattr(exc, "response", None), "status_code", None)
        if not isinstance(status, int):
            status = "unavailable"
        safe_message = _safe_error_message(exc, config.azure_ai_api_key)
        error_type = type(exc).__name__
        logger.error(
            "Azure similar-practice request failed (http_status=%s, error_type=%s, error_message=%s)",
            status,
            error_type,
            safe_message,
        )
        raise AzureServiceError(
            f"Azure similar-practice request failed (HTTP status {status}, {error_type}): {safe_message}"
        ) from None
    try:
        content = str(response.output_text).strip()
        parsed = json.loads(content.removeprefix("```json").removesuffix("```").strip())
    except (ValueError, TypeError, AttributeError) as exc:
        raise PracticeGenerationError("The tutor returned an unreadable practice question.") from exc
    if (
        not isinstance(parsed, dict)
        or any(
            not isinstance(parsed.get(key), str) or not parsed[key].strip()
            for key in ("task", "expected_answer", "concept", "problem_type")
        )
        or not isinstance(parsed.get("steps"), list)
        or not parsed["steps"]
        or any(not isinstance(step, str) or not step.strip() for step in parsed["steps"])
        or parsed["problem_type"]
        not in {"expression_simplification", "identify_incorrect_step"}
    ):
        raise PracticeGenerationError("The tutor response was missing a valid practice question.")
    return {
        "task": parsed["task"].strip(),
        "steps": [step.strip() for step in parsed["steps"]],
        "expected_answer": parsed["expected_answer"].strip(),
        "concept": parsed["concept"].strip(),
        "problem_type": parsed["problem_type"].strip(),
    }
