"""Identity node: extract email, query DB via repos, set user_id and orders."""

import re

from app.db.repositories import get_orders_by_user, get_user_by_email
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


def identity_node(state: ChatState) -> dict:
    """Extract email from user message; lookup user and orders via repos; set user_id and orders."""
    trace_id = state["trace_id"]
    user_message = state.get("user_message") or ""
    match = EMAIL_PATTERN.search(user_message)
    email = (match.group(0) if match else "").strip() or (state.get("email") or "")
    user_id = ""
    orders: list = []
    if email:
        user = get_user_by_email(email)
        if user:
            user_id = str(user["id"])
            orders = get_orders_by_user(user_id)
        else:
            orders = []
    log_structured(
        logger,
        "identity_resolved",
        trace_id=trace_id,
        extra={"node": "identity", "email": email, "user_id": user_id, "order_count": len(orders)},
    )
    return {"email": email, "user_id": user_id, "orders": orders}
