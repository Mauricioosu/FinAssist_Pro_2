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

    @classmethod
    def expense_categories(cls) -> list["TransactionCategory"]:
        """Return the supported expense categories."""

        return [
            category for category in cls if category not in (cls.INCOME, cls.GENERAL)
        ]


class GoalStatus(StrEnum):
    """Supported financial goal statuses."""

    IN_PROGRESS = "In progress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class Currency(StrEnum):
    """Supported currencies."""

    BRL = "BRL"
    USD = "USD"
    EUR = "EUR"


class Language(StrEnum):
    """Supported application languages."""

    PORTUGUESE = "pt-BR"
    ENGLISH = "en-US"
