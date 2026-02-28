"""Product repository: lookup by id. No SQLAlchemy in graph nodes."""

from typing import Any

from app.db.models import Product
from app.db.session import SessionLocal


def get_product_by_id(product_id: int) -> dict[str, Any] | None:
    """Return product dict with id, name, category, price if found; else None."""
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if product is None:
            return None
        return {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "price": product.price,
        }
    finally:
        db.close()
