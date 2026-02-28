"""Intent router: classify user message into one of identity, show_orders, order_action, unknown."""

import logging
import re

from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)

INTENT_PROMPT = (
    "Classify the user intent in one word only. Reply with exactly one of: identity, show_orders, order_action, policy_query, recommendation, price_compare, unknown. "
    "identity = user is giving their email or identifying themselves. "
    "show_orders = user wants to see their orders or order list. "
    "order_action = user wants to cancel or refund a specific order. "
    "policy_query = user is asking about refund policy, return policy, or cancellation policy. "
    "recommendation = user wants product recommendations, suggestions, similar items, or to buy something. "
    "price_compare = user wants to compare prices across websites or find the best deal. "
    "unknown = anything else."
)


def intent_router_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Use LLM to classify intent; return state update with intent. Uses full chat_history for context."""
    trace_id = state["trace_id"]
    user_message = (state.get("user_message") or "").strip().lower()
    chat_history = state.get("chat_history") or []
    messages = [{"role": "system", "content": INTENT_PROMPT}]
    for h in chat_history[-6:]:  # last 6 turns for context
        messages.append({"role": h.get("role", "user"), "content": (h.get("content") or "")[:500]})
    messages.append({"role": "user", "content": user_message})
    response = llm_client.generate(messages, trace_id)
    raw = (response["content"] or "").strip().lower()
    msg = user_message
    if "identity" in raw or "email" in raw:
        intent = "identity"
    elif "order_action" in raw or "cancel" in raw or "refund" in raw:
        intent = "order_action"
    elif "policy" in raw or "policy_query" in raw:
        intent = "policy_query"
    elif "recommendation" in raw or any(k in msg for k in ("recommend", "suggest", "similar", "buy")):
        intent = "recommendation"
    elif "price_compare" in raw or any(k in msg for k in ("compare", "best deal", "price", "deal", "across websites")):
        intent = "price_compare"
    elif "show" in raw or "list" in raw or ("orders" in raw and "cancel" not in raw and "refund" not in raw):
        intent = "show_orders"
    else:
        intent = "unknown"
    log_structured(
        logger,
        "intent_routed",
        trace_id=trace_id,
        extra={"node": "intent_router", "intent": intent},
    )
    return {"intent": intent}
