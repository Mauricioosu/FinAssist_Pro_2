from datetime import datetime

import pytest

from src.core.enums import TransactionCategory
from src.repositories.transaction_repo import TransactionRepository


@pytest.mark.asyncio
async def test_create_transaction(db_session):
    """Create and persist a financial transaction."""

    repository = TransactionRepository(db_session)

    transaction = await repository.create(
        description="Groceries",
        amount=-150.0,
        category=TransactionCategory.FOOD.value,
    )

    assert transaction.id is not None
    assert transaction.description == "Groceries"
    assert transaction.amount == -150.0
    assert transaction.category == "Food"

    db_session.expunge_all()

    transactions = await repository.get_recent()

    assert len(transactions) == 1
    assert transactions[0].description == "Groceries"
    assert transactions[0].amount == -150.0
    assert transactions[0].category == "Food"


@pytest.mark.asyncio
async def test_create_transaction_default_category(db_session):
    """Use General when no category is provided."""

    repository = TransactionRepository(db_session)

    transaction = await repository.create(
        description="Uncategorized transaction",
        amount=-50.0,
    )

    assert transaction.category == "General"


@pytest.mark.asyncio
async def test_get_empty_balance(db_session):
    """Return zero when no transactions exist."""

    repository = TransactionRepository(db_session)

    balance = await repository.get_balance()

    assert balance == 0.0


@pytest.mark.asyncio
async def test_get_balance(db_session):
    """Calculate the balance from income and expenses."""

    repository = TransactionRepository(db_session)

    await repository.create(
        "Salary",
        3000.0,
        TransactionCategory.INCOME.value,
    )

    await repository.create(
        "Groceries",
        -150.0,
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Rent",
        -1000.0,
        TransactionCategory.HOUSING.value,
    )

    balance = await repository.get_balance()

    assert balance == 1850.0


@pytest.mark.asyncio
async def test_get_totals(db_session):
    """Calculate income and expense totals separately."""

    repository = TransactionRepository(db_session)

    await repository.create(
        "Salary",
        3000.0,
        TransactionCategory.INCOME.value,
    )

    await repository.create(
        "Groceries",
        -150.0,
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Rent",
        -1000.0,
        TransactionCategory.HOUSING.value,
    )

    income, expenses = await repository.get_totals()

    assert income == 3000.0
    assert expenses == -1150.0


@pytest.mark.asyncio
async def test_get_recent_transactions(db_session):
    """Return recent transactions in descending ID order."""

    repository = TransactionRepository(db_session)

    await repository.create("First", -10.0)
    await repository.create("Second", -20.0)
    await repository.create("Third", -30.0)

    transactions = await repository.get_recent(limit=2)

    assert len(transactions) == 2

    assert [transaction.description for transaction in transactions] == [
        "Third",
        "Second",
    ]


@pytest.mark.asyncio
async def test_get_expenses_by_category(db_session):
    """Group expenses by category and exclude income."""

    repository = TransactionRepository(db_session)

    await repository.create(
        "Groceries",
        -150.0,
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Restaurant",
        -50.0,
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Fuel",
        -100.0,
        TransactionCategory.TRANSPORTATION.value,
    )

    await repository.create(
        "Salary",
        3000.0,
        TransactionCategory.INCOME.value,
    )

    expenses = await repository.get_expenses_by_category()

    assert dict(expenses) == {
        "Food": -200.0,
        "Transportation": -100.0,
    }


@pytest.mark.asyncio
async def test_get_monthly_transactions(db_session):
    """Filter transactions by month and year."""

    repository = TransactionRepository(db_session)

    first = await repository.create(
        "January expense",
        -100.0,
        TransactionCategory.FOOD.value,
    )

    second = await repository.create(
        "January income",
        1000.0,
        TransactionCategory.INCOME.value,
    )

    third = await repository.create(
        "February expense",
        -200.0,
        TransactionCategory.HOUSING.value,
    )

    fourth = await repository.create(
        "Previous year expense",
        -50.0,
        TransactionCategory.FOOD.value,
    )

    first.created_at = datetime(2026, 1, 20)
    second.created_at = datetime(2026, 1, 5)
    third.created_at = datetime(2026, 2, 10)
    fourth.created_at = datetime(2025, 1, 15)

    await db_session.commit()

    transactions = await repository.get_monthly_transactions(
        month=1,
        year=2026,
    )

    assert len(transactions) == 2

    assert [transaction.description for transaction in transactions] == [
        "January income",
        "January expense",
    ]
