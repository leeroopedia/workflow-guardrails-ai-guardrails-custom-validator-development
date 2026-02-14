# Custom Validator Development for Guardrails AI

> Create, test, and publish custom validators for the Guardrails framework to enforce domain-specific rules on LLM output.

## Overview

### What is this?

This repository provides a complete guide and working examples for building custom validators in the [Guardrails AI](https://github.com/guardrails-ai/guardrails) framework. Validators are reusable components that check, filter, or fix LLM output based on rules you define -- from simple regex checks to ML-based content classification.

### Why use this?

The Guardrails Hub provides many built-in validators, but real-world applications often need domain-specific checks: proprietary compliance rules, custom content policies, specialized format requirements, or integration with internal ML models. This workflow shows you how to build validators that plug directly into the Guardrails validation pipeline alongside Hub validators.

### When to use this?

Use this workflow when:

- Existing Hub validators don't cover your validation requirements
- You need to enforce organization-specific business rules on LLM output
- You want to integrate a custom ML model (e.g., a HuggingFace classifier) as a validator
- You're contributing a new validator back to the Guardrails Hub

**Example use cases:**

- Enforce word count limits with automatic truncation
- Run sentiment analysis on LLM responses
- Check output against regex patterns with auto-fix
- Block prohibited words/phrases with configurable blocklists
- Integrate proprietary content moderation models

---

## Quick Start

### Prerequisites

- Python 3.10+
- A Guardrails AI installation (`pip install guardrails-ai`)
- (Optional) An OpenAI API key if running LLM-integrated examples

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-guardrails-ai-guardrails-custom-validator-development.git
cd workflow-guardrails-ai-guardrails-custom-validator-development
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run all validators against sample texts
python scripts/run_validators.py

# Run with a custom on-fail action
python scripts/run_validators.py --on-fail fix

# Validate your own text
python scripts/run_validators.py --text "Your text to validate"

# Generate a scaffold for a new validator
python scripts/create_validator_template.py --name my_check --data-type string
```

---

## Project Structure

```
workflow-guardrails-ai-guardrails-custom-validator-development/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default validator parameters
├── src/
│   ├── __init__.py
│   ├── validators/               # Custom validator implementations
│   │   ├── __init__.py
│   │   ├── word_count_validator.py       # Step 2: Class-based with fix_value
│   │   ├── sentiment_validator.py        # Step 2: ML inference pattern
│   │   ├── regex_pattern_validator.py    # Step 2: ErrorSpan + auto-fix
│   │   └── profanity_free_validator.py   # Step 3: Custom streaming support
│   └── utils/
│       ├── __init__.py
│       └── validation_helpers.py  # Shared text processing utilities
├── examples/                      # Step-by-step examples (numbered)
│   ├── 01_function_based_validator.py    # Step 1: Function pattern
│   ├── 02_class_based_validator.py       # Step 1: Class pattern
│   ├── 03_streaming_validator.py         # Step 3: Streaming support
│   └── 04_guard_integration.py           # Step 4: Multi-validator Guard
├── scripts/
│   ├── run_validators.py          # Main entry point
│   └── create_validator_template.py  # Scaffold generator
└── tests/
    ├── test_validators.py         # Validator unit tests
    └── test_utils.py              # Utility function tests
```

**Why this structure?** Custom validator development is a plugin/library authoring workflow. The structure separates validator implementations (`src/validators/`) from usage examples (`examples/`) and tooling (`scripts/`). Each example is numbered to follow the workflow steps: choosing a pattern, implementing logic, adding streaming, and integrating with Guards.

---

## Configuration

Validator parameters can be set via `config/default.yaml` or overridden at the command line.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `word_count.min_words` | Minimum word count for output | `10` |
| `word_count.max_words` | Maximum word count for output | `200` |
| `sentiment.target_sentiment` | Required sentiment: positive, negative, neutral | `positive` |
| `sentiment.threshold` | Minimum confidence for target sentiment | `0.5` |
| `regex_pattern.pattern` | Regex pattern to match against | `^[A-Z].*\.$` |
| `profanity_free.blocklist` | List of blocked words | `[spam, scam, clickbait, phishing]` |

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows five steps, each demonstrated by code in this repository:

#### Step 1: Choose a Validator Pattern

**Function-based** (simple, no constructor parameters):

```python
from guardrails.validator_base import register_validator
from guardrails.classes.validation.validation_result import PassResult, FailResult

@register_validator(name="custom/no_all_caps", data_type="string")
def no_all_caps(value: str, metadata: dict):
    import re
    if re.findall(r"\b[A-Z]{3,}\b", value):
        return FailResult(error_message="No ALL-CAPS words allowed.")
    return PassResult()
```

**Class-based** (supports parameters, state, ML models):

```python
from guardrails.validator_base import Validator, register_validator
from guardrails.classes.validation.validation_result import PassResult, FailResult

@register_validator(name="custom/word_count", data_type="string")
class WordCountValidator(Validator):
    def __init__(self, min_words=1, max_words=500, on_fail=None, **kwargs):
        super().__init__(on_fail=on_fail, min_words=min_words, max_words=max_words, **kwargs)
        self.min_words = min_words
        self.max_words = max_words

    def _validate(self, value, metadata):
        count = len(value.split())
        if count < self.min_words:
            return FailResult(error_message=f"Too few words: {count}")
        if count > self.max_words:
            return FailResult(
                error_message=f"Too many words: {count}",
                fix_value=" ".join(value.split()[:self.max_words]),
            )
        return PassResult()
```

See: `examples/01_function_based_validator.py`, `examples/02_class_based_validator.py`

#### Step 2: Implement Validation Logic

The `_validate` method receives:
- `value` -- the LLM output (or sub-value at a JSON path)
- `metadata` -- runtime context passed from `guard.validate(..., metadata={...})`

It must return:
- `PassResult()` for valid input (optionally with `value_override`)
- `FailResult(error_message=..., fix_value=..., error_spans=[...])` for invalid input

See: `src/validators/` for four different implementation patterns.

#### Step 3: Add Streaming Support

Override `_chunking_function` to control how streaming text is split before validation:

```python
def _chunking_function(self, chunk: str) -> list[str]:
    # Split on paragraph boundaries instead of sentences
    idx = chunk.find("\n\n")
    if idx == -1:
        return []  # Not enough text yet
    return [chunk[:idx], chunk[idx+2:]]
```

See: `src/validators/profanity_free_validator.py`, `examples/03_streaming_validator.py`

#### Step 4: Integrate with Guard

```python
from guardrails import Guard

guard = Guard()
guard.use(WordCountValidator(min_words=10, max_words=200, on_fail="fix"))
guard.use(SentimentValidator(target_sentiment="positive", on_fail="noop"))

result = guard.validate("Your text here")
# Or with an LLM:
result = guard(model="gpt-3.5-turbo", messages=[...])
```

See: `examples/04_guard_integration.py`

#### Step 5: Submit to Guardrails Hub

```bash
# Scaffold a Hub-compatible package
guardrails hub create-validator my_org/my_validator

# Submit to the Hub
guardrails hub submit
```

### Advanced Options

| Flag | Description |
|------|-------------|
| `--on-fail noop` | Log failures but don't modify output |
| `--on-fail fix` | Apply `fix_value` from FailResult automatically |
| `--on-fail reask` | Re-prompt the LLM on validation failure |
| `--on-fail exception` | Raise an exception on failure (default) |
| `--on-fail filter` | Remove the invalid value from output |
| `--on-fail refrain` | Return empty output on failure |

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Creating a New Validator

```bash
# Generate a class-based validator scaffold
python scripts/create_validator_template.py --name my_check --data-type string

# Generate a function-based validator scaffold
python scripts/create_validator_template.py --name my_check --pattern function
```

### Code Style

This project follows standard Python conventions:
- Type hints on all function signatures
- Docstrings with Args/Returns sections
- `logging` module for runtime output (not `print`)

---

## References

- [Guardrails AI Repository](https://github.com/guardrails-ai/guardrails)
- [Guardrails Documentation](https://www.guardrailsai.com/docs)
- [Guardrails Hub](https://hub.guardrailsai.com) -- browse and install community validators
- [Validator Base Class](https://github.com/guardrails-ai/guardrails/blob/main/guardrails/validator_base.py) -- source for `Validator`, `register_validator`, `PassResult`, `FailResult`

---

## License

This project is provided as an educational reference for the Guardrails AI framework. See the [Guardrails repository](https://github.com/guardrails-ai/guardrails) for license details.
