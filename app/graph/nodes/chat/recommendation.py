"""Recommendation node: similar to order (Case A) or general suggest (Case B). Uses repos only."""

import re

from app.db.repositories import (
    get_order_by_id,
    get_orders_by_user,
    get_products_by_category,
    get_products_not_purchased,
)
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured

logger = get_logger(__name__)

ORDER_ID_PATTERN = re.compile(r"\b(10[0-9]|1[1-9][0-9]|999)\b")


def _format_products(products: list[dict]) -> str:
    """Format product list as 'Name ($price)' lines."""
    return "\n".join(f"{p['name']} (${p['price']:.2f})" for p in products)


def recommendation_node(state: ChatState) -> dict:
    """
    Case A — message mentions order_id: same-category products, exclude order product and purchased, top 2.
    Case B — general: most common category from user orders, suggest not-yet-purchased from that category.
    """
    trace_id = state["trace_id"]
    user_message = (state.get("user_message") or "").strip()
    user_id = state.get("user_id")
    if not user_id:
        response = "Please share your email first so we can recommend products for you."
        log_structured(
            logger,
            "recommendation_completed",
            trace_id=trace_id,
            extra={"node": "recommendation", "case": "no_user"},
        )
        return {"response": response}

    uid = int(user_id) if isinstance(user_id, str) and str(user_id).isdigit() else user_id
    orders = get_orders_by_user(uid)
    purchased_product_ids = {o["product_id"] for o in orders}

    match = ORDER_ID_PATTERN.search(user_message)
    if match:
        # Case A — user mentioned an order_id
        order_id = match.group(0)
        order = get_order_by_id(order_id)
        if not order or str(order["user_id"]) != str(user_id):
            response = "We couldn't find that order. Please specify an order you've placed."
            log_structured(
                logger,
                "recommendation_completed",
                trace_id=trace_id,
                extra={"node": "recommendation", "case": "order_not_found"},
            )
            return {"response": response}
        category = (order.get("category") or "").strip()
        product_name = (order.get("product_name") or "").strip()
        if not category:
            response = "We couldn't determine the product category for that order."
            return {"response": response}
        same_category = get_products_by_category(category)
        # Exclude the order's product and any already purchased
        order_product_id = order.get("product_id")
        candidates = [
            p for p in same_category
            if p["id"] != order_product_id and p["id"] not in purchased_product_ids
        ]
        top = candidates[:2]
        if not top:
            response = f"You've already purchased the other items we have in {category}. Check back later for new products!"
        else:
            response = (
                f"Since you purchased {product_name} ({category}), you might also like:\n"
                f"{_format_products(top)}"
            )
        log_structured(
            logger,
            "recommendation_completed",
            trace_id=trace_id,
            extra={"node": "recommendation", "case": "similar_to_order", "order_id": order_id, "count": len(top)},
        )
        return {"response": response}

    # Case B — general recommendation
    if not orders:
        response = "We don't have enough purchase history to recommend yet. Place an order first!"
        log_structured(
            logger,
            "recommendation_completed",
            trace_id=trace_id,
            extra={"node": "recommendation", "case": "no_orders"},
        )
        return {"response": response}
    category_counts: dict[str, int] = {}
    for o in orders:
        cat = (o.get("category") or "").strip()
        if cat:
            category_counts[cat] = category_counts.get(cat, 0) + 1
    most_common_category = max(category_counts, key=category_counts.get) if category_counts else ""
    if not most_common_category:
        response = "We don't have enough data to suggest products. Place an order first!"
        return {"response": response}
    not_purchased = get_products_not_purchased(uid)
    in_category = [p for p in not_purchased if (p.get("category") or "").strip() == most_common_category]
    top = in_category[:2]
    if not top:
        response = f"Based on your history in {most_common_category}, you've already tried our offerings there. We'll have more soon!"
    else:
        response = (
            f"Based on your purchase history in {most_common_category}, you might like:\n"
            f"{_format_products(top)}"
        )
    log_structured(
        logger,
        "recommendation_completed",
        trace_id=trace_id,
        extra={"node": "recommendation", "case": "general", "category": most_common_category, "count": len(top)},
    )
    return {"response": response}
