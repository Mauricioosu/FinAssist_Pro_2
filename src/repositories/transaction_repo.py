from decimal import Decimal

from sqlalchemy import extract, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.engine import Row
from collections.abc import Sequence

from src.core.enums import TransactionCategory
from src.core.money import MonetaryInput, normalize_amount
from src.models.transaction import TransactionModel


class TransactionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        description: str,
        amount: MonetaryInput,
        category: str = TransactionCategory.GENERAL.value,
    ) -> TransactionModel:
        """Create and persist a financial transaction."""

        transaction = TransactionModel(
            description=description,
            amount=normalize_amount(amount),
            category=category,
        )

        self.db.add(transaction)
        await self.db.commit()
        await self.db.refresh(transaction)

        return transaction

    async def get_recent(
        self,
        limit: int = 15,
    ) -> Sequence[TransactionModel]:
        """Retrieve recent transactions for the AI context."""

        query = (
            select(TransactionModel).order_by(TransactionModel.id.desc()).limit(limit)
        )

        result = await self.db.execute(query)

        return result.scalars().all()

    async def get_balance(self) -> Decimal:
        """Calculate the total monetary balance."""

        query = select(func.sum(TransactionModel.amount))

        result = await self.db.execute(query)
        balance = result.scalar()

        return balance if balance is not None else Decimal("0.00")

    async def get_totals(self) -> tuple[Decimal, Decimal]:
        """Return total income and expenses."""

        query_in = select(func.sum(TransactionModel.amount)).where(
            TransactionModel.amount > 0
        )

        result_in = await self.db.execute(query_in)
        income = result_in.scalar()

        query_out = select(func.sum(TransactionModel.amount)).where(
            TransactionModel.amount < 0
        )

        result_out = await self.db.execute(query_out)
        expenses = result_out.scalar()

        return (
            income if income is not None else Decimal("0.00"),
            expenses if expenses is not None else Decimal("0.00"),
        )

    async def get_expenses_by_category(
        self,
    ) -> Sequence[Row[tuple[str, Decimal]]]:
        """Group expenses by category for chart generation."""

        query = (
            select(
                TransactionModel.category,
                func.sum(TransactionModel.amount),
            )
            .where(TransactionModel.amount < 0)
            .group_by(TransactionModel.category)
        )

        result = await self.db.execute(query)

        return result.all()

    async def get_monthly_transactions(
        self,
        month: int,
        year: int,
    ) -> Sequence[TransactionModel]:
        """Retrieve transactions for a specific month and year."""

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
