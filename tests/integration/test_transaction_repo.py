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
