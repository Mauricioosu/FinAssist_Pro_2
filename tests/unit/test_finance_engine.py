from datetime import datetime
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

    engine.transaction_repo.get_balance.return_value = 0.0
    engine.transaction_repo.get_totals.return_value = (0.0, 0.0)
    engine.transaction_repo.get_recent.return_value = []
    engine.goal_repo.get_active_goals.return_value = []

    return engine


@pytest.mark.asyncio
async def test_add_new_transaction(finance_engine):
    """Register a transaction and return the updated balance."""

    finance_engine.transaction_repo.get_balance.return_value = 850.0

    balance = await finance_engine.add_new_transaction(
        description="Groceries",
        amount=-150.0,
        category=TransactionCategory.FOOD.value,
    )

    assert balance == 850.0

    finance_engine.transaction_repo.create.assert_awaited_once_with(
        "Groceries",
        -150.0,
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
            amount=3000.0,
            category=TransactionCategory.INCOME.value,
            created_at=datetime(2026, 1, 5),
        ),
        TransactionModel(
            description="Groceries",
            amount=-150.0,
            category=TransactionCategory.FOOD.value,
            created_at=datetime(2026, 1, 10),
        ),
    ]

    goals = [
        GoalModel(
            description="Emergency fund",
            target_amount=1000.0,
            current_amount=400.0,
        )
    ]

    finance_engine.transaction_repo.get_balance.return_value = 2850.0
    finance_engine.transaction_repo.get_totals.return_value = (
        3000.0,
        -150.0,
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
            target_amount=0.0,
            current_amount=100.0,
        )
    ]

    context = await finance_engine.generate_dashboard_context()

    assert "Invalid goal: R$ 100.00 of R$ 0.00 (0.0%)" in context
