# Demo Plan

A curated demo plan with mock data, tool configuration changes, and step-by-step commands to showcase: order management (check, cancel in-transit, cancel delivered, fraud denial), internal-only recommendations, Tavily web search, and expense tracker integration.

## Architecture Overview

```mermaid
flowchart TB
    subgraph DemoFlow [Demo Flow]
        A[1. Check Orders] --> B[2. Check Refund Policy]
        B --> C[3. Cancel In-Transit]
        C --> D[4. Cancel Delivered Success]
        D --> E[5. Cancel Delivered Denied]
        E --> F[6. Fraud Manual Review]
        F --> G[7. Internal Recommendations]
        G --> H[8. Enable Tavily]
        H --> I[9. Web Recommendations]
        I --> J[10. Enable Expense Tracker]
        J --> K[11. Add Orders to Expense]
    end
```

---

## Prerequisites

- **LLM**: Ollama running locally with `gpt-oss:20b` (or set `active_provider` in [app/config/llm.yaml](../app/config/llm.yaml) to `openai`/`gemini` with API key)
- **Expense Tracker MCP**: Must run on `http://localhost:8000` and expose `add_expense` (or equivalent) for Step 11. If unavailable, skip that step or use a mock.
- **Tavily** (Step 8): `TAVILY_API_KEY` in `.env` when enabling Tavily

---

## Part 1: Initial Setup

### 1.1 Create Demo Tools Config (No Tavily, No Expense Tracker)

Create or edit [app/config/tools_config.json](../app/config/tools_config.json) so that only `get_internal_recommendations` is enabled:

```json
{
  "mcp_servers": [
    {"name": "expense_tracker", "base_url": "http://localhost:8000", "enabled": false}
  ],
  "python_tools": [
    {"name": "get_internal_recommendations", "enabled": true, ...},
    {"name": "tavily_search", "enabled": false, ...}
  ]
}
```

### 1.2 Seed Demo Data

The existing seed in [app/db/seed.py](../app/db/seed.py) provides the right structure. Ensure it matches:

| User      | Email               | Orders                                                                                                                                                                   |
| --------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Demo user | `karthik@gmail.com` | 101 (Laptop, in_transit), 102 (Headphones, delivered), 103 (Phone Case, delivered), 104 (Wireless Mouse, in_transit), 105 (Shoes, delivered), 999 (Backpack, in_transit) |

- **Order 101**: Laptop, in_transit — policy allows cancel
- **Order 102**: Headphones, delivered — policy disallows cancel (only "cancel when in_transit")
- **Order 103**: Phone Case, delivered — policy allows cancel when delivered (successful cancellation)
- **Order 104**: Wireless Mouse, in_transit
- **Order 105**: Shoes, delivered
- **Order 999**: Backpack, in_transit — [MockFraudStrategy](../app/fraud/mock_strategy.py) returns high fraud (0.95) → manual_review

### 1.3 Reset Database (Fresh Demo)

```bash
rm -f *.db
```

---

## Part 2: Demo Script (Step-by-Step)

### Start the Application

**Option A — Streamlit (recommended):**

```bash
uv run streamlit run app/streamlit_app.py
```

**Option B — CLI:**

```bash
uv run python app/main.py
```

---

### Step 1: Identity + Check Orders

**User message:** `I am karthik@gmail.com`

**Expected**: Identity extracts email, loads orders, routes to summarize_orders. Response lists orders 101, 102, 103, 104, 105, 999 with status and product names. **Important:** Identity must run first so `user_id` and `orders` are set for subsequent cancel/recommendation steps.

---

### Step 2: Check Refund Policy (Before Cancelling)

**User message:** `What is the refund policy for order 103?`

**Expected**: Routes to `policy_query` intent. RAG retrieves Phone Case policy. Response explains: "Cancel or refund when in_transit or when delivered within 30 days. No restocking fee."

---

### Step 3: Cancel Order In-Transit (Success)

**User message:** `Cancel order 101`

**Expected**: Order 101 (Laptop, in_transit) → policy allows → decision `allowed` → execution updates status to `refund_successful`. Success message.

---

### Step 4: Cancel Order Delivered (Success)

**User message:** `Cancel order 103`

**Expected**: Order 103 (Phone Case, delivered) → policy allows cancel when delivered → decision `allowed` → execution updates status to `refund_initiated`. Success message.

---

### Step 5: Cancel Order Delivered (Policy Denied)

**User message:** `Cancel order 102`

**Expected**: Order 102 (Headphones, delivered). Policy says "Cancel when in_transit" — cancel on delivered is disallowed. `policy_allowed=false` → decision `deny_request`. Empathetic denial with policy reason.

---

### Step 6: Cancel Order — Fraud Manual Review

**User message:** `Cancel order 999`

**Expected**: Order 999 triggers [MockFraudStrategy](../app/fraud/mock_strategy.py) (fraud_probability=0.95, risk=high). Decision `manual_review`. Message that the request needs manual review.

---

### Step 7: Internal-Only Recommendations

**User message:** `Give me product recommendations`

**Expected**: Reasoning node uses only `get_internal_recommendations` (Tavily disabled). Response from internal store based on purchase history.

---

### Step 8: Enable Tavily Search

Edit [app/config/tools_config.json](../app/config/tools_config.json): set `tavily_search` → `"enabled": true`. Ensure `TAVILY_API_KEY` is in `.env`. No restart needed.

---

### Step 9: Web Search Recommendations

**User message:** `Search the web for best laptop deals and give me recommendations`

**Expected**: Reasoning node uses both `get_internal_recommendations` and `tavily_search`. Response includes "From Our Store" and "From Other Websites".

---

### Step 10: Enable Expense Tracker

Edit [app/config/tools_config.json](../app/config/tools_config.json): set `expense_tracker` MCP server → `"enabled": true`. Ensure expense tracker MCP server is running: `http://localhost:8000`.

---

### Step 11: Add Orders to Expense

**User message:** `Add all my orders to my expense tracker`

**Expected**: Reasoning node calls expense tracker tool (e.g. `add_expense`) for each order. Success confirmation.

---

## Quick Reference: Commands

| Phase                  | Command                                           |
| ---------------------- | ------------------------------------------------- |
| **Automated demo**     | `uv run python scripts/run_demo.py --steps 7`     |
| Reset DB               | `rm -f *.db`                                      |
| Start app (Streamlit)  | `uv run streamlit run app/streamlit_app.py`       |
| Start app (CLI)        | `uv run python app/main.py`                       |
| Enable Tavily          | Edit `tools_config.json` → `tavily_search.enabled: true` |
| Enable expense tracker | Edit `tools_config.json` → `expense_tracker.enabled: true` + run MCP server |

---

## How to Test the Complete Feature

### Option A: Automated Demo (Steps 1–7)

```bash
uv run python scripts/run_demo.py --steps 7
```

**Prerequisites:** Ollama running with `gpt-oss:20b` (or set `active_provider` in `llm.yaml`).

**Expected:** All 7 steps pass.

### Option B: Interactive Testing (Streamlit UI)

1. Start: `uv run streamlit run app/streamlit_app.py`
2. Ensure `tools_config.json`: Tavily and expense_tracker disabled for steps 1–7
3. Run steps 1–7 in order (see above). Always identify first: `I am karthik@gmail.com`
4. Steps 8–9 (Tavily): Enable in config, add `TAVILY_API_KEY`, ask: "Search the web for best laptop deals"
5. Steps 10–11 (Expense): Enable in config, start MCP server, ask: "Add all my orders to my expense tracker"
