"""Seed database with users, products, and orders for demo scenarios."""

import logging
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
        # Products (more variety for recommendations — user has 6 orders, so need unpurchased options)
        p1 = Product(name="Laptop", category="Electronics", price=999.99)
        p2 = Product(name="Headphones", category="Electronics", price=149.99)
        p3 = Product(name="Shoes", category="Fashion", price=89.99)
        p4 = Product(name="Backpack", category="Accessories", price=59.99)
        p5 = Product(name="Wireless Mouse", category="Electronics", price=29.99)
        p6 = Product(name="Phone Case", category="Accessories", price=24.99)
        p7 = Product(name="Laptop Stand", category="Electronics", price=49.99)
        p8 = Product(name="USB-C Hub", category="Electronics", price=39.99)
        p9 = Product(name="Mechanical Keyboard", category="Electronics", price=129.99)
        p10 = Product(name="Webcam", category="Electronics", price=79.99)
        p11 = Product(name="Laptop Sleeve", category="Accessories", price=34.99)
        p12 = Product(name="Cable Organizer", category="Accessories", price=19.99)
        p13 = Product(name="T-Shirt", category="Fashion", price=24.99)
        p14 = Product(name="Belt", category="Fashion", price=45.99)
        db.add_all([p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14])
        db.flush()
        # Orders for karthik@gmail.com (u1): 6 orders
        # 101: in_transit, cancel allowed
        # 102: delivered, policy strict (cancel when in_transit only)
        # 103: delivered, Phone Case — policy allows cancel when delivered (successful)
        # 104: in_transit
        # 105: delivered
        # 999: in_transit, fraud manual review
        o101 = Order(id=101, user_id=u1.id, product_id=p1.id, status="in_transit")
        o102 = Order(id=102, user_id=u1.id, product_id=p2.id, status="delivered")
        o103 = Order(id=103, user_id=u1.id, product_id=p6.id, status="delivered")
        o104 = Order(id=104, user_id=u1.id, product_id=p5.id, status="in_transit")
        o105 = Order(id=105, user_id=u1.id, product_id=p3.id, status="delivered")
        o999 = Order(id=999, user_id=u1.id, product_id=p4.id, status="in_transit")
        o201 = Order(id=201, user_id=u2.id, product_id=p3.id, status="delivered")
        o202 = Order(id=202, user_id=u2.id, product_id=p1.id, status="cancelled")
        db.add_all([o101, o102, o103, o104, o105, o999, o201, o202])
        db.commit()
        logger.info("Database seeded: 2 users, 14 products, 8 orders.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
