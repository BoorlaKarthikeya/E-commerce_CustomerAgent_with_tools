"""Order repository: by user, by id, update status. No SQLAlchemy in graph nodes."""

from typing import Any

from sqlalchemy.orm import joinedload

from app.db.models import Order
from app.db.session import SessionLocal


def _order_to_dict(order: Order) -> dict[str, Any]:
    created_at = order.created_at
    order_date = created_at.strftime("%Y-%m-%d") if created_at else ""
    price = order.product.price if order.product else None
    return {
        "order_id": str(order.id),
        "user_id": str(order.user_id),
        "product_id": order.product_id,
        "status": order.status,
        "product_name": order.product.name if order.product else "",
        "category": order.product.category if order.product else "",
        "price": float(price) if price is not None else None,
        "order_date": order_date,
        "created_at": created_at.isoformat() if created_at else "",
    }


def get_orders_by_user(user_id: str | int) -> list[dict[str, Any]]:
    """Return list of order dicts (order_id, status, product_name) for the user."""
    db = SessionLocal()
    try:
        uid = int(user_id) if isinstance(user_id, str) and user_id.isdigit() else user_id
        orders = db.query(Order).options(joinedload(Order.product)).filter(Order.user_id == uid).order_by(Order.id).all()
        return [_order_to_dict(o) for o in orders]
    finally:
        db.close()


def get_order_by_id(order_id: str | int) -> dict[str, Any] | None:
    """Return order dict with user_id, product info, status if found; else None."""
    db = SessionLocal()
    try:
        oid = int(order_id) if isinstance(order_id, str) and order_id.isdigit() else order_id
        order = db.query(Order).options(joinedload(Order.product)).filter(Order.id == oid).first()
        if order is None:
            return None
        return _order_to_dict(order)
    finally:
        db.close()


def update_order_status(order_id: str | int, status: str) -> bool:
    """Update order status; return True if updated."""
    db = SessionLocal()
    try:
        oid = int(order_id) if isinstance(order_id, str) and order_id.isdigit() else order_id
        order = db.query(Order).filter(Order.id == oid).first()
        if order is None:
            return False
        order.status = status
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.close()
