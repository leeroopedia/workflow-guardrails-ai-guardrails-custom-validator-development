#!/usr/bin/env python3
"""Example: Creating a simple function-based validator.

Function-based validators are the simplest pattern in Guardrails. They are
ideal for stateless checks that don't need constructor parameters.

This example creates a validator that ensures text contains no ALL-CAPS words,
then uses it with a Guard.

Usage:
    python examples/01_function_based_validator.py
"""

from guardrails import Guard
from guardrails.validator_base import register_validator
from guardrails.classes.validation.validation_result import (
    FailResult,
    PassResult,
    ValidationResult,
)


@register_validator(name="custom/no_all_caps", data_type="string")
def no_all_caps_validator(value: str, metadata: dict) -> ValidationResult:
    """Reject text that contains ALL-CAPS words (3+ chars).

    This is a function-based validator -- it takes (value, metadata) and
    returns a ValidationResult. The @register_validator decorator handles
    wrapping it into a Validator subclass automatically.

    Args:
        value: The text to validate.
        metadata: Runtime metadata dict (unused here).

    Returns:
        PassResult if no ALL-CAPS words found, FailResult otherwise.
    """
    import re

    all_caps_words = re.findall(r"\b[A-Z]{3,}\b", value)
    if all_caps_words:
        return FailResult(
            error_message=(
                f"Text contains ALL-CAPS words: {', '.join(all_caps_words)}. "
                "Please rewrite without shouting."
            ),
        )
    return PassResult()


def main():
    """Demonstrate the function-based validator."""
    # Step 1: Create a Guard with the function-based validator
    guard = Guard().use(no_all_caps_validator)

    # Step 2: Test with passing input
    passing_text = "This is a normal sentence without any shouting."
    print(f"Input: {passing_text}")
    result = guard.validate(passing_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 3: Test with failing input
    failing_text = "This sentence has LOUD WORDS and SHOUTING in it."
    print(f"Input: {failing_text}")
    try:
        result = guard.validate(failing_text)
        print(f"Passed: {result.validation_passed}")
    except Exception as e:
        print(f"Validation failed (as expected): {e}")
    print()

    print("Function-based validator example complete.")


if __name__ == "__main__":
    main()
