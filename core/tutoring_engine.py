"""Persistable state for the Azure-backed Socratic tutor."""

from dataclasses import dataclass


@dataclass
class TutoringState:
    misconception: str = ""
    incorrect_responses: int = 0
    hints_used: int = 0
    understanding: str = "PARTIALLY_CONFUSED"
    language: str = "en"
    prefers_worked_examples: bool = False
    prefers_visual_explanations: bool = False
    prefers_simpler_language: bool = False
    prefers_progressive_challenge: bool = False
    prefers_smaller_steps: bool = False
