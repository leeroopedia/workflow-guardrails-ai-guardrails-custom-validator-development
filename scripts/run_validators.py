#!/usr/bin/env python3
"""Run all custom validators against sample text.

This script demonstrates the full custom validator development workflow:
1. Define and register custom validators
2. Create a Guard with multiple validators
3. Validate text and inspect results

Usage:
    python scripts/run_validators.py
    python scripts/run_validators.py --text "Your custom text here"
    python scripts/run_validators.py --config config/default.yaml
    python scripts/run_validators.py --help
"""

import argparse
import logging
import sys
import os
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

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

SAMPLE_TEXTS = [
    (
        "Well-formed positive text",
        "This is an excellent product that works wonderfully. I am very pleased "
        "with the quality and the customer service was fantastic. Highly recommended "
        "for anyone looking for a reliable solution.",
    ),
    (
        "Too short",
        "Bad.",
    ),
    (
        "Contains blocked words",
        "This spam message is a scam. Avoid this clickbait content.",
    ),
    (
        "Missing capitalization and period",
        "this text starts lowercase and has no ending punctuation",
    ),
    (
        "Negative sentiment",
        "This is a terrible and horrible product. I hate it and am very "
        "disappointed with the awful quality. The worst experience ever.",
    ),
]


def load_config(config_path: Optional[str]) -> dict:
    """Load configuration from a YAML file.

    Args:
        config_path: Path to the YAML config file.

    Returns:
        A configuration dictionary.
    """
    defaults = {
        "word_count": {"min_words": 10, "max_words": 200},
        "sentiment": {"target_sentiment": "positive", "threshold": 0.5},
        "regex_pattern": {"pattern": r"^[A-Z].*\.$", "match": True},
        "profanity_free": {
            "blocklist": ["spam", "scam", "clickbait", "phishing"],
            "case_sensitive": False,
        },
    }

    if config_path:
        try:
            import yaml

            with open(config_path) as f:
                file_config = yaml.safe_load(f)
            if file_config:
                defaults.update(file_config)
        except ImportError:
            logger.warning("PyYAML not installed. Using default configuration.")
        except FileNotFoundError:
            logger.warning("Config file %s not found. Using defaults.", config_path)

    return defaults


def run_single_validator(
    name: str, guard: Guard, text: str, label: str
) -> None:
    """Run a single validator against a text and print results.

    Args:
        name: Display name of the validator.
        guard: The Guard instance to use.
        text: The text to validate.
        label: Description of the test case.
    """
    print(f"\n  [{name}] {label}")
    print(f"    Input: {text[:70]}{'...' if len(text) > 70 else ''}")

    try:
        result = guard.validate(text)
        status = "PASS" if result.validation_passed else "FAIL"
        print(f"    Result: {status}")
        if result.validated_output and result.validated_output != text:
            output = str(result.validated_output)
            print(f"    Fixed:  {output[:70]}{'...' if len(output) > 70 else ''}")
    except Exception as e:
        print(f"    Result: ERROR - {e}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--text",
        type=str,
        default=None,
        help="Custom text to validate (overrides built-in samples).",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to YAML configuration file.",
    )
    parser.add_argument(
        "--on-fail",
        type=str,
        default="noop",
        choices=["noop", "fix", "reask", "exception", "filter", "refrain"],
        help="On-fail action for all validators. Default: noop.",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    on_fail = OnFailAction(args.on_fail)

    logger.info("Starting custom validator demo...")

    # Build individual guards for each validator
    validators = {
        "WordCount": Guard().use(
            WordCountValidator(
                min_words=config["word_count"]["min_words"],
                max_words=config["word_count"]["max_words"],
                on_fail=on_fail,
            )
        ),
        "Sentiment": Guard().use(
            SentimentValidator(
                target_sentiment=config["sentiment"]["target_sentiment"],
                threshold=config["sentiment"]["threshold"],
                on_fail=on_fail,
            )
        ),
        "RegexPattern": Guard().use(
            RegexPatternValidator(
                pattern=config["regex_pattern"]["pattern"],
                match=config["regex_pattern"]["match"],
                on_fail=on_fail,
            )
        ),
        "ProfanityFree": Guard().use(
            ProfanityFreeValidator(
                blocklist=config["profanity_free"]["blocklist"],
                case_sensitive=config["profanity_free"]["case_sensitive"],
                on_fail=on_fail,
            )
        ),
    }

    # Determine texts to validate
    if args.text:
        texts = [("Custom input", args.text)]
    else:
        texts = SAMPLE_TEXTS

    # Run each validator against each text
    for label, text in texts:
        print(f"\n{'='*60}")
        print(f"Test case: {label}")
        print(f"{'='*60}")

        for name, guard in validators.items():
            run_single_validator(name, guard, text, label)

    print(f"\n{'='*60}")
    logger.info("Custom validator demo complete.")


if __name__ == "__main__":
    main()
