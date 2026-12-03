"""Conditional graph route based on vision uncertainty."""


def after_vision(state: dict) -> str:
    return "review" if state.get("needs_confirmation") else "validate"
