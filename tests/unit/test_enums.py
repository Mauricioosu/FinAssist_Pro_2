from src.core.enums import GoalStatus, TransactionCategory


def test_expense_categories():
    """Return all supported expense categories."""

    categories = TransactionCategory.expense_categories()

    assert categories == [
        TransactionCategory.FOOD,
        TransactionCategory.TRANSPORTATION,
        TransactionCategory.HOUSING,
        TransactionCategory.ENTERTAINMENT,
        TransactionCategory.HEALTH,
        TransactionCategory.EDUCATION,
        TransactionCategory.SHOPPING,
        TransactionCategory.OTHER,
    ]


def test_expense_categories_exclude_income():
    """Exclude income from expense categories."""

    categories = TransactionCategory.expense_categories()

    assert TransactionCategory.INCOME not in categories


def test_expense_categories_exclude_general():
    """Exclude the fallback category from expense categories."""

    categories = TransactionCategory.expense_categories()

    assert TransactionCategory.GENERAL not in categories


def test_goal_status_values():
    """Preserve standardized financial goal statuses."""

    assert GoalStatus.IN_PROGRESS.value == "In progress"
    assert GoalStatus.COMPLETED.value == "Completed"
    assert GoalStatus.CANCELLED.value == "Cancelled"
