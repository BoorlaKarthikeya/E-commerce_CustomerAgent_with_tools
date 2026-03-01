# Project status – complete summary

**Last updated:** 2026-02-28

This file gives the **current status** of **customer-escalation-ai**: what exists, how it runs, and what is not yet implemented.

---

## 1. What the project is

**customer-escalation-ai** is a **multi-turn chat agent** for customer escalation. It supports:

- **Identity** – user provides email; **real DB** (SQLite + SQLAlchemy) lookup via repos sets user_id and orders.
- **Order summary** – list current orders from DB (order_id, status, product_name).
- **Order actions** – cancel/refund a specific order; **order verified** (exists and belongs to user via repo); then policy validation (RAG) and fraud; allow/deny/manual review.
- **Policy query** – user asks about refund/return/cancel policy; RAG retrieves policy, LLM answers with context.
- **Recommendation** – user says “recommend”, “suggest”, “similar”, or “buy”: **Case A** similar to order (same category, exclude order product and purchased, top 2); **Case B** general (most common category from history, suggest not-yet-purchased). Uses product_repo and order_repo only.
- **Recommendation / Price compare** – intents `recommendation` and `price_compare` route to **reasoning_node**. Tools come from **ToolLoader** only (config-driven: **tool_platform**). No direct MCP or tool imports in reasoning_node. Tool-call loop (MAX_TOOL_CALLS=5); labels "From Our Store:" and "From Other Websites:".
- **Unknown intent** – when intent is `unknown`, **unknown_intent_check** asks the LLM whether available tools can handle the request. If yes → reasoning; if no → static greeting.
- **Fraud** – pluggable strategy (mock: random or demo order 999 → high); used in the order-action path.
- **Decision & execution** – fraud high → manual review; policy not allowed → deny_request; else → allowed. Response includes policy reason when applicable.

State **persists between turns**. **DB**: SQLite `app.db` in project root; tables auto-create; seed on first run. **RAG**: embeddings (YAML), policy store, retriever; DEBUG logs for every RAG request.

---

## 2. Current architecture

