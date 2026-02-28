"""Seed database with users, products, and orders for demo scenarios."""

import logging
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Order, Product, User
from app.db.session import SessionLocal, create_tables
from app.observability.logger import get_logger

logger = get_logger(__name__)


def _is_empty(db: Session) -> bool:
    """Return True if no users exist (assume unseeded)."""
    return db.scalar(select(User).limit(1)) is None


def seed_database() -> None:
    """Create tables, then seed users, products, and orders if DB is empty."""
    create_tables()
    db = SessionLocal()
    try:
        if not _is_empty(db):
            logger.info("Database already has data; skipping seed.")
            return
        logger.info("Seeding database...")
        # Users
        u1 = User(email="karthik@gmail.com", phone="+15551234567")
        u2 = User(email="user2@gmail.com", phone="+15559876543")
        db.add_all([u1, u2])
        db.flush()
        # Products
        p1 = Product(name="Laptop", category="Electronics", price=999.99)
        p2 = Product(name="Headphones", category="Electronics", price=149.99)
        p3 = Product(name="Shoes", category="Fashion", price=89.99)
        p4 = Product(name="Backpack", category="Accessories", price=59.99)
        p5 = Product(name="Wireless Mouse", category="Electronics", price=29.99)
        db.add_all([p1, p2, p3, p4, p5])
        db.flush()
        # Orders — Scenario 1: successful cancel (101 in_transit, policy allows)
        # Scenario 2: policy denied (102 delivered, policy strict)
        # Scenario 3: fraud manual review (999 → MockFraudStrategy returns high)
        o101 = Order(id=101, user_id=u1.id, product_id=p1.id, status="in_transit")
        o102 = Order(id=102, user_id=u1.id, product_id=p2.id, status="delivered")
        o999 = Order(id=999, user_id=u1.id, product_id=p4.id, status="in_transit")
        o201 = Order(id=201, user_id=u2.id, product_id=p3.id, status="delivered")
        o202 = Order(id=202, user_id=u2.id, product_id=p1.id, status="cancelled")
        db.add_all([o101, o102, o999, o201, o202])
        db.commit()
        logger.info("Database seeded: 2 users, 5 products, 5 orders.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
