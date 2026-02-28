"""Product repository: lookup by id, by category, not purchased. No SQLAlchemy in graph nodes."""

from typing import Any

from app.db.models import Order, Product
from app.db.session import SessionLocal


def _product_to_dict(product: Product) -> dict[str, Any]:
    return {
        "id": product.id,
        "name": product.name,
        "category": product.category,
        "price": product.price,
    }


def get_product_by_id(product_id: int) -> dict[str, Any] | None:
    """Return product dict with id, name, category, price if found; else None."""
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            return None
        return _product_to_dict(product)
    finally:
        db.close()


def get_products_by_category(category: str) -> list[dict[str, Any]]:
    """Return list of product dicts (id, name, category, price) in the given category."""
    if not (category or "").strip():
        return []
    db = SessionLocal()
    try:
        products = (
            db.query(Product)
            .filter(Product.category == category.strip())
            .order_by(Product.id)
            .all()
        )
        return [_product_to_dict(p) for p in products]
    finally:
        db.close()


def get_products_not_purchased(user_id: int | str) -> list[dict[str, Any]]:
    """Return product dicts the user has not purchased (no order for that product)."""
    db = SessionLocal()
    try:
        uid = int(user_id) if isinstance(user_id, str) and str(user_id).isdigit() else user_id
        purchased_ids = {
            row[0]
            for row in db.query(Order.product_id).filter(Order.user_id == uid).distinct().all()
        }
        if not purchased_ids:
            products = db.query(Product).order_by(Product.id).all()
        else:
            products = db.query(Product).filter(~Product.id.in_(purchased_ids)).order_by(Product.id).all()
        return [_product_to_dict(p) for p in products]
    finally:
        db.close()
