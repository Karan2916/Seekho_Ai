"""Shared state schema for the MathMind LangGraph workflow."""

from typing import Any, TypedDict


class MathMindState(TypedDict, total=False):
    image_bytes: bytes
    filename: str
    question: str
    worksheet_instruction: str
    problem_type: str
    steps: list[str]
    vision: dict[str, Any]
    validation: dict[str, Any]
    diagnosis: str
    needs_confirmation: bool
    error: str
