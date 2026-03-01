# Step 06: Chat agent (Phase 1) – multi-turn agent

**Logged:** 2026-02-28

## Goal

Upgrade the escalation workflow into a **chat-style, multi-turn agent** using LangGraph. Phase 1: identity handling, order fetching, order summary, order action flow (refund/cancel), fraud + decision + execution. State persists between turns. No RAG or recommendations yet.

## What was done

### 1. ChatState (`app/graph/state.py`)

- **ChatState** TypedDict (total=False) with: `trace_id`, `user_message`, `email`, `user_id`, `orders`, `selected_order_id`, `intent`, `fraud_probability`, `fraud_risk_level`, `decision`, `execution_status`, `response`.
- **EscalationState** kept for the original linear graph.

### 2. Intent router node (`app/graph/nodes/chat/intent_router.py`)

- Uses LLM to classify `user_message` into one of: **identity**, **show_orders**, **order_action**, **unknown**.
- Returns state update `{"intent": ...}`.
- Logs `intent_routed` with trace_id and intent.

### 3. Identity node (`app/graph/nodes/chat/identity.py`)

- Extracts email from `user_message` via regex.
- Simulates DB lookup: sets `user_id` (derived from email), `orders` to mock list `[{"order_id": "101", "status": "in_transit"}, {"order_id": "102", "status": "delivered"}]`.
- Returns `email`, `user_id`, `orders`.

### 4. Summarize orders node (`app/graph/nodes/chat/summarize_orders.py`)

- Builds response string: `"Here are your current orders:\n101 (in_transit)\n102 (delivered)"` (or "You have no orders on file..." if orders empty).
- Sets `state["response"]`.

### 5. Order action node (`app/graph/nodes/chat/order_action.py`)

- Extracts order_id from `user_message` (e.g. "101") via regex.
- Sets `selected_order_id`.

### 6. Chat fraud node (`app/graph/nodes/chat/chat_fraud.py`)

- Reuses **FraudService** (pluggable strategy); works with ChatState.
- Params: `user_id`, `selected_order_id`, `user_message`.
- Returns `fraud_probability`, `fraud_risk_level`; logs `fraud_scoring`.

### 7. Chat decision node (`app/graph/nodes/chat/chat_decision.py`)

- If `fraud_risk_level == "high"` → `decision = "manual_review"`.
- Else → `decision = "allowed"`.

### 8. Chat execution node (`app/graph/nodes/chat/chat_execution.py`)

- If **allowed:** `response = "Your order {selected_order_id} has been successfully cancelled."`
- Else: `response = "Your request requires manual review due to risk assessment."`
- Sets `state["response"]` and `execution_status`.

### 9. Unknown intent node (`app/graph/nodes/chat/unknown_intent.py`)

- Sets `response` to a short help message and routes to END.

### 10. Chat graph builder (`app/graph/builder.py`)

- **get_chat_graph(config_path)** builds a StateGraph(ChatState).
- **Flow:**  
  - START → **intent_router**  
  - **intent_router** → conditional edges by `state["intent"]`:  
    - **identity** → identity → **summarize_orders** → END  
    - **show_orders** → **summarize_orders** → END  
    - **order_action** → **order_action** → **fraud** → **decision** → **execution** → END  
    - **unknown** → **unknown_intent** → END  
- State is persisted between turns by passing the same state dict into each `graph.invoke(state)`.

### 11. main.py

- **Chat loop:** `while True`: read `user_input`, set `state["user_message"]`, `state = graph.invoke(state)`, print `state["response"]`.
- Initial state includes all ChatState keys (empty/default).
- State is reused each turn so identity, orders, etc. persist.
- Empty line or Ctrl+C exits; logs `application_ended`.

## How to run

```bash
uv run python app/main.py
```

Then in the terminal:

- **User:** `My email is karthik@gmail.com`  
  **Agent:** Here are your current orders: 101 (in_transit), 102 (delivered)

- **User:** `Cancel order 101`  
  **Agent:** Your order 101 has been successfully cancelled. (or manual review message if fraud is high)

## Files touched/added

- `app/graph/state.py` – ChatState added.
- `app/graph/nodes/chat/` – intent_router, identity, summarize_orders, order_action, unknown_intent, chat_fraud, chat_decision, chat_execution.
- `app/graph/builder.py` – get_chat_graph() with conditional edges.
- `app/graph/__init__.py` – export get_chat_graph, ChatState.
- `app/main.py` – chat loop and state persistence.

## Design notes

- **Identity** path always goes through **summarize_orders** so the user immediately sees orders after giving email.
- **show_orders** goes straight to **summarize_orders** (uses existing state; if no identity yet, orders may be empty).
- **order_action** path: order_action → fraud → decision → execution; execution writes the final **response**.
- Fraud strategy remains config-driven (e.g. mock vs ML) via `app/fraud/fraud_config.yaml`; no graph changes when switching.
