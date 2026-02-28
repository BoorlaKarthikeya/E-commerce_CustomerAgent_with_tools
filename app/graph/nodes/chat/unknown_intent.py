"""Unknown intent handler: set response and go to END."""

import logging

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def unknown_intent_node(state: ChatState) -> dict:
    """Set response for unrecognized intent; return JSON only."""
    trace_id = state["trace_id"]
    response = {
        "type": "greeting",
        "tone": "friendly",
        "summary": "Hi! I'm your order assistant.",
        "details": "I can help you view orders, cancel or refund orders, check policies, get recommendations, and compare prices. If you attach any tools or files, I can use those to assist you too.",
        "reasoning": "",
        "next_steps": "Share your email to see orders, ask to cancel an order (e.g. Cancel order 101), or tell me what you need.",
        "data": {},
    }
    log_structured(
        logger,
        "unknown_intent",
        trace_id=trace_id,
        extra={"node": "unknown_intent"},
    )
    return {"response": response}
