# Step 09: Internal recommendation logic (SQLite, no MCP)

**Logged:** 2026-02-27

## Goal

Add **recommendation** intent and node: suggest products from the real SQLite DB. Case A — “similar to order X”; Case B — “suggest something for me” from purchase history. Repository-only; no SQLAlchemy in nodes.

## What was done

### 1. New intent: recommendation

- **intent_router** – Added **recommendation** to the LLM prompt and to keyword checks. Triggered when the message contains any of: **recommend**, **suggest**, **similar**, **buy** (or LLM returns “recommendation”).

### 2. product_repo extensions

- **get_products_by_category(category: str) -> list[dict]** – Returns all products in that category (id, name, category, price).
- **get_products_not_purchased(user_id: int | str) -> list[dict]** – Returns products the user has never ordered (uses Order table to get purchased product_ids, then Product where id not in that set).

### 3. order_repo

- **Order dict** – Added **category** (from `order.product.category`) so recommendation can use “most common category” without extra lookups.

### 4. recommendation_node

**File:** `app/graph/nodes/chat/recommendation.py`

- **Case A — User mentions order_id** (e.g. “Recommend something similar to order 101”):  
  - Resolve order via `get_order_by_id(order_id)`; verify it belongs to current user.  
  - Get category from order (and product name).  
  - `get_products_by_category(category)`; exclude the order’s product and any already purchased by the user; take **top 2**.  
  - Response: “Since you purchased {product_name} ({category}), you might also like: …” with product list (Name ($price)).

- **Case B — General** (e.g. “Suggest something for me”):  
  - Get user’s orders via `get_orders_by_user(user_id)`; compute **most common category**.  
  - `get_products_not_purchased(user_id)`; filter to that category; take up to 2.  
  - Response: “Based on your purchase history in {category}, you might like: …”

- Requires **user_id** in state (user must have identified first); otherwise asks to share email. Uses **repositories only** (no SQLAlchemy in the node).

### 5. Graph builder

- New branch: **intent_router** → **recommendation** → END.  
- Added `recommendation` node and conditional edge for intent `"recommendation"`.

### 6. Seed

- Added **Wireless Mouse** (Electronics, $29.99) so “similar to order 101” (Laptop) can suggest at least one other Electronics product (e.g. Wireless Mouse) that karthik hasn’t purchased. Seed log updated to “5 products”.

## Files touched/added

- **New:** `app/graph/nodes/chat/recommendation.py`.
- **Modified:** `app/graph/nodes/chat/intent_router.py` (recommendation intent); `app/db/repositories/product_repo.py` (get_products_by_category, get_products_not_purchased); `app/db/repositories/order_repo.py` (category in order dict); `app/db/repositories/__init__.py` (exports); `app/db/seed.py` (Wireless Mouse, 5 products); `app/graph/nodes/chat/__init__.py`; `app/graph/builder.py`.

## Steps to verify

See **SUMMARY.md** § “Steps to verify recommendation”.
