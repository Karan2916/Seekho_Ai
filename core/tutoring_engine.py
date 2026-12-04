"""Persistable state for the Azure-backed Socratic tutor."""

from dataclasses import dataclass


@dataclass
class TutoringState:
    misconception: str = ""
    incorrect_responses: int = 0
    hints_used: int = 0
    current_hint_level: int = 0
    consecutive_incorrect_answers: int = 0
    understanding_status: str = "Not assessed"
    last_explanation_strategy: str = "none"
    objective_completed: bool = False
    understanding: str = "PARTIALLY_CONFUSED"
    language: str = "en"
    prefers_worked_examples: bool = False
    prefers_visual_explanations: bool = False
    prefers_simpler_language: bool = False
    prefers_progressive_challenge: bool = False
    prefers_smaller_steps: bool = False
