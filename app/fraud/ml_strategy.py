"""ML fraud strategy: placeholder for future model-based scoring."""

from app.fraud.base import FraudScoreResult, FraudStrategy


class MLFraudStrategy(FraudStrategy):
    """Placeholder for ML-based fraud scoring. Not implemented yet."""

    @property
    def strategy_name(self) -> str:
        return "ml"

    def score(self, params: dict) -> FraudScoreResult:
        raise NotImplementedError(
            "ML fraud strategy not implemented; use active_strategy: mock in fraud_config.yaml"
        )
