"""Fraud service: loads active strategy from YAML and delegates scoring."""

from pathlib import Path

from app.fraud.base import FraudScoreResult, FraudStrategy
from app.fraud.mock_strategy import MockFraudStrategy
from app.fraud.ml_strategy import MLFraudStrategy
from app.utils.config_loader import load_yaml


def _strategy_factory(key: str, config: dict) -> FraudStrategy:
    if key == "mock":
        return MockFraudStrategy()
    if key == "ml":
        return MLFraudStrategy()
    raise ValueError(f"Unknown fraud strategy: {key!r}. Available: mock, ml")


class FraudService:
    """Loads active fraud strategy from YAML; switching strategies requires only config change."""

    def __init__(self, config_path: str | None = None) -> None:
        if config_path is None:
            config_path = str(
                Path(__file__).resolve().parent / "fraud_config.yaml"
            )
        raw = load_yaml(config_path)
        active = raw.get("active_strategy", "mock")
        self._strategy = _strategy_factory(
            active, raw.get("strategies", {}).get(active, {})
        )

    @property
    def strategy_name(self) -> str:
        return self._strategy.strategy_name

    def score(self, params: dict) -> FraudScoreResult:
        return self._strategy.score(params)
