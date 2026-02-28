"""Summarize orders node: format orders (from state, populated by identity via repo) into response."""

from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)


def summarize_orders_node(state: ChatState) -> dict:
    """Generate JSON response with orders; store in state['response']."""
    trace_id = state["trace_id"]
    orders = state.get("orders") or []
    if not orders:
        response = {"type": "order_summary", "tone": "informative", "summary": "You have no orders on file.", "details": "Please share your email to look up orders.", "reasoning": "", "next_steps": "", "data": {}}
    else:
        lines = []
        for o in orders:
            oid = o.get("order_id", "?")
            status = o.get("status", "unknown")
            product_name = o.get("product_name", "")
            order_date = o.get("order_date", "")
            price = o.get("price")
            price_str = f"${price:,.2f}" if price is not None else ""
            part = f"{oid} ({status})"
            if order_date:
                part += f" — {order_date}"
            if product_name:
                part += f" — {product_name}"
            if price_str:
                part += f" — {price_str}"
            lines.append(part)
        response = {"type": "order_summary", "tone": "informative", "summary": "Here are your current orders:", "details": "\n".join(lines), "reasoning": "", "next_steps": "", "data": {}}
    log_structured(
        logger,
        "orders_summarized",
        trace_id=trace_id,
        extra={"node": "summarize_orders", "order_count": len(orders)},
    )
    return {"response": response}