| Layer | Location | Purpose |
|-------|----------|---------|
| **Entrypoint** | `app/main.py` | CLI chat loop; `seed_database()` on startup; read user input, invoke chat graph, print `state["response"]`. |
| **Streamlit UI** | `app/streamlit_app.py` | Chat interface; persistent history (data/chats/*.json); full chat_history at each LLM call; "Calling tool: X" progress; sidebar: New chat, Load previous. |
| **Config** | `app/config/` | `llm.yaml` (LLM); **tools_config.json** (mcp_servers + python_tools); `env.py` (loads `.env`). |
| **Prompts** | `app/prompts/` | Single `prompts.json` with all prompts; `get_prompt(name, **kwargs)` for placeholders (e.g. policy_context). |
| **Tool platform** | `app/tool_platform/` | **ToolLoader** (load_all_tools(state)); **ToolRegistry** (loads config, MCP + python_tools); **McpClient** (tools/list, tools/call); **HttpTransport** (session handshake: initialize → notifications/initialized → Mcp-Session-Id for all calls). Default path `/mcp`. No app/mcp. |
| **Tools** | `app/tools/` | **recommendation_tool_runtime**: get_internal_recommendations(user_id, order_id?). **tavily_tool_runtime**: async tavily_search(query). Loaded by registry from tools_config.json (python_tools). |
| **Database** | `app/db/` | SQLite `app.db`; models (User, Product, Order); session (SessionLocal, get_db, create_tables); seed_database(); repositories (user, order, product). Nodes do **not** import SQLAlchemy; they call repos only. |
| **Embeddings** | `app/embeddings/` | EmbeddingProvider (base), Ollama/OpenAI (placeholder), EmbeddingClient; `embeddings.yaml` (active_provider). |
| **RAG** | `app/rag/` | policy_store (POLICIES), PolicyRetriever (embed at init, cosine similarity); `rag_request` input/output at DEBUG. |
| **LLM** | `app/llm/` | Base, client, OpenAI/Ollama providers; message-based API; **get_chat_model()**, **generate_with_tools()** (tool binding); **ToolCall** / **LLMResponse.tool_calls**; debug input/output in base. |
| **Graph** | `app/graph/` | **ChatState** (incl. chat_history, policy_text, policy_allowed, policy_reason); chat graph with conditional edges. |
| **Chat nodes** | `app/graph/nodes/chat/` | intent_router, identity (DB), summarize_orders, order_action, policy_validation, policy_query, **reasoning** (ToolLoader().load_all_tools(state) only; MAX_TOOL_CALLS=5; no hardcoded tool names), **unknown_intent_check** (LLM: can tools handle unknown request? else greeting), chat_fraud, chat_decision, chat_execution. |
| **Legacy graph** | `app/graph/` | **EscalationState**; linear graph via `get_graph()`; not used by main. |
| **Fraud** | `app/fraud/` | FraudStrategy, Mock (order 999 → high), ML placeholder, FraudService, fraud_config.yaml. |
| **Observability** | `app/observability/` | trace_id, structured JSON logging, LOG_LEVEL, LOG_FILE. |
| **Utils** | `app/utils/` | load_yaml(). |

---

## 3. Chat flow (what runs in main)

1. **intent_router** – LLM classifies `user_message` (with last 6 turns of chat_history for context) → `identity` | `show_orders` | `order_action` | `policy_query` | **recommendation** | **price_compare** | `unknown`.
2. **identity** – Extract email; **DB lookup** via get_user_by_email / get_orders_by_user; set user_id, orders.
3. **summarize_orders** – Format orders (from state) into `state["response"]` (identity and show_orders paths); includes product_name when present.
4. **order_action** – Extract order_id (100–199 or 999); **verify** order exists and belongs to user via get_order_by_id; set selected_order_id or "".
5. **fraud** – FraudService.score() → fraud_probability, fraud_risk_level.
6. **policy_validation** – Retrieve policy for selected order (RAG); set policy_text, policy_allowed (e.g. “7 days” → allow).
7. **decision** – fraud high → manual_review; else not policy_allowed → deny_request; else → allowed.
8. **execution** – Set `state["response"]` (success / policy-denied / manual review).
9. **policy_query** – Retrieve policy (RAG), LLM with full chat_history (last 10 turns) + policy context → `state["response"]`.
10. **reasoning** – For intents `recommendation` or `price_compare`, or when unknown_intent_check says tools can handle: bind tools via ToolLoader; uses chat_history (last 10 turns) for context. Tool-call loop: invoke → execute tool_calls (emits progress to configurable progress_queue) → append ToolMessage → repeat; final answer → `state["response"]`. LLM labels "From Our Store:" and "From Other Websites:".
11. **unknown_intent_check** – When intent is `unknown`: LLM checks if available tools can handle the request; sets `tools_can_handle` (yes → reasoning) or `response`=greeting (no → response_formatter).

**Branching:**

- **identity** → identity → summarize_orders → END  
- **show_orders** → summarize_orders → END  
- **order_action** → order_action → fraud → policy_validation → decision → execution → END  
- **policy_query** → policy_query → END  
- **recommendation** or **price_compare** → **reasoning** → END  
- **unknown** → **unknown_intent_check** → if tools_can_handle: **reasoning** → END; else: **response_formatter** → END  

---

## 4. Configuration

- **LLM:** `app/config/llm.yaml` – `active_provider` (ollama/openai), model/settings per provider.
- **Embeddings:** `app/embeddings/embeddings.yaml` – `active_provider: "ollama"` (or openai later); switch provider here only.
- **Env:** `.env` – `LOG_LEVEL`, `LOG_FILE`, `OPENAI_API_KEY`, **TAVILY_API_KEY** (for price_compare), etc.
- **Fraud:** `app/fraud/fraud_config.yaml` – `active_strategy: "mock"` or `"ml"`.

---

## 5. How to run

**CLI (terminal):**
```bash
uv run python app/main.py
```

**Streamlit UI:**
```bash
uv run streamlit run app/streamlit_app.py
```
- Chat interface with persistent history (sidebar: New chat, Load previous)
- Full chat history passed to each LLM call for context
- Shows "Calling tool: X" while reasoning node invokes tools

Ensure Ollama is running and `nomic-embed-text` is available: `ollama pull nomic-embed-text`.

- **User:** `My email is karthik@gmail.com` → **Agent:** Here are your current orders: 101 (in_transit), 102 (delivered)
- **User:** `Cancel order 101` → **Agent:** Success or policy-denied or manual review (depending on fraud + policy).
- **User:** `What is your refund policy?` → **Agent:** Answer from retrieved policy + LLM.
- **User:** `Recommend something similar to order 101` (after identifying) → **Agent:** “Since you purchased Laptop (Electronics), you might also like: Wireless Mouse ($29.99)” (or similar).
- **User:** `Suggest something for me` → **Agent:** “Based on your purchase history in Electronics, you might like: …”
- **User:** `Compare best deal for Laptop across websites` → **Agent:** Uses tavily_search (MCP), then summarizes, e.g. “After checking multiple websites, the best deal I found is: … The cheapest option is …”

Set `LOG_LEVEL=DEBUG` in `.env` to see **rag_request** input (query) and output (policy_id, order_id, product, score, text).

**CLI:** Empty line or Ctrl+C exits. **Streamlit:** Close browser tab.

---

## 6. Steps to test the DB and demo scenarios

1. **Fresh DB (optional)**  
   Delete `app.db` in project root (if present), then run:
   ```bash
   uv run python app/main.py
   ```
   Confirm log: `Database seeded: 2 users, 5 products, 5 orders.`

2. **Scenario 1 — Successful cancel**  
   - User: `My email is karthik@gmail.com`  
   - Agent: Lists orders 101 (in_transit), 102 (delivered), 999 (in_transit) with product names.  
   - User: `Cancel order 101`  
   - Agent: Success message (policy allows; order in_transit). May include policy reason.

3. **Scenario 2 — Policy denied**  
   - Same user (karthik).  
   - User: `Cancel order 102`  
   - Agent: Policy-denied message (order 102 delivered; policy may disallow). May include policy reason.

4. **Scenario 3 — Fraud manual review**  
   - Same user (karthik).  
   - User: `Cancel order 999`  
   - Agent: “Your request requires manual review due to risk assessment.” (MockFraudStrategy forces high for order 999.)

5. **Order not found / wrong user**  
   - User: `My email is user2@gmail.com`  
   - Then: `Cancel order 101` (order 101 belongs to karthik, not user2).  
   - Agent: “We couldn't find that order or you aren't signed in…” (or order not found).

6. **Identify first**  
   - User: `Cancel order 101` (without email first).  
   - Agent: Either no identity → orders empty → later execution may say “couldn't find that order” or ask to sign in, depending on flow.

7. **Policy query**  
   - User: `What is your refund policy for order 101?`  
   - Agent: Answer from RAG-retrieved policy + LLM.

8. **Repositories / DB**  
   - No SQLAlchemy imports in `app/graph/nodes/chat/*`; only `app.db.repositories` is used from identity, order_action, and recommendation.

**Steps to verify recommendation:**

1. **Fresh DB (for Wireless Mouse)** – Delete `app.db` and run `uv run python app/main.py` so seed creates 5 products.
2. **Case A — Similar to order** – Identify as karthik, then: `Recommend something similar to order 101`. Expect: “Since you purchased Laptop (Electronics), you might also like: Wireless Mouse ($29.99)”.
3. **Case B — General** – Same user: `Suggest something for me`. Expect: “Based on your purchase history in Electronics, you might like: …”.
4. **No user** – `Recommend something` without email first → “Please share your email first…”.
5. **Invalid order** – `Recommend something similar to order 999` (Backpack) → suggestions from Accessories or “already purchased” message.

**Steps to verify price compare (Tavily via tool_platform):**

1. **TAVILY_API_KEY** – Set in `.env` (get key at https://tavily.com).
2. **Install deps** – `uv sync` (adds aiohttp, tavily-python).
3. **Tool loading** – Run app; trigger price_compare (e.g. “Compare prices for Laptop”). Check logs for `mcp_server tools loaded`, `mcp_client structured tools loaded`.
3. **Tool invocation** – Same flow; check logs for `tool_invoked`, `tool_result_received` (tool: tavily_search).
5. **Response** – Agent reply should summarize search results and state best deal/source (or error if key missing).
6. **Intent** – “Compare best deal for X”, “Price compare for Y”, “Best deal across websites” → intent price_compare.

---

**Steps to test the LLM tool-binding refactor:**

1. **generate() unchanged** – Run: `uv run python -c "from app.llm import LLMClient; c = LLMClient('app/config/llm.yaml'); r = c.generate([{'role':'user','content':'Say hi'}], 't1'); print(r['content'], r['model'], r['provider'])"`. Expect a short reply and `content`, `model`, `provider`, `latency_ms` in the response; no `tool_calls` key.
2. **get_chat_model()** – Run: `uv run python -c "from app.llm import LLMClient; c = LLMClient('app/config/llm.yaml'); m = c._provider.get_chat_model(); print(type(m).__name__)"`. Expect `ChatOllama` or `ChatOpenAI` depending on config.
3. **generate_with_tools()** – Run: `uv run python -c "from app.llm import LLMClient; from app.tool_platform import ToolLoader; c = LLMClient('app/config/llm.yaml'); tools = ToolLoader().load_all_tools(); r = c.generate_with_tools([{'role':'user','content':'Compare laptop prices'}], tools, 't2'); print('content' in r, 'tool_calls' in r)"`. Expect `True True` (or `True False` if the model did not emit tool calls). Response must include `content`, `model`, `provider`, `latency_ms`; `tool_calls` is optional and, when present, a list of `{name, arguments}`.
4. **LOG_LEVEL=DEBUG** – Set in `.env` and repeat a `generate_with_tools` call; check logs for `llm_tools_input` (messages, tool_count) and `llm_tools_output` (response with optional tool_calls).
5. **ToolCall type** – `from app.llm import ToolCall` must be importable; used for type hints when handling `response.get("tool_calls")`.

**Steps to test the tool platform (app/tool_platform, no app/mcp):**

1. **ToolLoader** – Run: `uv run python -c "from app.tool_platform import ToolLoader; t = ToolLoader().load_all_tools(state={'user_id':'1'}); print(len(t), [x.name for x in t])"`. Expect 2+ tools (get_internal_recommendations, tavily_search from python_tools; MCP tools if server running at base_url/mcp).
2. **MCP session** – If mcp_servers configured: ensure MCP server is running; check logs for `mcp_session_established` (success) or `mcp_session_init_failed` (handshake failed). Session: initialize → notifications/initialized → Mcp-Session-Id for tools/list.
3. **Logging** – Same run; check logs for `tool_registry_loaded`, `tool_registered` (per tool), `tool_loader load_all_tools`. Trigger a recommendation flow; check for `tool_invoked`, `tool_result_received`.
4. **Reasoning node** – Run app; identify as karthik; then "Suggest something for me". Agent should call get_internal_recommendations and return store suggestions. No hardcoded tool names in reasoning_node.
5. **Config-driven** – Add a new entry under `python_tools` in `app/config/tools_config.json` (or add `mcp_servers` with `base_url`); no code changes in reasoning or graph; next run should load the new tool(s).
6. **No app/mcp** – `from app.mcp` or `import app.mcp` must not exist; app must run using only `app/tool_platform` and `app/tools` for tool loading.

---

## 7. What is not implemented (yet)

- **ML fraud** – `MLFraudStrategy` is a placeholder.
- **OpenAI embeddings** – placeholder; use `active_provider: ollama` for now.
- **MCP server** – run separately; tool_platform McpClient connects via HTTP (base_url, path `/mcp`). Session handshake (initialize + notifications/initialized) required before tools/list.

---

## 8. Step-by-step documentation

| Step | File | Content |
|------|------|---------|
| 1 | [01-project-setup.md](01-project-setup.md) | uv, app layout, config, observability, LLM layer |
| 2 | [02-llm-message-api.md](02-llm-message-api.md) | Message-based LLM API, LLMResponse, debug logging |
| 3 | [03-langgraph-escalation.md](03-langgraph-escalation.md) | EscalationState, linear graph, triage/decision/execution |
| 4 | [04-logging-and-env.md](04-logging-and-env.md) | LOG_LEVEL, .env, LOG_FILE, API keys |
| 5 | [05-fraud-pluggable-strategy.md](05-fraud-pluggable-strategy.md) | FraudStrategy, mock/ML, FraudService, fraud node |
| 6 | [06-chat-agent-phase1.md](06-chat-agent-phase1.md) | ChatState, intent router, identity, orders, order_action, chat graph, main loop |
| 7 | [07-rag-policy-phase2.md](07-rag-policy-phase2.md) | Embeddings, policy store, retriever, policy_validation, policy_query, RAG debug logs |
| 8 | [08-database-sqlite.md](08-database-sqlite.md) | SQLite + SQLAlchemy, models, session, seed, repositories; identity/order_action/summarize_orders use repos only |
| 9 | [09-recommendation.md](09-recommendation.md) | Recommendation intent, product_repo (by category, not purchased), recommendation_node (Case A similar to order, Case B general), graph branch |
| 10 | [10-tavily-mcp.md](10-tavily-mcp.md) | Tavily as MCP tool: tools_config.json, McpServer/McpClient, tavily_tool_runtime, price_compare_node (bind tools, tool-call loop), intent and graph |
| 11 | [11-reasoning-node.md](11-reasoning-node.md) | Reasoning node: get_internal_recommendations + tavily_search; orchestration prompt; tool-call loop; recommendation/price_compare → reasoning |
| 12 | [12-llm-tool-binding.md](12-llm-tool-binding.md) | LLM layer: ToolCall, LLMResponse.tool_calls, get_chat_model(), generate_with_tools(); backward compatible with generate() |
| 13 | [13-tool-platform.md](13-tool-platform.md) | Tool platform: app/tool_platform (ToolLoader, ToolRegistry, McpClient, transports); tools_config.json (mcp_servers, python_tools); app/mcp removed; reasoning_node uses ToolLoader only |
| 14 | [14-streamlit-ui.md](14-streamlit-ui.md) | Streamlit UI: chat interface, persistent history (data/chats), chat_history at each LLM call, tool progress ("Calling tool: X"), sidebar (New chat, Load previous) |
| 15 | [15-prompts-folder.md](15-prompts-folder.md) | System prompts in app/prompts/prompts.json; get_prompt(name, **kwargs) with placeholders (policy_context) |
| 16 | [16-unknown-intent-check.md](16-unknown-intent-check.md) | Unknown intent: LLM checks if tools can handle request; yes → reasoning, no → greeting |
| 17 | [17-mcp-session-handshake.md](17-mcp-session-handshake.md) | MCP session handshake: initialize → notifications/initialized; Mcp-Session-Id for tools/list, tools/call; default path /mcp |

This **SUMMARY.md** is the single place for the **current status** of the project; the step files describe how each part was built.
