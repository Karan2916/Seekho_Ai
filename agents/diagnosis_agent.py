"""Diagnosis agent: turns verified evidence into a cautious student-facing hypothesis."""


def describe_diagnosis(validation: dict) -> str:
    if not validation.get("first_error_step"):
        return str(
            validation.get("explanation")
            or "No incorrect transformation was identified in the checked steps."
        )
    return str(validation.get("explanation", "Let's check this transformation together."))
