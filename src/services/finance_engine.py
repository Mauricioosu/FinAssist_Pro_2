from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.money import MonetaryInput, normalize_amount
from src.repositories.goal_repo import GoalRepository
from src.repositories.transaction_repo import TransactionRepository


class FinanceEngine:
    def __init__(self, session: AsyncSession):
        self.transaction_repo = TransactionRepository(session)
        self.goal_repo = GoalRepository(session)

    async def add_new_transaction(
        self,
        description: str,
        amount: MonetaryInput,
        category: str,
    ) -> Decimal:
        """Register a transaction and return the updated balance."""

        normalized_amount = normalize_amount(amount)

        await self.transaction_repo.create(
            description,
            normalized_amount,
            category,
        )

        return await self.transaction_repo.get_balance()

    async def generate_dashboard_context(self) -> str:
        """
        Generate a financial summary containing the balance,
        income, expenses, recent transactions, and active goals.
        """

        # Retrieve financial data
        balance = await self.transaction_repo.get_balance()
        income, expenses = await self.transaction_repo.get_totals()
        recent_tx = await self.transaction_repo.get_recent(limit=15)
        goals = await self.goal_repo.get_active_goals()

        # Build the financial summary
        text_lines = []

        text_lines.append("📊 **FINANCIAL DASHBOARD**")
        text_lines.append(f"💰 CURRENT BALANCE:   R$ {balance:.2f}")
        text_lines.append(f"📈 TOTAL INCOME:   R$ {income:.2f}")
        text_lines.append(f"📉 TOTAL EXPENSES:   R$ {expenses:.2f}")

        text_lines.append("\n📝 **RECENT TRANSACTIONS:**")

        if not recent_tx:
            text_lines.append("- No recent transactions.")

        for tx in recent_tx:
            sign = "+" if tx.amount >= 0 else ""
            formatted_date = tx.created_at.strftime("%d/%m")

            text_lines.append(
                f"- {formatted_date}: {tx.description} "
                f"({sign}R$ {tx.amount:.2f}) [{tx.category}]"
            )

        text_lines.append("\n🎯 **ACTIVE GOALS:**")

        if not goals:
            text_lines.append("- No goals defined.")

        for goal in goals:
            if goal.target_amount > 0:
                progress = (goal.current_amount / goal.target_amount) * Decimal(100)
            else:
                progress = Decimal("0.00")

            text_lines.append(
                f"- {goal.description}: "
                f"R$ {goal.current_amount:.2f} of "
                f"R$ {goal.target_amount:.2f} "
                f"({progress:.1f}%)"
            )

        return "\n".join(text_lines)
