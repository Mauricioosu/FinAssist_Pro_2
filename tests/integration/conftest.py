import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

from src.core.database import Base
from src.models.goal import GoalModel
from src.models.transaction import TransactionModel


@pytest_asyncio.fixture
async def db_session(tmp_path):
    """Provide an isolated database session for integration tests."""

    database_path = tmp_path / "test_finassist.db"

    engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")

    session_factory = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    try:
        async with engine.begin() as connection:
            await connection.run_sync(
                Base.metadata.create_all,
                tables=[
                    GoalModel.__table__,
                    TransactionModel.__table__,
                ],
            )

        async with session_factory() as session:
            yield session

    finally:
        await engine.dispose()
