"""Fraud node: deterministic graph node using pluggable FraudService."""

import logging

from app.fraud.service import FraudService
from app.graph.state import EscalationState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def fraud_node(state: EscalationState, fraud_service: FraudService) -> dict:
    """Run fraud scoring via configured strategy; update state and log event."""
    trace_id = state["trace_id"]
    log_structured(
        logger,
        "node_input",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "fraud", "phase": "input", "state": dict(state)},
    )
    params = {
        "ticket_id": state.get("ticket_id", ""),
        "customer_message": state.get("customer_message", ""),
        "issue_type": state.get("issue_type", ""),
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
    output = {
        "fraud_probability": probability,
        "fraud_risk_level": risk_level,
    }
    log_structured(
        logger,
        "node_output",
        trace_id=trace_id,
        level=logging.DEBUG,
        extra={"node": "fraud", "phase": "output", "state_update": output},
    )
    return output
