#!/usr/bin/env python3
"""Example: Creating a class-based validator with configurable parameters.

Class-based validators support constructor arguments, making them ideal for
parameterized checks. This example demonstrates the WordCountValidator.

Usage:
    python examples/02_class_based_validator.py
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from guardrails import Guard
from guardrails.types.on_fail import OnFailAction
from src.validators.word_count_validator import WordCountValidator


def main():
    """Demonstrate the class-based WordCountValidator."""
    # Step 1: Create a validator with specific parameters
    validator = WordCountValidator(
        min_words=5,
        max_words=20,
        on_fail=OnFailAction.FIX,  # Automatically truncate if too long
    )

    # Step 2: Create a Guard with the validator
    guard = Guard().use(validator)

    # Step 3: Test with valid input
    valid_text = "This is a sentence with exactly ten words in it."
    print(f"Input ({len(valid_text.split())} words): {valid_text}")
    result = guard.validate(valid_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 4: Test with input that is too long (will be auto-fixed)
    long_text = (
        "This is a very long sentence that contains way more than twenty words "
        "and should be automatically truncated by the fix action to fit within "
        "the maximum word count limit set by the validator."
    )
    print(f"Input ({len(long_text.split())} words): {long_text}")
    result = guard.validate(long_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 5: Test with input that is too short (on_fail=fix can't fix this)
    short_text = "Too short."
    print(f"Input ({len(short_text.split())} words): {short_text}")
    result = guard.validate(short_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    print("Class-based validator example complete.")


if __name__ == "__main__":
    main()
