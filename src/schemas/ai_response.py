from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ChartData:
    """Represent financial chart data independently of the UI."""

    title: str
    labels: list[str]
    values: list[Decimal]


@dataclass(frozen=True, slots=True)
class AIResponse:
    """Represent a structured response from the AI controller."""

    text: str
    chart: ChartData | None = None
