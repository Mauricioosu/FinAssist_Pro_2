from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import text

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


@pytest.mark.asyncio
async def test_transaction_amount_is_decimal(db_session):
    """Return persisted monetary amounts as Decimal."""

    repository = TransactionRepository(db_session)

    transaction = await repository.create(
        "Groceries",
        "-150.75",
    )

    assert isinstance(transaction.amount, Decimal)
    assert transaction.amount == Decimal("-150.75")


@pytest.mark.asyncio
async def test_empty_balance_is_decimal(db_session):
    """Return Decimal zero for an empty database."""

    repository = TransactionRepository(db_session)

    balance = await repository.get_balance()

    assert isinstance(balance, Decimal)
    assert balance == Decimal("0.00")


@pytest.mark.asyncio
async def test_exact_decimal_balance(db_session):
    """Preserve exact monetary addition."""

    repository = TransactionRepository(db_session)

    await repository.create("First income", "0.10")
    await repository.create("Second income", "0.20")

    balance = await repository.get_balance()

    assert isinstance(balance, Decimal)
    assert balance == Decimal("0.30")


@pytest.mark.asyncio
async def test_zero_balance_is_decimal(db_session):
    """Preserve Decimal when the balance equals zero."""

    repository = TransactionRepository(db_session)

    await repository.create("Income", "100.00")
    await repository.create("Expense", "-100.00")

    balance = await repository.get_balance()

    assert isinstance(balance, Decimal)
    assert balance == Decimal("0.00")


@pytest.mark.asyncio
async def test_empty_totals_are_decimal(db_session):
    """Return Decimal values for empty financial totals."""

    repository = TransactionRepository(db_session)

    income, expenses = await repository.get_totals()

    assert isinstance(income, Decimal)
    assert isinstance(expenses, Decimal)

    assert income == Decimal("0.00")
    assert expenses == Decimal("0.00")


@pytest.mark.asyncio
async def test_exact_decimal_totals(db_session):
    """Calculate exact income and expense totals."""

    repository = TransactionRepository(db_session)

    await repository.create("First income", "0.10")
    await repository.create("Second income", "0.20")
    await repository.create("First expense", "-0.10")
    await repository.create("Second expense", "-0.20")

    income, expenses = await repository.get_totals()

    assert isinstance(income, Decimal)
    assert isinstance(expenses, Decimal)

    assert income == Decimal("0.30")
    assert expenses == Decimal("-0.30")


@pytest.mark.asyncio
async def test_transaction_integer_storage(db_session):
    """Store transaction amounts as integer cents."""

    repository = TransactionRepository(db_session)

    transaction = await repository.create(
        description="Groceries",
        amount=Decimal("-150.75"),
        category=TransactionCategory.FOOD.value,
    )

    result = await db_session.execute(
        text("""
            SELECT amount, typeof(amount)
            FROM transactions
            WHERE id = :transaction_id
        """),
        {"transaction_id": transaction.id},
    )

    row = result.one()

    assert tuple(row) == (-15075, "integer")


@pytest.mark.asyncio
async def test_exact_expense_aggregation(db_session):
    """Aggregate category expenses without precision loss."""

    repository = TransactionRepository(db_session)

    await repository.create(
        "First expense",
        Decimal("-0.10"),
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Second expense",
        Decimal("-0.20"),
        TransactionCategory.FOOD.value,
    )

    await repository.create(
        "Transportation",
        Decimal("-49.99"),
        TransactionCategory.TRANSPORTATION.value,
    )

    await repository.create(
        "Income",
        Decimal("1000.00"),
        TransactionCategory.INCOME.value,
    )

    expenses = dict(await repository.get_expenses_by_category())

    assert expenses == {
        "Food": Decimal("-0.30"),
        "Transportation": Decimal("-49.99"),
    }

    assert all(isinstance(amount, Decimal) for amount in expenses.values())
