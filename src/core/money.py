from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

type MonetaryInput = Decimal | str | int | float

CENT = Decimal("0.01")
MIN_CENTS = -(2**63)
MAX_CENTS = 2**63 - 1


def normalize_amount(
    value: MonetaryInput,
) -> Decimal:
    """Validate and normalize a monetary amount."""

    if isinstance(value, bool):
        raise ValueError("Boolean values are not valid monetary amounts.")

    if not isinstance(value, (Decimal, str, int, float)):
        raise ValueError("Unsupported monetary value type.")

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            raise ValueError("Monetary amounts must be finite.")

        with localcontext() as context:
            context.prec = 32

            amount = amount.quantize(
                CENT,
                rounding=ROUND_HALF_UP,
            )

            cents = int(amount * 100)

        if not MIN_CENTS <= cents <= MAX_CENTS:
            raise ValueError("Monetary amount exceeds the supported range.")

        return amount

    except InvalidOperation as exc:
        raise ValueError("Invalid monetary amount.") from exc


def to_cents(value: MonetaryInput) -> int:
    """Convert a monetary amount to integer cents."""

    with localcontext() as context:
        context.prec = 32
        return int(normalize_amount(value) * 100)


def from_cents(value: int) -> Decimal:
    """Convert integer cents to a decimal monetary amount."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Cents must be an integer.")

    if not MIN_CENTS <= value <= MAX_CENTS:
        raise ValueError("Cents exceed the supported range.")

    with localcontext() as context:
        context.prec = 32
        return Decimal(value).scaleb(-2)
