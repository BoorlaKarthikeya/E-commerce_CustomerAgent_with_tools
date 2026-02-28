"""Mock fraud strategy: random scoring for development."""

import random

from app.fraud.base import FraudScoreResult, FraudStrategy


class MockFraudStrategy(FraudStrategy):
    """Deterministic graph node: uses random probability; risk from thresholds."""

    @property
    def strategy_name(self) -> str:
        return "mock"

    def score(self, params: dict) -> FraudScoreResult:
        # Demo: order 999 always triggers manual review (high fraud)
        selected_order_id = str(params.get("selected_order_id") or "")
        if selected_order_id == "999":
            return FraudScoreResult(
                fraud_probability=0.95,
                fraud_risk_level="high",
            )
        probability = random.uniform(0, 1)
        if probability >= 0.8:
            risk_level = "high"
        elif probability >= 0.5:
            risk_level = "medium"
        else:
            risk_level = "low"
        return FraudScoreResult(
            fraud_probability=round(probability, 4),
            fraud_risk_level=risk_level,
        )
