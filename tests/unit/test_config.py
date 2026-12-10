import json
import re

from src.config import Settings, build_expense_categories
from src.core.enums import TransactionCategory


def test_build_expense_categories():
    """Include every supported expense category."""

    result = build_expense_categories()

    for category in TransactionCategory.expense_categories():
        assert f"- {category.value} (" in result


def test_generated_expense_categories_exclude_income_and_general():
    """Exclude non-expense categories from the generated list."""

    result = build_expense_categories()

    assert "- Income (" not in result
    assert "- General (" not in result


def test_system_prompt_has_no_unresolved_placeholders():
    """Replace all category placeholders."""

    prompt = Settings.model_fields["SYSTEM_PROMPT"].default

    assert "__EXPENSE_CATEGORIES__" not in prompt
    assert "__FOOD_CATEGORY__" not in prompt
    assert "__INCOME_CATEGORY__" not in prompt


def test_system_prompt_contains_expense_categories():
    """Include the generated categories in the system prompt."""

    prompt = Settings.model_fields["SYSTEM_PROMPT"].default

    assert build_expense_categories() in prompt


def test_system_prompt_json_examples_are_valid():
    """Ensure all structured action examples contain valid JSON."""

    prompt = Settings.model_fields["SYSTEM_PROMPT"].default

    examples = re.findall(
        r"<<<(.*?)>>>",
        prompt,
        re.DOTALL,
    )

    assert len(examples) == 7

    for example in examples:
        payload = json.loads(example)

        assert isinstance(payload, dict)
        assert "action" in payload


def test_system_prompt_transaction_categories_are_valid():
    """Ensure transaction examples use supported categories."""

    prompt = Settings.model_fields["SYSTEM_PROMPT"].default

    examples = re.findall(
        r"<<<(.*?)>>>",
        prompt,
        re.DOTALL,
    )

    transactions = []

    for example in examples:
        payload = json.loads(example)

        if payload["action"] == "transaction":
            transactions.append(payload)

            category = TransactionCategory(payload["cat"])

            if payload["val"] > 0:
                assert category == TransactionCategory.INCOME
            else:
                assert category in (TransactionCategory.expense_categories())

    assert len(transactions) == 2
