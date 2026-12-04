from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChartData:
    """Represent financial chart data independently of the UI."""

    title: str
    labels: list[str]
    values: list[float]


@dataclass(frozen=True, slots=True)
class AIResponse:
    """Represent a structured response from the AI controller."""

    text: str
    chart: ChartData | None = None
