#!/usr/bin/env python3
"""Example: Validator with custom streaming support.

This example demonstrates the ProfanityFreeValidator, which implements a
custom _chunking_function to process text at paragraph boundaries instead
of sentence boundaries during streaming validation.

Usage:
    python examples/03_streaming_validator.py
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from guardrails import Guard
from guardrails.types.on_fail import OnFailAction
from src.validators.profanity_free_validator import ProfanityFreeValidator


def main():
    """Demonstrate the ProfanityFreeValidator with streaming."""
    # Step 1: Create validator with custom blocklist and fix action
    validator = ProfanityFreeValidator(
        blocklist=["spam", "scam", "clickbait"],
        case_sensitive=False,
        on_fail=OnFailAction.FIX,
    )

    # Step 2: Create a Guard
    guard = Guard().use(validator)

    # Step 3: Test with clean text
    clean_text = "This is a perfectly fine paragraph about technology and innovation."
    print(f"Input: {clean_text}")
    result = guard.validate(clean_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 4: Test with text containing blocked words (auto-fixed via censoring)
    blocked_text = "This message is spam and also a scam. Avoid clickbait content."
    print(f"Input: {blocked_text}")
    result = guard.validate(blocked_text)
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 5: Test with runtime metadata to add extra blocked words
    text_with_extra = "This message promotes gambling and lottery schemes."
    print(f"Input: {text_with_extra}")
    result = guard.validate(
        text_with_extra,
        metadata={"extra_blocklist": ["gambling", "lottery"]},
    )
    print(f"Passed: {result.validation_passed}")
    print(f"Output: {result.validated_output}")
    print()

    # Step 6: Demonstrate the custom chunking function
    print("--- Custom Chunking Demo ---")
    chunks = [
        "First paragraph about valid topics.\n\n",
        "Second paragraph mentions spam ",
        "and scam content.\n\n",
        "Third paragraph is clean.",
    ]

    print("Simulating streaming chunks:")
    for i, chunk in enumerate(chunks):
        result = validator._chunking_function("".join(chunks[: i + 1]))
        status = f"split at: '{result[0][:30]}...'" if result else "accumulating..."
        print(f"  Chunk {i + 1}: {repr(chunk)[:40]} -> {status}")
    print()

    print("Streaming validator example complete.")


if __name__ == "__main__":
    main()
