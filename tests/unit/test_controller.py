from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import SQLAlchemyError

from src.ai.controller import AIController
from src.schemas.ai_response import AIResponse


@pytest.mark.asyncio
async def test_process_simple_query(
    controller,
    mock_provider,
    mock_engine,
):
    """Return a plain AI response without financial actions."""

    mock_provider.generate.return_value = "Olá!"

    result = await controller.process_query("Oi")

    assert isinstance(result, AIResponse)
    assert result.text == "Olá!"
    assert result.chart is None

    mock_engine.generate_dashboard_context.assert_awaited_once()
    mock_provider.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_financial_context_is_sent_to_provider(
    controller,
    mock_provider,
):
    """Include financial context in the AI prompt."""

    await controller.process_query("Qual é meu saldo?")

    system_prompt, user_query = mock_provider.generate.await_args.args

    assert "Current balance: R$ 1000.00" in system_prompt
    assert user_query == "Qual é meu saldo?"


@pytest.mark.asyncio
async def test_register_expense(
    controller,
    mock_provider,
    mock_engine,
):
    """Register a valid expense."""

    mock_provider.generate.return_value = (
        "Despesa registrada. "
        '<<<{"action": "transaction", '
        '"desc": "Pizza", '
        '"val": -50, '
        '"cat": "Food"}>>>'
    )

    result = await controller.process_query("Gastei 50 em pizza")

    mock_engine.add_new_transaction.assert_awaited_once_with(
        description="Pizza",
        amount=-50.0,
        category="Food",
    )

    assert "Transaction saved" in result.text
    assert "950.00" in result.text
    assert "<<<" not in result.text


@pytest.mark.asyncio
async def test_register_income(
    controller,
    mock_provider,
    mock_engine,
):
    """Register a valid income transaction."""

    mock_provider.generate.return_value = (
        '<<<{"action": "transaction", '
        '"desc": "Salário", '
        '"val": 3000, '
        '"cat": "Income"}>>>'
    )

    mock_engine.add_new_transaction.return_value = 4000.0

    result = await controller.process_query("Recebi 3000 de salário")

    mock_engine.add_new_transaction.assert_awaited_once_with(
        description="Salário",
        amount=3000.0,
        category="Income",
    )

    assert "4000.00" in result.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid_amount",
    ["true", "0", "null", '"abc"', '"NaN"', '"Infinity"'],
)
async def test_reject_invalid_transaction_amount(
    controller,
    mock_provider,
    mock_engine,
    invalid_amount,
):
    """Reject invalid amounts without modifying financial data."""

    mock_provider.generate.return_value = (
        '<<<{"action": "transaction", '
        '"desc": "Invalid transaction", '
        f'"val": {invalid_amount}'
        "}>>>"
    )

    result = await controller.process_query("Registrar transação inválida")

    assert "Could not interpret" in result.text

    mock_engine.add_new_transaction.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_financial_goal(
    controller,
    mock_provider,
    mock_engine,
):
    """Create a valid financial goal."""

    mock_provider.generate.return_value = (
        '<<<{"action": "goal", '
        '"desc": "Viagem", '
        '"target": 5000, '
        '"deadline": "2027-12-31"}>>>'
    )

    result = await controller.process_query("Quero economizar 5000 para viajar")

    mock_engine.goal_repo.create.assert_awaited_once_with(
        description="Viagem",
        target_amount=5000.0,
        deadline="2027-12-31",
    )

    assert "Goal created successfully" in result.text


@pytest.mark.asyncio
async def test_generate_expense_chart(
    controller,
    mock_provider,
    mock_engine,
):
    """Return structured expense chart data."""

    mock_provider.generate.return_value = '<<<{"action": "chart"}>>>'

    mock_engine.transaction_repo.get_expenses_by_category.return_value = [
        ("Alimentação", -150.0),
        ("Transporte", -80.0),
    ]

    result = await controller.process_query("Mostre meus gastos")

    assert result.chart is not None

    assert result.chart.labels == [
        "Alimentação",
        "Transporte",
    ]

    assert result.chart.values == [150.0, 80.0]


