"""Execution node for chat: set response to success or manual review message."""

import logging

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def chat_execution_node(state: ChatState) -> dict:
    """Set response: allowed -> success (with reason); deny_request -> policy-denied (with reason); else -> manual review."""
    trace_id = state["trace_id"]
    decision = state.get("decision", "")
    selected_order_id = (state.get("selected_order_id") or "").strip()
    policy_reason = (state.get("policy_reason") or "").strip()
    if not selected_order_id:
        response = "We couldn't find that order or you aren't signed in. Please share your email first, then try again."
    elif decision == "allowed":
        base = f"Your order {selected_order_id} has been successfully cancelled."
        response = f"{base} {policy_reason}" if policy_reason else base
    elif decision == "deny_request":
        base = "Your refund/cancel request cannot be approved under the current policy for this order."
        response = f"{base} {policy_reason}" if policy_reason else base
    else:
        response = "Your request requires manual review due to risk assessment."
    log_structured(
        logger,
        "execution_completed",
        trace_id=trace_id,
        extra={"node": "execution", "decision": decision},
    )
    return {"response": response, "execution_status": decision}
