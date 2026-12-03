"""Conservative, evidence-based labels for common algebra mistakes."""

import re


def diagnose_misconception(previous: str, current: str) -> tuple[str, str]:
    old, new = previous.replace(" ", ""), current.replace(" ", "")
    if "√" in old or "sqrt" in old.casefold() or "^(1/2)" in old:
        return (
            "Radicals and negative values",
            "A square root is the principal non-negative root for real numbers. What does that mean "
            "when the value being squared is negative?",
        )
    if "(" in old and re.search(r"\d+\(", old):
        return (
            "Distributive property",
            "It looks like the number outside the brackets may not have been applied to every term. "
            "Can you check what it multiplies inside the parentheses?",
        )
    if re.search(r"[+-]\d+", old) and re.search(r"[+-]\d+", new):
        return (
            "Sign handling",
            "A sign may have changed while terms were moved or combined. Compare the signs on both sides.",
        )
    if "/" in old or "/" in new:
        return (
            "Fraction operation",
            "A fraction operation may not have been applied to the whole term. Check the numerator and denominator.",
        )
    if re.search(r"\d", old) and re.search(r"\d", new):
        return (
            "Arithmetic or equation manipulation",
            "The equation changes at this line. Let's check the operation used on both sides before deciding why.",
        )
    return (
        "Equation manipulation",
        "This line doesn't preserve the original equation. Let's look at the operation applied to each side.",
    )
