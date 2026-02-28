"""Abstract base for pluggable fraud detection strategies."""

from abc import ABC, abstractmethod
from typing import TypedDict


class FraudScoreResult(TypedDict):
    """Result of a fraud scoring call."""

    fraud_probability: float
    fraud_risk_level: str


class FraudStrategy(ABC):
    """Abstract interface for fraud scoring. Swap via config without graph changes."""

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Human-readable strategy identifier (e.g. 'mock', 'ml')."""
        ...

    @abstractmethod
    def score(self, params: dict) -> FraudScoreResult:
        """Compute fraud probability and risk level from params (e.g. ticket_id, order_value)."""
        ...
