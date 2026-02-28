"""User repository: lookup by email. No SQLAlchemy in graph nodes."""

from typing import Any

from app.db.models import User
from app.db.session import SessionLocal


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Return user dict with id, email, phone if found; else None."""
    if not (email or "").strip():
        return None
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email.strip()).first()
        if user is None:
            return None
        return {
            "id": user.id,
            "email": user.email,
            "phone": user.phone or "",
        }
    finally:
        db.close()
