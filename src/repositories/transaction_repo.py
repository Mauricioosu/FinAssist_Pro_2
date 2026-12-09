from sqlalchemy import extract, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.core.enums import TransactionCategory
from src.models.transaction import TransactionModel


class TransactionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        description: str,
        amount: float,
        category: str = TransactionCategory.GENERAL.value,
    ) -> TransactionModel:
        """Create a new transaction and save it to the database."""
        transaction = TransactionModel(
            description=description, amount=amount, category=category
        )
        self.db.add(transaction)
        await self.db.commit()
        await self.db.refresh(transaction)
        return transaction

    async def get_recent(self, limit: int = 15):
        """Retrieve recent transactions for the AI context."""
        query = (
            select(TransactionModel).order_by(TransactionModel.id.desc()).limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_balance(self) -> float:
        """Calculate the total balance by summing all transaction amounts."""
        query = select(func.sum(TransactionModel.amount))
        result = await self.db.execute(query)
        balance = result.scalar()
        return balance if balance else 0.0

    async def get_totals(self):
        """Return total income and expenses for the dashboard summary."""
        # Sum gains (> 0)
        query_in = select(func.sum(TransactionModel.amount)).where(
            TransactionModel.amount > 0
        )
        result_in = await self.db.execute(query_in)
        income = result_in.scalar() or 0.0

        # Sum expenses (< 0)
        query_out = select(func.sum(TransactionModel.amount)).where(
            TransactionModel.amount < 0
        )
        result_out = await self.db.execute(query_out)
        expense = result_out.scalar() or 0.0

        return income, expense

    async def get_expenses_by_category(self):
        """Group expenses by category for chart generation."""
        query = (
            select(TransactionModel.category, func.sum(TransactionModel.amount))
            .where(TransactionModel.amount < 0)  # Expenses only
            .group_by(TransactionModel.category)
        )
        result = await self.db.execute(query)
        return result.all()

    async def get_monthly_transactions(self, month: int, year: int):
        """Retrieve all transactions for a specific month and year."""
        query = (
            select(TransactionModel)
            .where(
                extract("month", TransactionModel.created_at) == month,
                extract("year", TransactionModel.created_at) == year,
            )
            .order_by(TransactionModel.created_at.asc())
        )
        result = await self.db.execute(query)
        return result.scalars().all()
