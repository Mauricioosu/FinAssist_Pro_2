from decimal import Decimal

import pytest
from sqlalchemy.dialects.sqlite import dialect

from src.core.db_types import MoneyType


@pytest.fixture
def money_type():
    """Provide a custom monetary type."""
    return MoneyType()


@pytest.fixture
def sqlite_dialect():
    """Provide a SQLite dialect."""
    return dialect()


def test_python_type(money_type):
    """Verify the Python monetary representation."""

    assert money_type.python_type is Decimal


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("150.75"), 15075),
        (Decimal("-25.50"), -2550),
        (Decimal("0.00"), 0),
        ("10.125", 1013),
        (150, 15000),
        (150.75, 15075),
    ],
)
def test_process_bind_param(money_type, sqlite_dialect, value, expected):
    """Convert monetary amounts before database storage."""

    result = money_type.process_bind_param(value, sqlite_dialect)

    assert isinstance(result, int)
    assert result == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (15075, Decimal("150.75")),
        (-2550, Decimal("-25.50")),
        (0, Decimal("0.00")),
        (1, Decimal("0.01")),
    ],
)
def test_process_result_value(money_type, sqlite_dialect, value, expected):
    """Convert stored cents into Decimal values."""

    result = money_type.process_result_value(value, sqlite_dialect)

    assert isinstance(result, Decimal)
    assert result == expected


def test_bind_none(money_type, sqlite_dialect):
    """Preserve null values during binding."""

    assert money_type.process_bind_param(None, sqlite_dialect) is None


def test_result_none(money_type, sqlite_dialect):
    """Preserve null values during retrieval."""

    assert money_type.process_result_value(None, sqlite_dialect) is None


@pytest.mark.parametrize(
    "value",
    [True, "invalid", "NaN", "Infinity"],
)
def test_invalid_bind_value(money_type, sqlite_dialect, value):
    """Reject invalid monetary inputs."""

    with pytest.raises(ValueError):
        money_type.process_bind_param(value, sqlite_dialect)


@pytest.mark.parametrize(
    "value",
    [True, "15075", 150.75],
)
def test_invalid_result_value(money_type, sqlite_dialect, value):
    """Reject invalid stored monetary values."""

    with pytest.raises(ValueError):
        money_type.process_result_value(value, sqlite_dialect)
