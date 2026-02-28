"""Internal recommendations tool: retrieve products from store DB. Loaded by tool_platform from config."""

from app.db.repositories import (
    get_order_by_id,
    get_orders_by_user,
    get_products_by_category,
    get_products_not_purchased,
)
from app.observability.logger import get_logger

logger = get_logger(__name__)


def get_internal_recommendations(user_id: str, order_id: str | None = None) -> dict:
    """
    Retrieve product recommendations from our store database.
    - If order_id is provided: same-category products as that order, excluding already purchased (top 2).
    - If order_id is None: most common category from user's orders, suggest not-yet-purchased (top 2).
    Returns structured dict for LLM: { "source": "internal_store", "products": [...], "summary": "..." } or { "error": "..." }.
    """
    if not (user_id or "").strip():
        return {"error": "User must be identified first. Ask for their email."}
    try:
        uid = int(user_id) if isinstance(user_id, str) and str(user_id).isdigit() else user_id
    except (ValueError, TypeError):
        return {"error": "Invalid user_id."}
    orders = get_orders_by_user(uid)
    purchased_product_ids = {o["product_id"] for o in orders}

    if order_id and str(order_id).strip():
        order = get_order_by_id(order_id.strip())
        if not order or str(order["user_id"]) != str(user_id):
            return {"error": "Order not found or does not belong to this user."}
        category = (order.get("category") or "").strip()
        product_name = (order.get("product_name") or "").strip()
        if not category:
            return {"error": "Could not determine product category for that order."}
        same_category = get_products_by_category(category)
        order_product_id = order.get("product_id")
        candidates = [
            p for p in same_category
            if p["id"] != order_product_id and p["id"] not in purchased_product_ids
        ]
        top = candidates[:2]
        if not top:
            return {
                "source": "internal_store",
                "products": [],
                "summary": f"You've already purchased the other items we have in {category}. Check back later for new products!",
            }
        products = [{"name": p["name"], "price": p["price"], "category": p["category"]} for p in top]
        return {
            "source": "internal_store",
            "products": products,
            "summary": f"Since you purchased {product_name} ({category}), here are suggestions from our store.",
        }

    if not orders:
        return {
            "source": "internal_store",
            "products": [],
            "summary": "We don't have enough purchase history to recommend yet. Place an order first!",
        }
    category_counts: dict[str, int] = {}
    for o in orders:
        cat = (o.get("category") or "").strip()
        if cat:
            category_counts[cat] = category_counts.get(cat, 0) + 1
    most_common_category = max(category_counts, key=category_counts.get) if category_counts else ""
    if not most_common_category:
        return {"source": "internal_store", "products": [], "summary": "We don't have enough data to suggest products."}
    not_purchased = get_products_not_purchased(uid)
    in_category = [p for p in not_purchased if (p.get("category") or "").strip() == most_common_category]
    top = in_category[:2]
    if not top:
        return {
            "source": "internal_store",
            "products": [],
            "summary": f"Based on your history in {most_common_category}, you've already tried our offerings there. We'll have more soon!",
        }
    products = [{"name": p["name"], "price": p["price"], "category": p["category"]} for p in top]
    return {
        "source": "internal_store",
        "products": products,
        "summary": f"Based on your purchase history in {most_common_category}, here are suggestions from our store.",
    }
