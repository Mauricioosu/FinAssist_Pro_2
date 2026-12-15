from decimal import Decimal

import pytest

from src.core.money import (
    MAX_CENTS,
    MIN_CENTS,
    from_cents,
    normalize_amount,
    to_cents,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("150.75", Decimal("150.75")),
        ("150", Decimal("150.00")),
        (150, Decimal("150.00")),
        (150.75, Decimal("150.75")),
        (Decimal("150.75"), Decimal("150.75")),
        ("0", Decimal("0.00")),
        ("-25.50", Decimal("-25.50")),
    ],
)
def test_normalize_amount(value, expected):
    """Normalize supported monetary values."""

    result = normalize_amount(value)

    assert isinstance(result, Decimal)
    assert result == expected
    assert result.as_tuple().exponent == -2


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("10.124", Decimal("10.12")),
        ("10.125", Decimal("10.13")),
        ("10.126", Decimal("10.13")),
        ("-10.125", Decimal("-10.13")),
        ("0.005", Decimal("0.01")),
        ("-0.005", Decimal("-0.01")),
    ],
)
def test_normalize_amount_rounding(value, expected):
    """Apply the ROUND_HALF_UP rounding policy."""

    assert normalize_amount(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        [],
        {},
        "",
        "invalid",
        "NaN",
        "Infinity",
        "-Infinity",
        float("nan"),
        float("inf"),
    ],
)
def test_normalize_invalid_amount(value):
    """Reject invalid monetary values."""

    with pytest.raises(ValueError):
        normalize_amount(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("150.75", 15075),
        ("-25.50", -2550),
        ("0", 0),
        ("10.125", 1013),
    ],
)
def test_to_cents(value, expected):
    """Convert monetary values to integer cents."""

    result = to_cents(value)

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
def test_from_cents(value, expected):
    """Convert integer cents to decimal amounts."""

    result = from_cents(value)

    assert isinstance(result, Decimal)
    assert result == expected
    assert result.as_tuple().exponent == -2


@pytest.mark.parametrize(
    "value",
    [True, False, None, "15075", 150.75],
)
def test_from_invalid_cents(value):
    """Reject non-integer cent values."""

    with pytest.raises(ValueError):
        from_cents(value)


@pytest.mark.parametrize(
    "value",
    [
        "150.75",
        "-25.50",
        "0.01",
        "0.00",
        "10.125",
    ],
)
def test_monetary_round_trip(value):
    """Preserve normalized values during conversion."""

    assert from_cents(to_cents(value)) == normalize_amount(value)


@pytest.mark.parametrize(
    "value",
    [MIN_CENTS, MAX_CENTS],
)
def test_supported_monetary_limits(value):
    """Preserve the supported SQLite integer limits."""

    assert to_cents(from_cents(value)) == value


@pytest.mark.parametrize(
    "value",
    [MIN_CENTS - 1, MAX_CENTS + 1],
)
def test_cents_outside_supported_range(value):
    """Reject cents outside the supported range."""

    with pytest.raises(ValueError):
        from_cents(value)


@pytest.mark.parametrize(
    "value",
    [
        "92233720368547758.08",
        "-92233720368547758.09",
    ],
)
def test_amount_outside_supported_range(value):
    """Reject amounts outside the supported range."""

    with pytest.raises(ValueError):
        normalize_amount(value)


def test_decimal_arithmetic_precision():
    """Ensure exact decimal addition."""

    first = normalize_amount("0.10")
    second = normalize_amount("0.20")

    assert first + second == Decimal("0.30")
