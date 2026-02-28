"""Summarize orders node: format orders (from state, populated by identity via repo) into response."""

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def summarize_orders_node(state: ChatState) -> dict:
    """Generate response string listing orders; store in state['response']."""
    trace_id = state["trace_id"]
    orders = state.get("orders") or []
    if not orders:
        response = "You have no orders on file. Please share your email to look up orders."
    else:
        lines = ["Here are your current orders:"]
        for o in orders:
            oid = o.get("order_id", "?")
            status = o.get("status", "unknown")
            product_name = o.get("product_name", "")
            part = f"{oid} ({status})"
            if product_name:
                part += f" — {product_name}"
            lines.append(part)
        response = "\n".join(lines)
    log_structured(
        logger,
        "orders_summarized",
        trace_id=trace_id,
        extra={"node": "summarize_orders", "order_count": len(orders)},
    )
    return {"response": response}
