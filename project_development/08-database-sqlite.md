# Step 08: SQLite + SQLAlchemy database with seed and repositories

**Logged:** 2026-02-27

## Goal

Replace mock identity/orders with a **real SQLite database** using SQLAlchemy ORM: models, session, seed data, and repositories. Graph nodes call **repository functions only** (no direct SQLAlchemy in nodes). Tables auto-create and seed runs on startup if DB is empty.

## What was done

### 1. DB structure

- **app/db/models.py** – `User` (id, email unique, phone, created_at), `Product` (id, name, category, price), `Order` (id, user_id FK, product_id FK, status, created_at). Relationships: `User.orders`, `Order.product`.
- **app/db/session.py** – Engine with `sqlite:///<project_root>/app.db`, `SessionLocal`, `get_db()` generator, `create_tables()`.
- **app/db/seed.py** – `seed_database()`: creates tables, then if no users exist seeds 2 users, 4 products, 5 orders (see below). Idempotent: skips seed if DB already has data.
- **app/db/repositories/** – `user_repo.get_user_by_email(email)`, `order_repo.get_orders_by_user(user_id)`, `get_order_by_id(order_id)`, `update_order_status(order_id, status)`, `product_repo.get_product_by_id(product_id)`. Repos use `SessionLocal()` internally; nodes never touch SQLAlchemy.

### 2. Seed data (demo scenarios)

- **Users:** [karthik@gmail.com](mailto:karthik@gmail.com), [user2@gmail.com](mailto:user2@gmail.com) (with optional phone).
- **Products:** Laptop (Electronics), Headphones (Electronics), Shoes (Fashion), Backpack (Accessories).
- **Orders:**
  - 101 – karthik, Laptop, **in_transit** (Scenario 1: successful cancel; policy allows).
  - 102 – karthik, Headphones, **delivered** (Scenario 2: policy may deny e.g. outside window).
  - 999 – karthik, Backpack, **in_transit** (Scenario 3: MockFraudStrategy returns high → manual review).
  - 201 – user2, Shoes, delivered.
  - 202 – user2, Laptop, cancelled.

### 3. Startup

- **main.py** – Calls `seed_database()` before building the graph so `app.db` exists and is seeded on first run.

### 4. Node changes (repos only, no SQLAlchemy in graph)

- **identity_node** – Extracts email; calls `get_user_by_email(email)` and `get_orders_by_user(user_id)`; sets `user_id` (str), `orders` (list of dicts with order_id, status, product_name).
- **summarize_orders_node** – Still reads `state["orders"]`; now includes `product_name` in each line when present.
- **order_action_node** – Extracts order_id with pattern `100–199` or `999`; calls `get_order_by_id(order_id)` and verifies `order["user_id"] == state["user_id"]`; sets `selected_order_id` only if order exists and is owned; otherwise `""`. If user not identified, leaves `selected_order_id` empty.
- **chat_execution_node** – When `selected_order_id` is empty, returns message asking user to identify and specify a valid order.

### 5. Fraud demo

- **MockFraudStrategy** – If `params["selected_order_id"] == "999"`, returns `fraud_probability=0.95`, `fraud_risk_level="high"` so order 999 always goes to manual review.
- **policy_store** – Added policy for order 999 (Backpack, 7 days refund) so RAG has a policy for that order.

### 6. Design rule

Graph nodes **do not** import SQLAlchemy or hold a DB session; they only call repository functions. Repositories own the session lifecycle.

## Files touched/added

- **New:** `app/db/` – models.py, session.py, seed.py, **init**.py; repositories/**init**.py, user_repo.py, order_repo.py, product_repo.py.
- **Modified:** `app/main.py` (seed_database on startup), `app/graph/nodes/chat/identity.py`, `summarize_orders.py`, `order_action.py`, `chat_execution.py`; `app/fraud/mock_strategy.py`; `app/rag/policy_store.py`; `.gitignore` (app.db).

## How to run

From project root:

```bash
uv run python app/main.py
```

First run creates `app.db` in project root and seeds it. Subsequent runs skip seed if users already exist.

## Steps to test

See **SUMMARY.md** § “Steps to test the DB and demo scenarios”.