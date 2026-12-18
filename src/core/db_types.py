from decimal import Decimal

from sqlalchemy import BigInteger
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from src.core.money import MonetaryInput, from_cents, to_cents


class MoneyType(TypeDecorator[Decimal]):
    """Store monetary values as integer cents."""

    impl = BigInteger
    cache_ok = True

    @property
    def python_type(self) -> type[Decimal]:
        """Return the Python monetary type."""
        return Decimal

    def process_bind_param(
        self,
        value: MonetaryInput | None,
        dialect: Dialect,
    ) -> int | None:
        """Convert a monetary amount before database storage."""

        if value is None:
            return None

        return to_cents(value)

    def process_result_value(
        self,
        value: int | None,
        dialect: Dialect,
    ) -> Decimal | None:
        """Convert stored cents back to a monetary amount."""

        if value is None:
            return None

        return from_cents(value)
