import json
import logging
import re
from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.protocols import AIProvider
from src.ai.provider import OllamaProvider
from src.config import settings
from src.core.enums import TransactionCategory
from src.core.money import normalize_amount
from src.schemas.ai_response import AIResponse, ChartData
from src.services.finance_engine import FinanceEngine

logger = logging.getLogger(__name__)


class AIController:
    """Coordinate AI responses and financial operations."""

    def __init__(
        self,
        session: AsyncSession | None = None,
        *,
        provider: AIProvider | None = None,
        engine: FinanceEngine | None = None,
    ) -> None:
        if engine is None:
            if session is None:
                raise ValueError("A database session or finance engine is required.")

            engine = FinanceEngine(session)

        self.engine = engine
        self.provider = provider if provider is not None else OllamaProvider()
        self.system_prompt = settings.SYSTEM_PROMPT

    async def process_query(self, user_query: str) -> AIResponse:
        """Process a user query and return a structured response."""

        financial_context = await self.engine.generate_dashboard_context()

        full_prompt = (
            f"{self.system_prompt}\n\n"
            f"### CURRENT FINANCIAL CONTEXT ###\n"
            f"{financial_context}"
        )

        raw_response = await self.provider.generate(
            full_prompt,
            user_query,
        )

        return await self._handle_actions(raw_response)

    async def warm_up(self) -> None:
        """Preload the local AI model into memory."""

        if settings.AI_MODE == "local":
            await self.provider.generate(
                "Respond only with 'ok'.",
                "Hi",
            )

    async def _handle_actions(self, response_text: str) -> AIResponse:
        """Parse and dispatch structured financial actions."""

        match = re.search(
            r"<<<(.*?)>>>",
            response_text,
            re.DOTALL,
        )

        if not match:
            return AIResponse(text=response_text)

        clean_text = response_text.replace(
            match.group(0),
            "",
        ).strip()

        try:
            data = json.loads(
                match.group(1),
                parse_float=Decimal,
            )

            if not isinstance(data, dict):
                raise TypeError("Invalid action payload.")

            action = data.get("action")

            match action:
                case "transaction":
                    return await self._handle_transaction(data, clean_text)

                case "goal":
                    return await self._handle_goal(data, clean_text)

                case "chart":
                    return await self._handle_chart(clean_text)

                case "report":
                    return await self._handle_report(data, clean_text)

                case _:
                    logger.warning("Unrecognized financial action.")
                    return AIResponse(text="⚠️ Unrecognized financial action.")

        except (ValueError, TypeError, KeyError, OverflowError):
            logger.warning("Invalid financial action payload.")

            return AIResponse(text="⚠️ Could not interpret the financial action.")

        except SQLAlchemyError:
            logger.error("Financial database operation failed.")

            return AIResponse(text="⚠️ Could not complete the financial operation.")

    @staticmethod
    def _validate_amount(value: object) -> Decimal:
        """Validate and normalize a monetary amount."""

        if isinstance(value, bool):
            raise TypeError("Boolean amounts are not supported.")

        if not isinstance(value, (Decimal, str, int, float)):
            raise TypeError("Unsupported monetary amount type.")

        return normalize_amount(value)

    @staticmethod
    def _validate_description(value: object) -> str:
        """Validate a financial description."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError("Description must not be empty.")

        return value.strip()

    @staticmethod
    def _validate_category(value: object) -> str:
        """Validate a financial transaction category."""

        if not isinstance(value, str):
            raise TypeError("Category must be a string.")

        return TransactionCategory(value.strip()).value

    async def _handle_transaction(
        self,
        data: dict,
        text: str,
    ) -> AIResponse:
        """Register a financial transaction."""

        description = self._validate_description(data.get("desc"))
        amount = self._validate_amount(data.get("val"))
        category = self._validate_category(
            data.get("cat", TransactionCategory.GENERAL.value)
        )

        if amount == 0:
            raise ValueError("Transaction amount must not be zero.")

        new_balance = await self.engine.add_new_transaction(
            description=description,
            amount=amount,
            category=category,
        )

        return AIResponse(
            text=(
                f"{text}\n\n✅ *Transaction saved! New Balance: R$ {new_balance:.2f}*"
            )
        )

    async def _handle_goal(
        self,
        data: dict,
        text: str,
    ) -> AIResponse:
        """Create a financial goal."""

        description = self._validate_description(data.get("desc"))
        target_amount = self._validate_amount(data.get("target"))
        deadline = data.get("deadline")

        if target_amount <= 0:
            raise ValueError("Goal amount must be positive.")

        if deadline is not None and not isinstance(deadline, str):
            raise ValueError("Invalid goal deadline.")

        await self.engine.goal_repo.create(
            description=description,
            target_amount=target_amount,
            deadline=deadline,
        )

        return AIResponse(text=f"{text}\n\n🎯 *Goal created successfully!*")

    async def _handle_chart(self, text: str) -> AIResponse:
        """Retrieve expense distribution data."""

        raw_data = await self.engine.transaction_repo.get_expenses_by_category()

        if not raw_data:
            return AIResponse(
                text=(f"{text}\n\n⚠️ *Could not find expenses to generate the chart.*")
            )

        chart = ChartData(
            title="Distribution of Expenses by Category",
            labels=[str(row[0]) for row in raw_data],
            values=[row[1].copy_abs() for row in raw_data],
        )

        return AIResponse(
            text=f"{text}\n\n📊 *Distribution of expenses by category.*",
            chart=chart,
        )

    async def _handle_report(
        self,
        data: dict,
        text: str,
    ) -> AIResponse:
        """Generate a monthly financial report."""

        month_value = data.get("month")
        year_value = data.get("year")

        if month_value is None or year_value is None:
            raise ValueError("Month and year are required.")

        month = int(month_value)
        year = int(year_value)

        if not 1 <= month <= 12:
            raise ValueError("Invalid month.")

        if not 1 <= year <= 9999:
            raise ValueError("Invalid year.")

        transactions = await self.engine.transaction_repo.get_monthly_transactions(
            month, year
        )

        if not transactions:
            return AIResponse(
                text=(f"{text}\n\n⚠️ *Could not find transactions for {month}/{year}.*")
            )

        income = sum(
            (t.amount for t in transactions if t.amount > 0),
            Decimal("0.00"),
        )

        expenses = sum(
            (t.amount for t in transactions if t.amount < 0),
            Decimal("0.00"),
        )

        balance = income + expenses

        report = [
            f"📅 **Report of {month}/{year}**\n",
            f"🟢 Income: R$ {income:.2f}",
            f"🔴 Expenses: R$ {expenses:.2f}",
            f"💰 Balance: R$ {balance:.2f}\n",
            "**Details:**",
        ]

        for transaction in transactions:
            sign = "+" if transaction.amount >= 0 else ""
            date = transaction.created_at.strftime("%d/%m")

            report.append(
                f"- {date}: {transaction.description} "
                f"({sign}R$ {transaction.amount:.2f})"
            )

        return AIResponse(text=f"{text}\n\n" + "\n".join(report))
