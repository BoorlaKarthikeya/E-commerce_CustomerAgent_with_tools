"""Order action node: extract order_id from message, verify via repo, set selected_order_id."""

import re

from app.db.repositories import get_order_by_id
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)

# 100–199 and 999 for demo (999 triggers fraud manual review)
ORDER_ID_PATTERN = re.compile(r"\b(10[0-9]|1[1-9][0-9]|999)\b")


def order_action_node(state: ChatState) -> dict:
    """Extract order_id from user message; verify order exists and belongs to user; set selected_order_id."""
    trace_id = state["trace_id"]
    user_message = state.get("user_message") or ""
    current_user_id = str(state.get("user_id") or "")
    match = ORDER_ID_PATTERN.search(user_message)
    raw_order_id = match.group(0) if match else (state.get("selected_order_id") or "")
    selected_order_id = ""
    if raw_order_id and current_user_id:
        order = get_order_by_id(raw_order_id)
        if order and str(order.get("user_id")) == current_user_id:
            selected_order_id = raw_order_id
        else:
            log_structured(
                logger,
                "order_action_parsed",
                trace_id=trace_id,
                extra={"node": "order_action", "selected_order_id": "", "reason": "order_not_found_or_not_owned"},
            )
            return {"selected_order_id": ""}
    # If no user_id (user not identified), leave selected_order_id empty
    log_structured(
        logger,
        "order_action_parsed",
        trace_id=trace_id,
        extra={"node": "order_action", "selected_order_id": selected_order_id},
    )
    return {"selected_order_id": selected_order_id}
