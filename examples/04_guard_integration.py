#!/usr/bin/env python3
"""Example: Integrating multiple custom validators with a Guard.

This example demonstrates:
- Combining multiple validators with Guard.use() and Guard.use_many()
- Using validators with an LLM call
- Handling ValidationOutcome results
- Different on_fail actions across validators

Usage:
    # Validate static text (no LLM required)
    python examples/04_guard_integration.py

    # Validate LLM output (requires OPENAI_API_KEY)
    python examples/04_guard_integration.py --use-llm
"""

import argparse
import logging
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from guardrails import Guard
from guardrails.types.on_fail import OnFailAction
from src.validators.word_count_validator import WordCountValidator
from src.validators.sentiment_validator import SentimentValidator
from src.validators.regex_pattern_validator import RegexPatternValidator
from src.validators.profanity_free_validator import ProfanityFreeValidator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def create_multi_validator_guard() -> Guard:
    """Create a Guard with multiple custom validators.

    Returns:
        A Guard instance with word count, sentiment, and profanity validators.
    """
    guard = Guard()

    # Validator 1: Ensure response has 10-200 words
    guard.use(
        WordCountValidator(
            min_words=10,
            max_words=200,
            on_fail=OnFailAction.FIX,
        )
    )

    # Validator 2: Ensure positive sentiment
    guard.use(
        SentimentValidator(
            target_sentiment="positive",
            threshold=0.3,
            on_fail=OnFailAction.NOOP,
        )
    )

    # Validator 3: No blocked words
    guard.use(
        ProfanityFreeValidator(
            blocklist=["spam", "scam", "clickbait"],
            on_fail=OnFailAction.FIX,
        )
    )

    return guard


def validate_static_text(guard: Guard) -> None:
    """Validate static text examples without an LLM.

    Args:
        guard: The Guard to use for validation.
    """
    test_cases = [
        (
            "good",
            "This is an amazing and wonderful product that brings great joy to "
            "everyone who uses it. The quality is excellent and the support team "
            "is fantastic and helpful. I love it.",
        ),
        (
            "too short",
            "Short text.",
        ),
        (
            "contains blocked words",
            "This is a spam message trying to sell you a scam product. Do not "
            "fall for this clickbait content that is designed to waste your time.",
        ),
    ]

    for label, text in test_cases:
        print(f"\n--- Test: {label} ---")
        print(f"Input ({len(text.split())} words): {text[:80]}...")
        try:
            result = guard.validate(text)
            print(f"Passed: {result.validation_passed}")
            output = result.validated_output
            if output and isinstance(output, str):
                print(f"Output ({len(output.split())} words): {output[:80]}...")
        except Exception as e:
            print(f"Error: {e}")


def validate_with_llm(guard: Guard) -> None:
    """Validate LLM output using the Guard.

    Requires the OPENAI_API_KEY environment variable to be set.

    Args:
        guard: The Guard to use for validation.
    """
    logger.info("Calling LLM with validation guard...")

    result = guard(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a short, positive product review for a wireless "
                    "keyboard. Keep it between 20 and 100 words."
                ),
            }
        ],
        num_reasks=1,
    )

    print(f"\nValidation passed: {result.validation_passed}")
    print(f"Raw LLM output: {result.raw_llm_output}")
    print(f"Validated output: {result.validated_output}")

    if result.error:
        print(f"Error: {result.error}")


def main():
    parser = argparse.ArgumentParser(
        description="Demonstrate multi-validator Guard integration.",
    )
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="Use an LLM for validation (requires OPENAI_API_KEY).",
    )
    args = parser.parse_args()

    guard = create_multi_validator_guard()
    logger.info("Guard created with %d validators", len(guard.validators))

    if args.use_llm:
        validate_with_llm(guard)
    else:
        validate_static_text(guard)

    print("\nGuard integration example complete.")


if __name__ == "__main__":
    main()
