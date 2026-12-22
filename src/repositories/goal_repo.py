from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from collections.abc import Sequence

from src.core.enums import GoalStatus
from src.core.money import MonetaryInput, normalize_amount
from src.models.goal import GoalModel


class GoalRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        description: str,
        target_amount: MonetaryInput,
        deadline: str | None = None,
    ) -> GoalModel:
        """Create and persist a financial goal."""

        new_goal = GoalModel(
            description=description,
            target_amount=normalize_amount(target_amount),
            deadline=deadline,
        )

        self.db.add(new_goal)
        await self.db.commit()
        await self.db.refresh(new_goal)

        return new_goal

    async def get_active_goals(self) -> Sequence[GoalModel]:
        """Return goals that are in progress."""

        query = select(GoalModel).where(
            GoalModel.status == GoalStatus.IN_PROGRESS.value
        )

        result = await self.db.execute(query)

        return result.scalars().all()

    async def update_progress(
        self,
        goal_id: int,
        amount_added: MonetaryInput,
    ) -> GoalModel | None:
        """Add a monetary amount to a specific goal."""

        query = select(GoalModel).where(GoalModel.id == goal_id)

        result = await self.db.execute(query)
        goal = result.scalar_one_or_none()

        if goal is not None:
            amount = normalize_amount(amount_added)

            goal.current_amount = normalize_amount(goal.current_amount + amount)

            if goal.current_amount >= goal.target_amount:
                goal.status = GoalStatus.COMPLETED.value

            await self.db.commit()
            await self.db.refresh(goal)

        return goal
