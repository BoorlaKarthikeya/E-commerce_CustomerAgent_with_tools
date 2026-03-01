# Step 07: RAG and policy (Phase 2) – embeddings, policy store, validation, policy_query

**Logged:** 2026-02-27

## Goal

Phase 2 adds: **embedding provider abstraction** (YAML-configurable), **RAG-based policy retrieval**, **policy validation** in the order_action flow, and a **policy_query** intent. Ollama embeddings by default; provider can be switched via YAML.

## What was done

### 1. Embedding module (`app/embeddings/`)

- **base.py** – `EmbeddingProvider` abstract class with `embed(text: str) -> list[float]`.
- **ollama_provider.py** – Calls Ollama `POST /api/embed` (model + input); default model `nomic-embed-text`; logging.
- **openai_provider.py** – Placeholder (raises `NotImplementedError`).
- **client.py** – `EmbeddingClient` loads `active_provider` and `providers` from YAML; `embed(text)` delegates to the active provider.
- **embeddings.yaml** – `active_provider: "ollama"`, `providers.ollama` (model, base_url), `providers.openai` placeholder. Switching provider = only YAML change.

### 2. Policy store (`app/rag/policy_store.py`)

- **POLICIES** – Static list of 2–3 product/order policies (id, order_id, product, text). Used as RAG source.

### 3. Retriever (`app/rag/retriever.py`)

- **PolicyRetriever** – In `__init_`_, embeds all policy texts via `EmbeddingClient`, stores vectors in memory.
- **retrieve_policy(query: str) -> dict** – Embeds query, cosine similarity (manual) vs stored vectors, returns best-matching policy dict.
- **RAG debug logging** – Every call logs at DEBUG: `rag_request input query=...` and `rag_request output policy_id=... order_id=... product=... score=... text=...`. Set `LOG_LEVEL=DEBUG` to see.

### 4. Policy validation node (`app/graph/nodes/chat/policy_validation.py`)

- Uses `selected_order_id`; builds query `"order {id} refund policy"`; calls `retrieve_policy(query)`.
- Writes `policy_text` and `policy_allowed` to state. Rule: `policy_allowed = "7 days" in policy_text.lower()`.
- Logs event `policy_checked`.

### 5. ChatState and decision/execution

- **ChatState** – Added `policy_text`, `policy_allowed`.
- **Decision node** – If fraud high → manual_review; else if not policy_allowed → deny_request; else → allowed.
- **Execution node** – `allowed` → success; `deny_request` → policy-denied message; else → manual review.

### 6. Order action branch

- **order_action** → **fraud** → **policy_validation** → **decision** → **execution** → END.

### 7. Policy query intent and node

- **Intent router** – New intent **policy_query** (user asks about refund/return/cancel policy). Prompt and parsing updated.
- **policy_query_node** – Retrieves policy via `retrieve_policy(user_message)`, calls LLM with policy as context, sets `state["response"]`.
- **Graph** – Branch: intent_router → **policy_query** → END.

## RAG debug logs

Set `LOG_LEVEL=DEBUG` (e.g. in `.env`) to see for every RAG request:

- **Input:** `rag_request input query='...'`
- **Output:** `rag_request output policy_id=... order_id=... product=... score=... text='...'`

## Files touched/added

- `app/embeddings/` – base, ollama_provider, openai_provider, client, embeddings.yaml, **init**.py.
- `app/rag/` – policy_store.py, retriever.py, **init**.py.
- `app/graph/state.py` – policy_text, policy_allowed.
- `app/graph/nodes/chat/` – policy_validation.py, policy_query.py; chat_decision.py, chat_execution.py updated.
- `app/graph/nodes/chat/intent_router.py` – policy_query intent.
- `app/graph/builder.py` – policy_validation in order_action branch; policy_query node and edge.

## How to run

- Ensure Ollama is running and `nomic-embed-text` is available: `ollama pull nomic-embed-text`.
- Run chat as before; `policy_query` and order_action paths now use RAG and policy validation.

