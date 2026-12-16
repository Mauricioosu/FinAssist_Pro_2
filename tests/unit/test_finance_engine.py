from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import TransactionCategory
from src.models.goal import GoalModel
from src.models.transaction import TransactionModel
from src.repositories.goal_repo import GoalRepository
from src.repositories.transaction_repo import TransactionRepository
from src.services.finance_engine import FinanceEngine


@pytest.fixture
def finance_engine():
    """Provide a finance engine with mocked repositories."""

    session = MagicMock(spec=AsyncSession)
    engine = FinanceEngine(session)

    engine.transaction_repo = MagicMock(spec=TransactionRepository)
    engine.goal_repo = MagicMock(spec=GoalRepository)

    engine.transaction_repo.get_balance.return_value = Decimal("0.00")

    engine.transaction_repo.get_totals.return_value = (
        Decimal("0.00"),
        Decimal("0.00"),
    )
    engine.transaction_repo.get_recent.return_value = []
    engine.goal_repo.get_active_goals.return_value = []

    return engine


@pytest.mark.asyncio
async def test_add_new_transaction(finance_engine):
    """Register a transaction and return a Decimal balance."""

    finance_engine.transaction_repo.get_balance.return_value = Decimal("850.00")

    balance = await finance_engine.add_new_transaction(
        description="Groceries",
        amount=Decimal("-150.00"),
        category=TransactionCategory.FOOD.value,
    )

    assert isinstance(balance, Decimal)
    assert balance == Decimal("850.00")

    finance_engine.transaction_repo.create.assert_awaited_once_with(
        "Groceries",
        Decimal("-150.00"),
        TransactionCategory.FOOD.value,
    )

    finance_engine.transaction_repo.get_balance.assert_awaited_once()


@pytest.mark.asyncio
async def test_generate_empty_dashboard_context(finance_engine):
    """Generate a dashboard without transactions or goals."""

    context = await finance_engine.generate_dashboard_context()

    assert "CURRENT BALANCE:   R$ 0.00" in context
    assert "TOTAL INCOME:   R$ 0.00" in context
    assert "TOTAL EXPENSES:   R$ 0.00" in context
    assert "No recent transactions." in context
    assert "No goals defined." in context

    finance_engine.transaction_repo.get_recent.assert_awaited_once_with(limit=15)


@pytest.mark.asyncio
async def test_generate_dashboard_context(finance_engine):
    """Generate a dashboard with transactions and active goals."""

    transactions = [
        TransactionModel(
            description="Salary",
            amount=Decimal("3000.00"),
            category=TransactionCategory.INCOME.value,
            created_at=datetime(2026, 1, 5),
        ),
        TransactionModel(
            description="Groceries",
            amount=Decimal("-150.00"),
            category=TransactionCategory.FOOD.value,
            created_at=datetime(2026, 1, 10),
        ),
    ]

    goals = [
        GoalModel(
            description="Emergency fund",
            target_amount=Decimal("1000.00"),
            current_amount=Decimal("400.00"),
        )
    ]

    finance_engine.transaction_repo.get_balance.return_value = Decimal("2850.00")

    finance_engine.transaction_repo.get_totals.return_value = (
        Decimal("3000.00"),
        Decimal("-150.00"),
    )

    finance_engine.transaction_repo.get_recent.return_value = transactions

    finance_engine.goal_repo.get_active_goals.return_value = goals

    context = await finance_engine.generate_dashboard_context()

    assert "CURRENT BALANCE:   R$ 2850.00" in context
    assert "TOTAL INCOME:   R$ 3000.00" in context
    assert "TOTAL EXPENSES:   R$ -150.00" in context

    assert "05/01: Salary (+R$ 3000.00) [Income]" in context
    assert "10/01: Groceries (R$ -150.00) [Food]" in context

    assert "Emergency fund: R$ 400.00 of R$ 1000.00 (40.0%)" in context


@pytest.mark.asyncio
async def test_dashboard_goal_with_zero_target(finance_engine):
    """Avoid division by zero when a goal has no valid target."""

    finance_engine.goal_repo.get_active_goals.return_value = [
        GoalModel(
            description="Invalid goal",
            target_amount=Decimal("0.00"),
            current_amount=Decimal("100.00"),
        )
    ]

    context = await finance_engine.generate_dashboard_context()

    assert "Invalid goal: R$ 100.00 of R$ 0.00 (0.0%)" in context


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("10.125", Decimal("10.13")),
        (10.125, Decimal("10.13")),
        (10, Decimal("10.00")),
        (Decimal("10.125"), Decimal("10.13")),
    ],
)
async def test_normalize_transaction_amount(
    finance_engine,
    amount,
    expected,
):
    """Normalize monetary inputs before persistence."""

    await finance_engine.add_new_transaction(
        description="Test transaction",
        amount=amount,
        category=TransactionCategory.GENERAL.value,
    )

    finance_engine.transaction_repo.create.assert_awaited_once_with(
        "Test transaction",
        expected,
        TransactionCategory.GENERAL.value,
    )

    args = finance_engine.transaction_repo.create.await_args.args

    assert isinstance(args[1], Decimal)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "amount",
    [True, "invalid", "NaN", "Infinity"],
)
async def test_reject_invalid_transaction_amount(
    finance_engine,
    amount,
):
    """Reject invalid amounts before database operations."""

    with pytest.raises(ValueError):
        await finance_engine.add_new_transaction(
            description="Invalid transaction",
            amount=amount,
            category=TransactionCategory.GENERAL.value,
        )

    finance_engine.transaction_repo.create.assert_not_awaited()
    finance_engine.transaction_repo.get_balance.assert_not_awaited()


@pytest.mark.asyncio
async def test_decimal_goal_progress(finance_engine):
    """Calculate goal progress using decimal values."""

    finance_engine.goal_repo.get_active_goals.return_value = [
        GoalModel(
            description="Savings",
            target_amount=Decimal("0.30"),
            current_amount=Decimal("0.10"),
        )
    ]

    context = await finance_engine.generate_dashboard_context()

    assert "Savings: R$ 0.10 of R$ 0.30 (33.3%)" in context
