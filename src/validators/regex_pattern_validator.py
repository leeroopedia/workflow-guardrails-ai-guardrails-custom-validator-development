"""Regex Pattern Validator - Pattern matching with programmatic fixes.

Demonstrates:
- Regex-based validation logic
- Providing fix_value with automatic correction
- Using ErrorSpan to mark specific failure locations
- Supporting multiple data types

Example:
    >>> from guardrails import Guard
    >>> from src.validators.regex_pattern_validator import RegexPatternValidator
    >>> guard = Guard().use(
    ...     RegexPatternValidator(
    ...         pattern=r"^[A-Z].*\\.$",
    ...         match=True,
    ...         on_fail="fix",
    ...     )
    ... )
    >>> result = guard.validate("hello world")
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


@register_validator(name="custom/regex_pattern", data_type="string")
class RegexPatternValidator(Validator):
    """Validates that text matches (or does not match) a given regex pattern.

    When match=True, the text must match the pattern to pass.
    When match=False, the text must NOT match the pattern to pass.

    Supports automatic fixing for common patterns like requiring
    capitalization or ending punctuation.

    Attributes:
        pattern: The regex pattern to match against.
        match: If True, the value must match the pattern. If False, it must not.
    """

    def __init__(
        self,
        pattern: str = r".*",
        match: bool = True,
        on_fail: Optional[str] = None,
        **kwargs,
    ):
        """Initialize the RegexPatternValidator.

        Args:
            pattern: The regex pattern to check.
            match: Whether the value should match (True) or not match (False).
            on_fail: Action to take when validation fails.
            **kwargs: Additional keyword arguments for the base Validator.
        """
        super().__init__(on_fail=on_fail, pattern=pattern, match=match, **kwargs)
        self.pattern = pattern
        self.match = match

        # Pre-compile the pattern for performance
        try:
            self._compiled = re.compile(pattern)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern '{pattern}': {e}")

    def _attempt_fix(self, value: str) -> Optional[str]:
        """Attempt to fix the value to match the pattern.

        Handles common fix scenarios:
        - Capitalize first letter if pattern requires ^[A-Z]
        - Add trailing period if pattern requires \\.$

        Args:
            value: The value that failed validation.

        Returns:
            A fixed value if a fix is possible, None otherwise.
        """
        fixed = value

        # Try capitalizing the first character
        if re.search(r"\^?\[A-Z\]", self.pattern) and fixed and fixed[0].islower():
            fixed = fixed[0].upper() + fixed[1:]

        # Try adding a trailing period
        if re.search(r"\\\.\$?$", self.pattern) and not fixed.endswith("."):
            fixed = fixed.rstrip() + "."

        # Check if the fix actually works
        if self._compiled.search(fixed):
            return fixed

        return None

    def _find_error_spans(self, value: str) -> List[ErrorSpan]:
        """Identify which parts of the text don't match the pattern.

        Args:
            value: The text to analyze.

        Returns:
            A list of ErrorSpan objects marking problem areas.
        """
        spans = []

        # Check if the first character fails a capitalization requirement
        if re.search(r"\^?\[A-Z\]", self.pattern) and value and value[0].islower():
            spans.append(
                ErrorSpan(
                    start=0,
                    end=1,
                    reason="First character must be uppercase.",
                )
            )

        # Check if trailing punctuation is missing
        if re.search(r"\\\.\$?$", self.pattern) and not value.endswith("."):
            spans.append(
                ErrorSpan(
                    start=max(0, len(value) - 1),
                    end=len(value),
                    reason="Text must end with a period.",
                )
            )

        # Fallback: mark the entire text
        if not spans:
            spans.append(
                ErrorSpan(
                    start=0,
                    end=len(value),
                    reason=f"Text does not match pattern: {self.pattern}",
                )
            )

        return spans

    def _validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        """Validate the value against the regex pattern.

        Args:
            value: The string value to validate.
            metadata: Runtime metadata from the Guard call.

        Returns:
            PassResult if pattern requirement is met, FailResult otherwise.
        """
        if not isinstance(value, str):
            return FailResult(
                error_message=f"Expected string, got {type(value).__name__}",
            )

        matches = bool(self._compiled.search(value))

        if self.match and matches:
            return PassResult()
        elif not self.match and not matches:
            return PassResult()

        if self.match:
            fix_value = self._attempt_fix(value)
            error_spans = self._find_error_spans(value)
            return FailResult(
                error_message=(
                    f"Text does not match required pattern: {self.pattern}. "
                    "Please rewrite to match the expected format."
                ),
                fix_value=fix_value,
                error_spans=error_spans,
            )
        else:
            return FailResult(
                error_message=(
                    f"Text must NOT match pattern: {self.pattern}. "
                    "Please rewrite to avoid the prohibited pattern."
                ),
            )