@pytest.mark.asyncio
async def test_chart_without_expenses(
    controller,
    mock_provider,
    mock_engine,
):
    """Handle an empty expense dataset."""

    mock_provider.generate.return_value = '<<<{"action": "chart"}>>>'

    mock_engine.transaction_repo.get_expenses_by_category.return_value = []

    result = await controller.process_query("Mostre meus gastos")

    assert result.chart is None
    assert "Could not find expenses" in result.text


@pytest.mark.asyncio
async def test_unsupported_action(
    controller,
    mock_provider,
):
    """Reject Unrecognized financial actions."""

    mock_provider.generate.return_value = '<<<{"action": "unknown"}>>>'

    result = await controller.process_query("Execute uma ação desconhecida")

    assert "Unrecognized financial action" in result.text


@pytest.mark.asyncio
async def test_invalid_report_month(
    controller,
    mock_provider,
    mock_engine,
):
    """Reject reports with an invalid month."""

    mock_provider.generate.return_value = (
        '<<<{"action": "report", "month": 13, "year": 2026}>>>'
    )

    result = await controller.process_query("Gere um relatório")

    assert "Could not interpret" in result.text

    mock_engine.transaction_repo.get_monthly_transactions.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_target", [0, -5000])
async def test_invalid_goal_amount(
    controller,
    mock_provider,
    mock_engine,
    invalid_target,
):
    """Reject non-positive financial goals."""

    mock_provider.generate.return_value = (
        f'<<<{{"action": "goal", "desc": "Viagem", "target": {invalid_target}}}>>>'
    )

    result = await controller.process_query("Criar meta inválida")

    assert "Could not interpret" in result.text

    mock_engine.goal_repo.create.assert_not_awaited()


@pytest.mark.asyncio
async def test_generate_monthly_report(
    controller,
    mock_provider,
    mock_engine,
):
    """Generate a monthly report with correct totals."""

    mock_provider.generate.return_value = (
        '<<<{"action": "report", "month": 12, "year": 2026}>>>'
    )

    transactions = [
        SimpleNamespace(
            description="Salário",
            amount=3000.0,
            created_at=datetime(2026, 12, 1),
        ),
        SimpleNamespace(
            description="Aluguel",
            amount=-700.0,
            created_at=datetime(2026, 12, 5),
        ),
        SimpleNamespace(
            description="Alimentação",
            amount=-150.0,
            created_at=datetime(2026, 12, 10),
        ),
    ]

    mock_engine.transaction_repo.get_monthly_transactions.return_value = transactions

    result = await controller.process_query("Gere meu relatório mensal")

    assert "Report of 12/2026" in result.text
    assert "Income: R$ 3000.00" in result.text
    assert "Expenses: R$ -850.00" in result.text
    assert "Balance: R$ 2150.00" in result.text

    assert "Salário" in result.text
    assert "Aluguel" in result.text
    assert "Alimentação" in result.text

    mock_engine.transaction_repo.get_monthly_transactions.assert_awaited_once_with(
        12,
        2026,
    )


@pytest.mark.asyncio
async def test_monthly_report_without_transactions(
    controller,
    mock_provider,
    mock_engine,
):
    """Handle a month without financial transactions."""

    mock_provider.generate.return_value = (
        '<<<{"action": "report", "month": 12, "year": 2026}>>>'
    )

    mock_engine.transaction_repo.get_monthly_transactions.return_value = []

    result = await controller.process_query("Gere meu relatório mensal")

    assert "Could not find transactions" in result.text
    assert "12/2026" in result.text


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_year", [0, 10000])
async def test_invalid_report_year(
    controller,
    mock_provider,
    mock_engine,
    invalid_year,
):
    """Reject reports with an invalid year."""

    mock_provider.generate.return_value = (
        f'<<<{{"action": "report", "month": 12, "year": {invalid_year}}}>>>'
    )

    result = await controller.process_query("Gere um relatório")

    assert "Could not interpret" in result.text

    mock_engine.transaction_repo.get_monthly_transactions.assert_not_awaited()


