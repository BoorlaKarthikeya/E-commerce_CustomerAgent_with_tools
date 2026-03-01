# Tool platform – config-driven, agent-agnostic

**Date:** 2026-02-28

## Overview

The MCP layer was refactored into a **reusable tool platform** under `app/tool_platform/`. The old `app/mcp/` package was removed. Tool loading is fully config-driven; reasoning_node (and any other consumer) uses only **ToolLoader**. No hardcoded tool names; no in-process fallback.

## Structure

```
app/tool_platform/
  __init__.py          # ToolLoader, ToolRegistry, McpClient
  mcp_client.py         # Transport-based MCP client; tools/list, tools/call
  registry.py           # ToolRegistry: load tools_config, MCP + python_tools
  tool_loader.py        # ToolLoader.load_all_tools(state) – single entry point
  transports/
    base.py             # BaseTransport.call(method, params) -> dict
    http_transport.py   # HttpTransport: session handshake, then tools/list, tools/call
```

## Config: tools_config.json

- **mcp_servers**: list of `{ "enabled", "base_url", "name", "path" (optional, default /mcp), "protocol_version" (optional) }`. Each gets an McpClient; HttpTransport performs session handshake (initialize → notifications/initialized) before tools/list.
- **python_tools**: list of `{ "enabled", "name", "module", "function", "description", "parameters_schema", "bind_state_keys" (optional) }`. Loaded via importlib; wrapped as StructuredTool. If `bind_state_keys` is set (e.g. `["user_id"]`), the loader passes `state[key]` as the first argument(s) when invoking.

Adding a new tool (e.g. Wikipedia or Zomato) requires only editing `tools_config.json`; no graph or reasoning code changes.

## McpClient

- **Constructor**: `McpClient(server_config: dict)`. Requires `base_url`; optional `path` (default `/mcp`), `protocol_version` (default `2025-03-26`).
- Uses **HttpTransport**: establishes MCP session (initialize → notifications/initialized) before first call; all requests include `Mcp-Session-Id`.
- `list_tools()` → calls `tools/list`; `execute_tool(name, params)` → calls `tools/call` with `arguments`. Returns LangChain StructuredTool list; supports MCP `inputSchema`.

## ToolRegistry

- Loads `app/config/tools_config.json` (or path passed to ToolRegistry).
- For each enabled **mcp_server**: build McpClient(server_config), call `get_structured_tools()`, aggregate.
- For each enabled **python_tool**: import module/function via importlib, wrap with optional state binding (`bind_state_keys`), append to list.
- Logs: **tool_registry_loaded**, **tool_registered** (per tool), **tool_invoked**, **tool_result_received** (when tools run).

## ToolLoader

- **load_all_tools(state=None)** → returns `registry.load_tools(state=state)`. This is the only entry point used by reasoning_node.
- Optional `state` is passed so python_tools with `bind_state_keys` (e.g. `user_id` for get_internal_recommendations) receive bound values.

## Reasoning node

- Removed: direct imports of `app.mcp.client`, `app.tools.recommendation_tool_runtime`, and any hardcoded tool names.
- Uses only: `tools = ToolLoader().load_all_tools(state=state)`.
- Tool-call loop unchanged; **MAX_TOOL_CALLS = 5**.
- System prompt is generic (“tools loaded from the tool platform”) so no tool names in the prompt.

## Logging

- **tool_registry_loaded** – config path, counts of mcp_servers and python_tools.
- **mcp_server_connected** – when McpClient is created (base_url, path, name).
- **mcp_session_established** – when handshake (initialize + notifications/initialized) succeeds.
- **mcp_session_init_failed** – when session handshake fails.
- **tool_registered** – per tool, with source (mcp | python).
- **tool_invoked** – when a tool is invoked (tool name, params_keys).
- **tool_result_received** – after tool returns (tool name, has_error).

## Testing

See “Steps to test the tool platform” in SUMMARY.md (section 6).

## Deleted

- **app/mcp/** – entire package (server.py, client.py, __init__.py). No in-process MCP server; use HTTP transport and run an MCP server separately if needed.
