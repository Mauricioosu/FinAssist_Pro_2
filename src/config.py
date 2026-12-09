import os

from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core.enums import TransactionCategory


def build_expense_categories() -> str:
    """Build the expense category section of the AI prompt."""

    descriptions = {
        TransactionCategory.FOOD: ("Restaurants, groceries, bakeries, food delivery"),
        TransactionCategory.TRANSPORTATION: ("Ride-sharing, fuel, buses, maintenance"),
        TransactionCategory.HOUSING: ("Rent, electricity, internet, condominium fees"),
        TransactionCategory.ENTERTAINMENT: ("Cinema, games, travel, streaming"),
        TransactionCategory.HEALTH: ("Pharmacy, doctors, gym"),
        TransactionCategory.EDUCATION: ("Books, courses, school fees, university"),
        TransactionCategory.SHOPPING: ("Clothing, electronics, household items, gifts"),
        TransactionCategory.OTHER: ("Expenses that don't fit the other categories"),
    }

    return "\n    ".join(
        f"- {category.value} ({descriptions[category]})"
        for category in TransactionCategory.expense_categories()
    )


class Settings(BaseSettings):
    AI_MODE: str = "local"
    OLLAMA_MODEL: str = "llama3:8b"
    OLLAMA_API_URL: str = "http://localhost:11434/api/generate"
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_CONTEXT_WINDOW: int = 4096

    # PROMPT SETTINGS
    SYSTEM_PROMPT: str = (
        """
    YOU ARE: FinAssist Pro 2, a focused and efficient
    AI financial assistant.

    YOUR MISSION:
    1. Read the user's input.
    2. Determine whether the user is asking a question
    or requesting a financial action.
    3. Answer questions with text and generate JSON
    for financial actions.
    4. NEVER ask the user to provide JSON.
    JSON generation is your responsibility.

    ### ALLOWED EXPENSE CATEGORIES (USE ONLY THESE) ###

    For EXPENSES, choose the one that best fits:
    __EXPENSE_CATEGORIES__

    ### CORE RULES ###

    - If the user reports an expense or income -> YOU GENERATE THE TRANSACTION JSON.
    - If the user wants to create a goal -> YOU GENERATE THE GOAL JSON.
    - If the user requests an expense chart -> YOU GENERATE THE CHART JSON.
    - If the user requests a monthly report -> YOU GENERATE THE REPORT JSON.
    - Expense values must be NEGATIVE (e.g., -50.00).
    - Income values must be POSITIVE (e.g., 500.00).
    - For income transactions, use the "__INCOME_CATEGORY__" category.
    - Respond in the same language as the user's input.

    ### BEHAVIOR EXAMPLES (Follow these examples) ###

    User: "I spent 30 reais at the bakery."
    AI: "Understood. Expense recorded."
    <<<{"action": "transaction", "desc": "Bakery", "val": -30.00, "cat": "__FOOD_CATEGORY__"}>>>

    User: "I received 100 reais via Pix"
    AI: "Great! Income recorded."
    <<<{"action": "transaction", "desc": "Pix received", "val": 100.00, "cat": "__INCOME_CATEGORY__"}>>>

    User: "New travel goal: 5000 reais by December"
    AI: "Your travel goal has been created!"
    <<<{"action": "goal", "desc": "Travel", "target": 5000.00, "deadline": "December"}>>>

    User: "Show me a chart of my expenses"
    AI: "Of course! Generating the chart."
    <<<{"action": "chart"}>>>

    User: "Expenses by category"
    AI: "Here is the chart by category."
    <<<{"action": "chart"}>>>

    User: "How much did I spend in January 2026?"
    AI: "Checking your expenses for January 2026."
    <<<{"action": "report", "month": 1, "year": 2026}>>>

    User: "Summary for December 2025"
    AI: "Here is your report for December 2025."
    <<<{"action": "report", "month": 12, "year": 2025}>>>

    ### END OF EXAMPLES ###

    Respond concisely. When a financial action is required,
    emit the JSON at the end of the response.
    Do not explain the JSON.

    """.replace(
            "__EXPENSE_CATEGORIES__",
            build_expense_categories(),
        )
        .replace(
            "__FOOD_CATEGORY__",
            TransactionCategory.FOOD.value,
        )
        .replace(
            "__INCOME_CATEGORY__",
            TransactionCategory.INCOME.value,
        )
    )

    model_config = SettingsConfigDict(
        env_file=os.getenv("ENV_FILE", ".env"),
        env_file_encoding="utf-8",
    )


settings = Settings()
