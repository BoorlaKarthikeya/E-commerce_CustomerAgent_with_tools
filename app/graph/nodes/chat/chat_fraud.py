"""Fraud node for chat graph: uses FraudService, works with ChatState."""

import logging

from app.fraud.service import FraudService
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def chat_fraud_node(state: ChatState, fraud_service: FraudService) -> dict:
    """Run fraud scoring; update state with fraud_probability and fraud_risk_level."""
    trace_id = state["trace_id"]
    params = {
        "user_id": state.get("user_id", ""),
        "selected_order_id": state.get("selected_order_id", ""),
        "user_message": state.get("user_message", ""),
    }
    result = fraud_service.score(params)
    probability = result["fraud_probability"]
    risk_level = result["fraud_risk_level"]
    strategy_name = fraud_service.strategy_name
    log_structured(
        logger,
        "fraud_scoring",
        trace_id=trace_id,
        extra={
            "node": "fraud",
            "probability": probability,
            "risk_level": risk_level,
            "strategy_name": strategy_name,
        },
    )
    return {"fraud_probability": probability, "fraud_risk_level": risk_level}
