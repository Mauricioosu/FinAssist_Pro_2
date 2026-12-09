from enum import StrEnum


class TransactionCategory(StrEnum):
    """Supported financial transaction categories."""

    FOOD = "Food"
    TRANSPORTATION = "Transportation"
    HOUSING = "Housing"
    ENTERTAINMENT = "Entertainment"
    HEALTH = "Health"
    EDUCATION = "Education"
    SHOPPING = "Shopping"
    OTHER = "Other"
    INCOME = "Income"
    GENERAL = "General"


class GoalStatus(StrEnum):
    """Supported financial goal statuses."""

    IN_PROGRESS = "In progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
