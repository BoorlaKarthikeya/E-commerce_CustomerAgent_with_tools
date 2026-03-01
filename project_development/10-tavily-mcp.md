# Step 10: Tavily search as MCP tool (price compare)

**Logged:** 2026-02-27

## Goal

Add **price_compare** intent and node that use **Tavily search** as the only MCP-based tool. Other tools remain normal Python. MCP server (generic JSON-RPC) loads tools from config; MCP client wraps them as LangChain StructuredTools and binds to the LLM; price_compare node runs a tool-call loop and writes the final answer to `state["response"]`.

## What was done

### 1. tools_config.json (single source of truth)

- **app/config/tools_config.json** – Tools are **fully config-driven**: add, remove, or change tools by editing this file only. Each tool has: `name`, `enabled`, `module`, `function`, `description`, and **`parameters_schema`** (JSON Schema: `properties` + `required`). No per-tool code in server or client. Example: `tavily_search` with `parameters_schema` defining `query` (string, required).

### 2. Generic MCP server (app/mcp/server.py)

- **McpServer** – Loads tools from `tools_config.json`; only **enabled** tools. Uses **importlib** to resolve module and function. **No tool-specific logic**; all definitions come from config.
- **list_tools()** – Returns tool definitions (name, description, parameters_schema) exactly from config.
- **execute_tool(name, params)** – **async**; looks up tool by name in config, imports module/function via importlib, calls `await func(**params)`, returns result dict. Logs tool load, invocation, and result.
- **create_app()** – Optional aiohttp JSON-RPC app (POST `/` or `/rpc`) with methods `list_tools` and `execute_tool` for HTTP mode.

### 3. Tavily tool runtime (app/tools/tavily_tool_runtime.py)

- **async def tavily_search(query: str) -> dict** – Uses **TAVILY_API_KEY** from env; `AsyncTavilyClient` from `tavily`; calls `client.search(query, ...)`. Returns `{ "results": [...], "query": ..., optional "answer" }`. On missing key or error returns `{ "error": "...", "results": [] }`. Logs invocation and result count.

### 4. MCP client (app/mcp/client.py)

- **McpClient(base_url=None, server=None)** – If **base_url** set: HTTP JSON-RPC to that URL. If **server** set: in-process. If neither: in-process with new **McpServer()** (default).
- **list_tools()** / **execute_tool(name, params)** – Sync wrappers (use asyncio.run for HTTP).
- **get_structured_tools()** – Builds LangChain **StructuredTool** per tool from config only. **args_schema** is built dynamically from each tool’s **parameters_schema** via `_schema_to_pydantic_model()` (JSON Schema properties + required → Pydantic create_model). No tool-specific branches; add/remove tools in `tools_config.json` only. Logs tool loading, invocation, and result.

### 5. price_compare_node (app/graph/nodes/chat/price_compare.py)

- Loads **MCP tools** via McpClient (in-process by default).
- Builds LangChain chat model from **llm.yaml** (same active provider as main app).
- **bind_tools(tools)** and system message: *"If the user asks to compare prices across websites or find the best deal, use the available tools. Summarize the search results and state the best deal and where to find it."*
- **Invoke** LLM; if **tool_calls** present: execute each tool, append **ToolMessage**s, re-invoke (loop up to **5** rounds). Final content → **state["response"]**.
- Logs: tool loading, LLM invoke per round, tool_calls (count and names), tool invocation/results, completion.

### 6. Intent and graph

- **intent_router** – New intent **price_compare**; trigger keywords: "compare", "best deal", "price", "deal", "across websites" (or LLM returns price_compare).
- **Graph** – Branch: intent_router → **price_compare** → END.

### 7. Config and env

- **.env.example** – Added **TAVILY_API_KEY** (get key at tavily.com).
- **pyproject.toml** – Added **aiohttp**, **tavily-python**.

## Files touched/added

- **New:** `app/config/tools_config.json`, `app/tools/__init__.py`, `app/tools/tavily_tool_runtime.py`, `app/mcp/__init__.py`, `app/mcp/server.py`, `app/mcp/client.py`, `app/graph/nodes/chat/price_compare.py`.
- **Modified:** `app/graph/nodes/chat/intent_router.py`, `app/graph/nodes/chat/__init__.py`, `app/graph/builder.py`, `.env.example`, `pyproject.toml`.

## Steps to verify

See **SUMMARY.md** § “Steps to verify price compare (Tavily MCP)”.
