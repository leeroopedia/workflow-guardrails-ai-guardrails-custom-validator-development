#!/usr/bin/env python3
"""Generate a scaffold for a new custom validator.

Creates a new validator file with the proper structure, registration,
and docstrings. This mirrors Step 1 (Choose Pattern) and Step 2
(Implement Logic) of the Custom Validator Development workflow.

Usage:
    python scripts/create_validator_template.py --name my_validator --data-type string
    python scripts/create_validator_template.py --name my_validator --pattern function
    python scripts/create_validator_template.py --help
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from string import Template

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

CLASS_TEMPLATE = Template('''"""${display_name} Validator.

TODO: Add a description of what this validator checks.

Example:
    >>> from guardrails import Guard
    >>> from src.validators.${file_name} import ${class_name}
    >>> guard = Guard().use(${class_name}())
    >>> result = guard.validate("your text here")
"""

from typing import Any, Dict, List, Optional

from guardrails.validator_base import (
    Validator,
    register_validator,
)
from guardrails.classes.validation.validation_result import (
    FailResult,
    PassResult,
    ValidationResult,
)


@register_validator(name="custom/${validator_name}", data_type="${data_type}")
class ${class_name}(Validator):
    """TODO: Describe what this validator checks.

    Attributes:
        TODO: List configurable attributes.
    """

    def __init__(
        self,
        on_fail: Optional[str] = None,
        **kwargs,
    ):
        """Initialize the ${class_name}.

        Args:
            on_fail: Action to take when validation fails.
            **kwargs: Additional keyword arguments for the base Validator.
        """
        super().__init__(on_fail=on_fail, **kwargs)
        # TODO: Add your constructor parameters here

    def _validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        """Validate the input value.

        Args:
            value: The value to validate.
            metadata: Runtime metadata from the Guard call.

        Returns:
            PassResult if validation passes, FailResult otherwise.
        """
        # TODO: Implement your validation logic here
        #
        # Return PassResult() for valid input:
        #   return PassResult()
        #
        # Return FailResult for invalid input:
        #   return FailResult(
        #       error_message="Explain why it failed",
        #       fix_value=corrected_value,  # Optional: for on_fail="fix"
        #   )

        return PassResult()

    def _chunking_function(self, chunk: str) -> List[str]:
        """Optional: Custom chunking strategy for streaming validation.

        Override this method to change how streaming text is split
        before validation. The default splits on sentence boundaries.

        Args:
            chunk: The accumulated text so far.

        Returns:
            Empty list if not enough text, or [text_to_validate, remaining].
        """
        return super()._chunking_function(chunk)
''')

FUNCTION_TEMPLATE = Template('''"""${display_name} Validator (function-based).

TODO: Add a description of what this validator checks.

Usage:
    >>> from guardrails import Guard
    >>> from src.validators.${file_name} import ${function_name}
    >>> guard = Guard().use(${function_name})
    >>> result = guard.validate("your text here")
"""

from guardrails.validator_base import register_validator
from guardrails.classes.validation.validation_result import (
    FailResult,
    PassResult,
    ValidationResult,
)


@register_validator(name="custom/${validator_name}", data_type="${data_type}")
def ${function_name}(value: str, metadata: dict) -> ValidationResult:
    """TODO: Describe what this validator checks.

    Args:
        value: The value to validate.
        metadata: Runtime metadata from the Guard call.

    Returns:
        PassResult if validation passes, FailResult otherwise.
    """
    # TODO: Implement your validation logic here
    #
    # Return PassResult() for valid input:
    #   return PassResult()
    #
    # Return FailResult for invalid input:
    #   return FailResult(error_message="Explain why it failed")

    return PassResult()
''')


def to_class_name(name: str) -> str:
    """Convert a snake_case name to PascalCase class name.

    Args:
        name: The snake_case validator name.

    Returns:
        PascalCase class name with 'Validator' suffix.
    """
    parts = name.replace("-", "_").split("_")
    class_name = "".join(p.capitalize() for p in parts)
    if not class_name.endswith("Validator"):
        class_name += "Validator"
    return class_name


def to_display_name(name: str) -> str:
    """Convert a snake_case name to a human-readable display name.

    Args:
        name: The snake_case validator name.

    Returns:
        Human-readable display name.
    """
    parts = name.replace("-", "_").split("_")
    return " ".join(p.capitalize() for p in parts)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--name",
        type=str,
        required=True,
        help="Validator name in snake_case (e.g., 'my_custom_check').",
    )
    parser.add_argument(
        "--data-type",
        type=str,
        default="string",
        choices=["string", "integer", "float", "date", "time", "list", "object", "all"],
        help="Data type this validator targets. Default: string.",
    )
    parser.add_argument(
        "--pattern",
        type=str,
        default="class",
        choices=["class", "function"],
        help="Validator pattern: 'class' (default) or 'function'.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="src/validators",
        help="Directory to write the validator file. Default: src/validators.",
    )
    args = parser.parse_args()

    validator_name = args.name.replace("-", "_")
    file_name = f"{validator_name}_validator" if not validator_name.endswith("_validator") else validator_name
    class_name = to_class_name(validator_name)
    display_name = to_display_name(validator_name)
    function_name = f"{validator_name}_validator" if not validator_name.endswith("_validator") else validator_name

    output_path = Path(args.output_dir) / f"{file_name}.py"

    if output_path.exists():
        logger.error("File already exists: %s", output_path)
        sys.exit(1)

    template_vars = {
        "validator_name": validator_name,
        "file_name": file_name,
        "class_name": class_name,
        "display_name": display_name,
        "function_name": function_name,
        "data_type": args.data_type,
    }

    if args.pattern == "class":
        content = CLASS_TEMPLATE.substitute(template_vars)
    else:
        content = FUNCTION_TEMPLATE.substitute(template_vars)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content)

    logger.info("Created %s validator: %s", args.pattern, output_path)
    logger.info("Class name: %s", class_name)
    logger.info("Registry name: custom/%s", validator_name)
    logger.info("")
    logger.info("Next steps:")
    logger.info("  1. Edit %s and implement the validation logic", output_path)
    logger.info("  2. Add to src/validators/__init__.py")
    logger.info("  3. Write tests in tests/test_%s.py", file_name)
    logger.info("  4. Run: python scripts/run_validators.py")


if __name__ == "__main__":
    main()
