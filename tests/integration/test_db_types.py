from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    Table,
    func,
    select,
    text,
)
from sqlalchemy.ext.asyncio import create_async_engine

from src.core.db_types import MoneyType


@pytest_asyncio.fixture
async def money_database():
    """Provide an isolated monetary test database."""

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    metadata = MetaData()

    money_table = Table(
        "test_money",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("amount", MoneyType(), nullable=False),
    )

    try:
        async with engine.begin() as connection:
            await connection.run_sync(metadata.create_all)

            yield connection, money_table

    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_store_integer_cents(money_database):
    """Verify that SQLite stores actual integer cents."""

    connection, money_table = money_database

    await connection.execute(money_table.insert().values(amount=Decimal("150.75")))

    result = await connection.execute(
        text("SELECT amount, typeof(amount) FROM test_money")
    )

    amount, storage_type = result.one()

    assert amount == 15075
    assert storage_type == "integer"


@pytest.mark.asyncio
async def test_retrieve_decimal_amount(money_database):
    """Retrieve a monetary amount as Decimal."""

    connection, money_table = money_database

    await connection.execute(money_table.insert().values(amount=Decimal("150.75")))

    result = await connection.execute(select(money_table.c.amount))

    amount = result.scalar_one()

    assert isinstance(amount, Decimal)
    assert amount == Decimal("150.75")


@pytest.mark.asyncio
async def test_exact_monetary_sum(money_database):
    """Calculate an exact monetary sum in SQLite."""

    connection, money_table = money_database

    await connection.execute(
        money_table.insert(),
        [
            {"amount": Decimal("0.10")},
            {"amount": Decimal("0.20")},
        ],
    )

    result = await connection.execute(select(func.sum(money_table.c.amount)))

    total = result.scalar_one()

    assert isinstance(total, Decimal)
    assert total == Decimal("0.30")


@pytest.mark.asyncio
async def test_negative_monetary_amount(money_database):
    """Preserve negative monetary values."""

    connection, money_table = money_database

    await connection.execute(money_table.insert().values(amount=Decimal("-25.50")))

    result = await connection.execute(select(money_table.c.amount))

    assert result.scalar_one() == Decimal("-25.50")


@pytest.mark.asyncio
async def test_monetary_comparison(money_database):
    """Compare monetary values using decimal amounts."""

    connection, money_table = money_database

    await connection.execute(
        money_table.insert(),
        [
            {"amount": Decimal("10.00")},
            {"amount": Decimal("20.00")},
            {"amount": Decimal("30.00")},
        ],
    )

    result = await connection.execute(
        select(money_table.c.amount)
        .where(money_table.c.amount > Decimal("15.00"))
        .order_by(money_table.c.amount)
    )

    assert result.scalars().all() == [
        Decimal("20.00"),
        Decimal("30.00"),
    ]
