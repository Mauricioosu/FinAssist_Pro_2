from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.ai.controller import AIController
from src.ai.protocols import AIProvider
from src.repositories.goal_repo import GoalRepository
from src.repositories.transaction_repo import TransactionRepository
from src.services.finance_engine import FinanceEngine


@pytest.fixture
def mock_provider():
    """Provide a simulated AI provider."""

    provider = MagicMock(spec=AIProvider)
    provider.generate = AsyncMock(return_value="Hello! How can I help you?")

    return provider


@pytest.fixture
def mock_engine():
    """Provide a simulated financial engine."""

    engine = MagicMock(spec=FinanceEngine)

    engine.generate_dashboard_context = AsyncMock(
        return_value="Current balance: R$ 1000.00"
    )

    engine.add_new_transaction = AsyncMock(return_value=Decimal("950.00"))

    engine.goal_repo = MagicMock(spec=GoalRepository)

    engine.transaction_repo = MagicMock(spec=TransactionRepository)

    return engine


@pytest.fixture
def controller(mock_provider, mock_engine):
    """Provide an isolated AI controller."""

    return AIController(
        provider=mock_provider,
        engine=mock_engine,
    )
