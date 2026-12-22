from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base
from src.core.db_types import MoneyType
from src.core.enums import GoalStatus


class GoalModel(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    description: Mapped[str] = mapped_column(String, index=True)
    target_amount: Mapped[Decimal] = mapped_column(MoneyType(), nullable=False)
    current_amount: Mapped[Decimal] = mapped_column(
        MoneyType(),
        default=Decimal("0.00"),
        nullable=False,
    )
    deadline: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default=GoalStatus.IN_PROGRESS.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    def __repr__(self) -> str:
        return (
            f"<Goal(desc={self.description}, "
            f"target={self.target_amount}, "
            f"current={self.current_amount})>"
        )
