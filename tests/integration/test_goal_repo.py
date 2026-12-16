from decimal import Decimal

import pytest
from sqlalchemy import text

from src.core.enums import GoalStatus
from src.models.goal import GoalModel
from src.repositories.goal_repo import GoalRepository


@pytest.mark.asyncio
async def test_create_goal(db_session):
    """Create and persist a financial goal."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        description="Emergency fund",
        target_amount=1000.0,
        deadline="2027-12-31",
    )

    assert goal.id is not None
    assert goal.description == "Emergency fund"
    assert goal.target_amount == 1000.0
    assert goal.current_amount == 0.0
    assert goal.deadline == "2027-12-31"
    assert goal.status == GoalStatus.IN_PROGRESS.value

    db_session.expunge_all()

    goals = await repository.get_active_goals()

    assert len(goals) == 1
    assert goals[0].description == "Emergency fund"


@pytest.mark.asyncio
async def test_create_goal_without_deadline(db_session):
    """Allow goals without a deadline."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        description="New computer",
        target_amount=5000.0,
    )

    assert goal.deadline is None
    assert goal.status == GoalStatus.IN_PROGRESS.value
    assert goal.description == "New computer"


@pytest.mark.asyncio
async def test_update_partial_progress(db_session):
    """Update progress without completing the goal."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        "Emergency fund",
        1000.0,
    )

    updated_goal = await repository.update_progress(
        goal.id,
        400.0,
    )

    assert updated_goal is not None
    assert updated_goal.current_amount == 400.0
    assert updated_goal.status == GoalStatus.IN_PROGRESS.value


@pytest.mark.asyncio
async def test_complete_goal(db_session):
    """Mark a goal as completed when its target is reached."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        "Emergency fund",
        1000.0,
    )

    await repository.update_progress(goal.id, 400.0)

    updated_goal = await repository.update_progress(
        goal.id,
        600.0,
    )

    assert updated_goal is not None
    assert updated_goal.current_amount == 1000.0
    assert updated_goal.status == GoalStatus.COMPLETED.value


@pytest.mark.asyncio
async def test_update_nonexistent_goal(db_session):
    """Return None when the goal does not exist."""

    repository = GoalRepository(db_session)

    result = await repository.update_progress(
        goal_id=999,
        amount_added=100.0,
    )

    assert result is None


@pytest.mark.asyncio
async def test_get_active_goals(db_session):
    """Exclude completed and cancelled goals."""

    repository = GoalRepository(db_session)

    active = await repository.create("Computer", 5000.0)
    completed = await repository.create("Vacation", 1000.0)
    cancelled = await repository.create("Car", 20000.0)

    await repository.update_progress(completed.id, 1000.0)

    cancelled.status = GoalStatus.CANCELLED.value
    await db_session.commit()

    goals = await repository.get_active_goals()

    assert len(goals) == 1
    assert goals[0].id == active.id


@pytest.mark.asyncio
async def test_exact_goal_progress(db_session):
    """Accumulate goal progress without precision loss."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        description="Precision goal",
        target_amount=Decimal("0.30"),
    )

    goal_id = goal.id

    updated = await repository.update_progress(
        goal_id,
        Decimal("0.10"),
    )

    assert updated is not None
    assert updated.current_amount == Decimal("0.10")
    assert updated.status == GoalStatus.IN_PROGRESS.value

    updated = await repository.update_progress(
        goal_id,
        Decimal("0.20"),
    )

    assert updated is not None
    assert updated.current_amount == Decimal("0.30")
    assert isinstance(updated.current_amount, Decimal)
    assert updated.status == GoalStatus.COMPLETED.value

    db_session.expunge_all()

    persisted = await db_session.get(GoalModel, goal_id)

    assert persisted is not None
    assert persisted.current_amount == Decimal("0.30")
    assert isinstance(persisted.current_amount, Decimal)
    assert persisted.status == GoalStatus.COMPLETED.value


@pytest.mark.asyncio
async def test_goal_integer_storage(db_session):
    """Store goal monetary values as integer cents."""

    repository = GoalRepository(db_session)

    goal = await repository.create(
        description="Computer",
        target_amount=Decimal("5000.75"),
    )

    await repository.update_progress(
        goal.id,
        Decimal("150.25"),
    )

    result = await db_session.execute(
        text("""
            SELECT target_amount,
                   current_amount,
                   typeof(target_amount),
                   typeof(current_amount)
            FROM goals
            WHERE id = :goal_id
        """),
        {"goal_id": goal.id},
    )

    row = result.one()

    assert tuple(row) == (
        500075,
        15025,
        "integer",
        "integer",
    )
