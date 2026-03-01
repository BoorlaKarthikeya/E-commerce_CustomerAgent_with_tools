# Customer Escalation AI — Architecture

> **Purpose:** This document describes the enterprise-grade agent architecture for diagram generation. Use it with Gemini (or similar) to produce accurate architecture diagrams.

---

## Diagram Generation Prompt (for Gemini)

When generating an architecture diagram from this document:

1. **Use four horizontal layers** (top to bottom): Presentation → Orchestration → Data & Services → Configuration & State
2. **Show explicit edges** between components across layers (e.g., Streamlit → `graph.invoke(state)`, `intent_router` → `order_action`)
3. **Label nodes with their code names** (e.g., `intent_router`, `response_formatter`, `policy_query`)
4. **Use dashed lines** for observability/tracing and config dependencies
5. **Group related nodes** within each layer (e.g., all LangGraph nodes in Orchestration)
6. **Include the shared entry point** `graph.invoke(state)` where both UIs converge

---

## 1. Presentation Layer

User-facing interfaces that invoke the same orchestration entry point.

| Component | Description | Entry Point |
|-----------|-------------|-------------|
| **Streamlit Web UI** | Chat interface, state persistence (JSON in `data/chats/`), tool progress display | `graph.invoke(state)` |
| **CLI (main.py)** | Terminal I/O, interactive chat loop | `graph.invoke(state)` |

**Files:**
- `app/streamlit_app.py` — Streamlit app
- `app/main.py` — CLI entry point

**Flow:** Both UIs call `get_chat_graph(config_path)` → `graph.invoke(state)` with `ChatState`.

---

## 2. Orchestration Layer (LangGraph Core)

Stateful orchestrator built with LangGraph. Entry: `START` → `intent_router`.

### Graph Structure

```
START
  └─► intent_router
        ├─► identity          → summarize_orders → response_formatter → END
        ├─► show_orders       → summarize_orders → response_formatter → END
        ├─► order_action      → fraud → policy_validation → decision → execution → response_formatter → END
        ├─► policy_query      → response_formatter → END
        ├─► reasoning         → response_formatter → END
        ├─► unknown           → unknown_intent_check
        │                         ├─► reasoning (if tools_can_handle)
        │                         └─► response_formatter
        └─► recommendation / price_compare → reasoning → response_formatter → END
```

### Nodes

| Node | Purpose | File |
|------|---------|------|
| `intent_router` | Classifies user intent; routes to identity, show_orders, order_action, policy_query, reasoning, unknown | `app/graph/nodes/chat/intent_router.py` |
| `identity` | Resolves user by email, loads orders | `app/graph/nodes/chat/identity.py` |
| `summarize_orders` | Summarizes user's orders for display | `app/graph/nodes/chat/summarize_orders.py` |
| `order_action` | Parses cancel/refund intent, selects order | `app/graph/nodes/chat/order_action.py` |
| `fraud` | Fraud scoring; updates `fraud_probability`, `fraud_risk_level` | `app/graph/nodes/chat/chat_fraud.py` |
| `policy_validation` | Validates request against policy via RAG | `app/graph/nodes/chat/policy_validation.py` |
| `decision` | Approve/deny based on fraud + policy | `app/graph/nodes/chat/chat_decision.py` |
| `execution` | Executes order action (cancel/refund) | `app/graph/nodes/chat/chat_execution.py` |
| `policy_query` | RAG retrieval for policy questions | `app/graph/nodes/chat/policy_query.py` |
| `reasoning` | Tool-call loop; uses Config-driven Tool Platform + LLM | `app/graph/nodes/chat/reasoning.py` |
| `unknown_intent_check` | Checks if tools can handle unknown intent | `app/graph/nodes/chat/unknown_intent_check.py` |
| `response_formatter` | Formats final response (Markdown) | `app/graph/nodes/chat/response_formatter.py` |

### Observability

- **Trace ID:** Generated at request start (`app/observability/tracing.py`)
- **Logging:** Structured logs via `app/observability/logger.py`
- **Scope:** `reasoning`, `policy_query`, `unknown_intent_check` (and others) use trace_id for correlation

**Builder:** `app/graph/builder.py` — `get_chat_graph(config_path)`

---

## 3. Data & Services Layer

Backend services consumed by orchestration nodes.

