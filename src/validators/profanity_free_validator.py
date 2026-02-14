"""Profanity-Free Validator - Word-list validator with custom streaming support.

Demonstrates:
- Custom _chunking_function for streaming validation
- Word-list-based validation with configurable blocklists
- Providing fix_value by censoring profane words
- ErrorSpan for marking exact locations of profanity

Example:
    >>> from guardrails import Guard
    >>> from src.validators.profanity_free_validator import ProfanityFreeValidator
    >>> guard = Guard().use(
    ...     ProfanityFreeValidator(
    ...         blocklist=["spam", "scam"],
    ...         on_fail="fix",
    ...     )
    ... )
    >>> result = guard.validate("This is spam content")
"""

import re
from typing import Any, Dict, List, Optional

from guardrails.validator_base import (
    Validator,
    register_validator,
)
from guardrails.classes.validation.validation_result import (
    ErrorSpan,
    FailResult,
    PassResult,
    ValidationResult,
)

# Default blocklist for demonstration. In production, use a comprehensive
# list or an ML-based content moderation model.
DEFAULT_BLOCKLIST = [
    "spam",
    "scam",
    "clickbait",
    "phishing",
]


@register_validator(name="custom/profanity_free", data_type="string")
class ProfanityFreeValidator(Validator):
    """Validates that text does not contain words from a configurable blocklist.

    When a blocked word is found, the validator can optionally fix the
    output by replacing blocked words with asterisks (censoring).

    Supports streaming validation with a custom chunking function that
    splits on paragraph boundaries instead of the default sentence boundaries.

    Attributes:
        blocklist: List of words that should not appear in the output.
        case_sensitive: Whether matching is case-sensitive. Defaults to False.
    """

    def __init__(
        self,
        blocklist: Optional[List[str]] = None,
        case_sensitive: bool = False,
        on_fail: Optional[str] = None,
        **kwargs,
    ):
        """Initialize the ProfanityFreeValidator.

        Args:
            blocklist: Words to block. Uses a default list if not provided.
            case_sensitive: Whether matching should be case-sensitive.
            on_fail: Action to take when validation fails.
            **kwargs: Additional keyword arguments for the base Validator.
        """
        super().__init__(
            on_fail=on_fail,
            case_sensitive=case_sensitive,
            **kwargs,
        )
        self.blocklist = blocklist or DEFAULT_BLOCKLIST
        self.case_sensitive = case_sensitive

        # Pre-compile patterns for each blocked word
        flags = 0 if case_sensitive else re.IGNORECASE
        self._patterns = {
            word: re.compile(r"\b" + re.escape(word) + r"\b", flags)
            for word in self.blocklist
        }

    def _chunking_function(self, chunk: str) -> List[str]:
        """Custom chunking strategy that splits on paragraph boundaries.

        Instead of the default sentence-boundary splitting, this validator
        accumulates text until a paragraph break (double newline) is found.
        This is useful for validators that need broader context.

        Args:
            chunk: The accumulated text so far.

        Returns:
            Empty list if no paragraph boundary found, or a two-element list
            [text_to_validate, remaining_text].
        """
        # Look for paragraph breaks (double newline)
        paragraph_break = chunk.find("\n\n")
        if paragraph_break == -1:
            # Also check for single newline followed by content
            # as a fallback after accumulating enough text
            if len(chunk) > 500:
                # Force validation after 500 chars even without paragraph break
                last_space = chunk.rfind(" ", 0, len(chunk) - 50)
                if last_space > 0:
                    return [chunk[:last_space], chunk[last_space:].lstrip()]
            return []

        text_to_validate = chunk[:paragraph_break]
        remaining = chunk[paragraph_break + 2:]
        return [text_to_validate, remaining]

    def _censor_word(self, word: str) -> str:
        """Replace a word with asterisks, keeping the first letter.

        Args:
            word: The word to censor.

        Returns:
            The censored version, e.g., "spam" -> "s***".
        """
        if len(word) <= 1:
            return "*"
        return word[0] + "*" * (len(word) - 1)

    def _validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        """Validate that the text does not contain blocked words.

        Args:
            value: The string value to validate.
            metadata: Runtime metadata. Supports optional keys:
                - "extra_blocklist": Additional words to block at runtime.

        Returns:
            PassResult if no blocked words found, FailResult otherwise.
        """
        if not isinstance(value, str):
            return FailResult(
                error_message=f"Expected string, got {type(value).__name__}",
            )

        # Merge runtime blocklist from metadata if provided
        extra_blocklist = metadata.get("extra_blocklist", [])
        runtime_patterns = dict(self._patterns)
        if extra_blocklist:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            for word in extra_blocklist:
                runtime_patterns[word] = re.compile(
                    r"\b" + re.escape(word) + r"\b", flags
                )

        found_words: List[str] = []
        error_spans: List[ErrorSpan] = []
        fixed_value = value

        for word, pattern in runtime_patterns.items():
            for match in pattern.finditer(value):
                found_words.append(word)
                error_spans.append(
                    ErrorSpan(
                        start=match.start(),
                        end=match.end(),
                        reason=f"Blocked word found: '{word}'",
                    )
                )
                # Build fix_value by censoring
                censored = self._censor_word(match.group())
                fixed_value = fixed_value[: match.start()] + censored + fixed_value[match.end() :]

        if not found_words:
            return PassResult()

        unique_words = sorted(set(found_words))
        return FailResult(
            error_message=(
                f"Text contains blocked words: {', '.join(unique_words)}. "
                "Please rewrite without using these terms."
            ),
            fix_value=fixed_value,
            error_spans=error_spans,
        )
