# Streamlit UI – chat interface, persistence, progress

**Date:** 2026-02-28

## Overview

A Streamlit app (`app/streamlit_app.py`) provides a web UI for the chat agent. It supports persistent chat history, full conversation context at each LLM call, and live progress when tools are invoked.

## Run

```bash
uv run streamlit run app/streamlit_app.py
```

Opens in the browser at http://localhost:8501 (default).

## Features

### 1. Chat interface

- Chat-style layout with `st.chat_message` and `st.chat_input`
- User and assistant messages rendered in sequence
- Session state holds `messages` for the current conversation

### 2. Persistent chat history

- **Save:** Each exchange is saved to `data/chats/{id}.json` (created/updated after each turn)
- **Load:** Sidebar lists previous chats (by date); click to load
- **New chat:** Sidebar "➕ New chat" clears and starts fresh
- Chats stored as `{ "created_at": "...", "messages": [{ "role", "content" }, ...] }`

### 3. Full chat history at each LLM call

- **ChatState** includes `chat_history`: list of `{ "role": "user"|"assistant", "content": str }`
- Passed to the graph on each invoke (history before the current user message)
- **intent_router:** Uses last 6 turns for context
- **policy_query:** Uses last 10 turns for context
- **reasoning_node:** Uses last 10 turns for context (converted to LangChain HumanMessage/AIMessage)

### 4. Tool progress in UI

- **progress_queue:** Passed via `config={"configurable": {"progress_queue": q}}`
- **reasoning_node:** Puts `{"stage": "tool_call", "tool": name}` on the queue before each tool invoke
- **Streamlit:** Runs the graph in a thread; main thread reads the queue and updates a status caption
- User sees "**Calling tool:** `get_internal_recommendations`" or "**Calling tool:** `tavily_search`" while processing

## Implementation details

- **Graph invoke:** `graph.invoke(state, config=config)` in a background thread
- **State:** Includes `chat_history` (prior turns), `user_message` (current), plus `email`, `user_id`, `orders` from session
- **Session state:** `user_id`, `email`, `orders` updated from graph output for multi-turn continuity
- **Data dir:** `data/chats/` (added to `.gitignore`)

## Dependencies

- `streamlit>=1.28` in `pyproject.toml`

## Files

- `app/streamlit_app.py` – Streamlit app
- `app/graph/state.py` – `chat_history` in ChatState
- `app/graph/nodes/chat/intent_router.py` – uses chat_history
- `app/graph/nodes/chat/policy_query.py` – uses chat_history
- `app/graph/nodes/chat/reasoning.py` – uses chat_history; emits tool progress to queue
- `app/graph/builder.py` – reasoning node receives config for progress_queue
