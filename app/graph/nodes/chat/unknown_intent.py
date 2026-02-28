"""Unknown intent handler: set response and go to END."""

import logging

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def unknown_intent_node(state: ChatState) -> dict:
    """Set response for unrecognized intent."""
    trace_id = state["trace_id"]
    response = "I didn't understand. You can share your email to see orders, ask to see your orders, or request to cancel/refund an order (e.g. Cancel order 101)."
    log_structured(
        logger,
        "unknown_intent",
        trace_id=trace_id,
        extra={"node": "unknown_intent"},
    )
    return {"response": response}