| Service | Purpose | Consumed By | File(s) |
|---------|---------|-------------|---------|
| **RAG (Policy Retrieval)** | Policy store, embeddings (cosine similarity) | `policy_query`, `policy_validation` | `app/rag/`, `app/embeddings/` |
| **Database (SQLite)** | User, Product, Order repositories | `identity`, `order_action`, `fraud`, `decision`, `execution` | `app/db/` |
| **Fraud Scoring** | Pluggable strategy (mock, ML) | `fraud` | `app/fraud/` |
| **Config-driven Tool Platform** | Tool loader, registry (`tools_config.json`), MCP client, Python tools | `reasoning` | `app/tool_platform/` |
| **AI LLM Layer** | Ollama, OpenAI, Gemini, Grok (configurable via YAML) | `intent_router`, `policy_query`, `reasoning`, `unknown_intent_check`, `response_formatter` | `app/llm/` |

### Tool Platform Flow

```
reasoning node
  → ToolLoader (loads tools_config.json)
  → ToolRegistry (MCP + python_tools)
  → LangChain model with tools bound
  → LLM (Ollama/OpenAI/Gemini/Grok)
```

---

## 4. Configuration & State Layer

### ChatState (TypedDict)

State carried through the chat graph. Defined in `app/graph/state.py`.

| Field | Type | Description |
|-------|------|-------------|
| `trace_id` | str | Request correlation ID |
| `user_message` | str | Current user input |
| `chat_history` | list | Full conversation context |
| `email` | str | User email (from identity) |
| `user_id` | str | Resolved user ID |
| `orders` | list | User's orders |
| `selected_order_id` | str | Order for action |
| `intent` | str | Routed intent |
| `fraud_probability` | float | From fraud node |
| `fraud_risk_level` | str | low/medium/high |
| `decision` | str | approve/deny |
| `execution_status` | str | From execution |
| `response` | dict | Raw LLM response |
| `formatted_response` | str | Final output |
| `policy_text`, `policy_allowed`, `policy_reason` | — | From policy_validation |
| `tools_can_handle` | bool | From unknown_intent_check |

### Configuration Files

| File | Purpose |
|------|---------|
| `app/config/llm.yaml` | Active LLM provider, model names, temperature |
| `app/config/tools_config.json` | Tool registry: MCP servers, python_tools |
| `app/config/embeddings.yaml` | Embedding provider for RAG (via embeddings client) |
| `.env` / `app/config/env.py` | LOG_LEVEL, API keys (OPENAI_API_KEY, GOOGLE_API_KEY, etc.) |

### Directory Structure (Key Paths)

```
app/
  main.py              # CLI entry
  streamlit_app.py     # Web UI
  config/
    llm.yaml
    tools_config.json
    env.py
  graph/
    builder.py         # get_chat_graph, get_graph (escalation)
    state.py           # ChatState, EscalationState
    nodes/
      chat/            # All chat graph nodes
  llm/                 # LLM providers
  db/                  # SQLite, repositories
  rag/                 # Policy store, retriever
  tools/               # Python tool runtimes
  tool_platform/       # Registry, loader, MCP client
  fraud/               # Fraud scoring
  embeddings/          # Embedding providers
  observability/       # Tracing, logging
```

---

## Cross-Layer Relationships (for Diagram Edges)

| From | To | Relationship |
|------|-----|--------------|
| Streamlit, CLI | `graph.invoke(state)` | Entry point |
| `intent_router` | identity, show_orders, order_action, policy_query, reasoning, unknown_intent_check | Conditional routing |
| `order_action` | Database | User/Order lookup |
| `fraud` | Database, Fraud Scoring | Order + risk |
| `policy_validation`, `policy_query` | RAG | Policy retrieval |
| `reasoning` | Tool Platform, LLM | Tool-call loop |
| `unknown_intent_check` | reasoning or response_formatter | Conditional |
| summarize_orders, reasoning, unknown_intent_check | `response_formatter` | Output |
| Tool Platform | tools_config.json | Config load |
| LLM Client | llm.yaml | Config load |

---

## Escalation Graph (Separate Workflow)

A simpler linear workflow for ticket escalation (not the main chat agent):

```
START → triage → fraud → decision → execution → END
```

**State:** `EscalationState` (ticket_id, customer_message, issue_type, fraud_probability, decision, etc.)  
**Builder:** `get_graph(config_path)` in `app/graph/builder.py`

---

*Last updated to match the four-layer architecture diagram. Use this document as the source of truth for generating diagrams with Gemini.*