@pytest.mark.asyncio
async def test_invalid_goal_deadline(
    controller,
    mock_provider,
    mock_engine,
):
    """Reject deadlines with an invalid data type."""

    mock_provider.generate.return_value = (
        '<<<{"action": "goal", "desc": "Viagem", "target": 5000, "deadline": 12345}>>>'
    )

    result = await controller.process_query("Criar meta")

    assert "Could not interpret" in result.text

    mock_engine.goal_repo.create.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid_description",
    ['""', '"   "', "null", "123"],
)
async def test_invalid_transaction_description(
    controller,
    mock_provider,
    mock_engine,
    invalid_description,
):
    """Reject invalid transaction descriptions."""

    mock_provider.generate.return_value = (
        f'<<<{{"action": "transaction", "desc": {invalid_description}, "val": -50}}>>>'
    )

    result = await controller.process_query("Registrar despesa")

    assert "Could not interpret" in result.text

    mock_engine.add_new_transaction.assert_not_awaited()


@pytest.mark.asyncio
async def test_database_operation_failure(
    controller,
    mock_provider,
    mock_engine,
):
    """Handle database failures gracefully."""

    mock_provider.generate.return_value = (
        '<<<{"action": "transaction", "desc": "Pizza", "val": -50, "cat": "Food"}>>>'
    )

    mock_engine.add_new_transaction.side_effect = SQLAlchemyError(
        "Simulated database failure"
    )

    result = await controller.process_query("Gastei 50 em pizza")

    assert "Could not complete the financial operation" in result.text
    assert "Simulated database failure" not in result.text

    mock_engine.add_new_transaction.assert_awaited_once()


@pytest.mark.asyncio
async def test_invalid_action_payload(
    controller,
    mock_provider,
    mock_engine,
):
    """Reject action payloads that are not dictionaries."""

    mock_provider.generate.return_value = "<<<[1, 2, 3]>>>"

    result = await controller.process_query("Invalid action")

    assert "Could not interpret" in result.text

    mock_engine.add_new_transaction.assert_not_awaited()
    mock_engine.goal_repo.create.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("ai_mode", "should_generate"),
    [
        ("local", True),
        ("remote", False),
    ],
)
async def test_warm_up(
    controller,
    mock_provider,
    ai_mode,
    should_generate,
):
    """Warm up the model only in local mode."""

    with patch("src.ai.controller.settings") as mock_settings:
        mock_settings.AI_MODE = ai_mode

        await controller.warm_up()

    if should_generate:
        mock_provider.generate.assert_awaited_once_with(
            "Respond only with 'ok'.",
            "Hi",
        )
    else:
        mock_provider.generate.assert_not_awaited()


def test_controller_requires_dependencies():
    """Reject initialization without required dependencies."""

    with pytest.raises(ValueError):
        AIController()


def test_controller_with_database_session():
    """Create default dependencies from a database session."""

    session = MagicMock()

    with (
        patch("src.ai.controller.FinanceEngine") as engine_class,
        patch("src.ai.controller.OllamaProvider") as provider_class,
    ):
        controller = AIController(session)

        engine_class.assert_called_once_with(session)
        provider_class.assert_called_once_with()

        assert controller.engine is engine_class.return_value
        assert controller.provider is provider_class.return_value


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid_category",
    ['"Pizza"', '"Unknown"', '""', '"   "', "null", "123"],
)
async def test_reject_invalid_transaction_category(
    controller,
    mock_provider,
    mock_engine,
    invalid_category,
):
    """Reject unsupported transaction categories."""

    mock_provider.generate.return_value = (
        '<<<{"action": "transaction", '
        '"desc": "Test expense", '
        '"val": -50, '
        f'"cat": {invalid_category}'
        "}>>>"
    )

    result = await controller.process_query("Register an expense")

    assert "Could not interpret" in result.text

    mock_engine.add_new_transaction.assert_not_awaited()


@pytest.mark.asyncio
async def test_transaction_without_category(
    controller,
    mock_provider,
    mock_engine,
):
    """Use the default category when none is provided."""

    mock_provider.generate.return_value = (
        '<<<{"action": "transaction", "desc": "Test expense", "val": -50}>>>'
    )

    result = await controller.process_query("Register an expense")

    mock_engine.add_new_transaction.assert_awaited_once_with(
        description="Test expense",
        amount=-50.0,
        category="General",
    )

    assert "Transaction saved" in result.text
