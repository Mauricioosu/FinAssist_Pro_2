from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.core.enums import GoalStatus
from src.models.goal import GoalModel


class GoalRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        description: str,
        target_amount: float,
        deadline: str | None = None,
    ) -> GoalModel:
        new_goal = GoalModel(
            description=description, target_amount=target_amount, deadline=deadline
        )
        self.db.add(new_goal)
        await self.db.commit()
        await self.db.refresh(new_goal)
        return new_goal

    async def get_active_goals(self):
        """Return goals that are in progress."""
        query = select(GoalModel).where(
            GoalModel.status == GoalStatus.IN_PROGRESS.value
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_progress(self, goal_id: int, amount_added: float):
        """Add an amount to a specific goal"""
        query = select(GoalModel).where(GoalModel.id == goal_id)
        result = await self.db.execute(query)
        goal = result.scalar_one_or_none()
        if goal:
            goal.current_amount += amount_added
            # Check whether the goal has been reached
            if goal.current_amount >= goal.target_amount:
                goal.status = GoalStatus.COMPLETED.value
            await self.db.commit()
            await self.db.refresh(goal)
        return goal
