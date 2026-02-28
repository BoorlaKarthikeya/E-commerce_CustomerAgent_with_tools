"""Decision node for chat: fraud high -> manual_review; else policy_allowed -> allowed else deny_request."""

import logging

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def chat_decision_node(state: ChatState) -> dict:
    """If fraud_risk_level high -> manual_review; else if not policy_allowed -> deny_request; else -> allowed."""
    trace_id = state["trace_id"]
    fraud_risk_level = (state.get("fraud_risk_level") or "").lower()
    policy_allowed = state.get("policy_allowed", True)
    if fraud_risk_level == "high":
        decision = "manual_review"
    elif policy_allowed is False:
        decision = "deny_request"
    else:
        decision = "allowed"
    log_structured(
        logger,
        "decision_made",
        trace_id=trace_id,
        extra={
            "node": "decision",
            "decision": decision,
            "fraud_risk_level": fraud_risk_level,
            "policy_allowed": policy_allowed,
        },
    )
    return {"decision": decision}
