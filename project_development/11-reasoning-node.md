# Reasoning node – multi-tool orchestration

**Date:** 2026-02-27

## Overview

The **reasoning_node** replaces the former **recommendation_node** and **price_compare_node**. For intents `recommendation` and `price_compare`, the graph routes to a single node where the LLM has access to two tools and an explicit orchestration prompt.

## Tools

1. **get_internal_recommendations** (internal, not MCP)  
   - Retrieves products from the store DB.  
   - Optional arg: `order_id` — if provided, "similar to order X"; if omitted, general recommendation from purchase history.  
   - Bound to current `user_id` from state at node invocation.  
   - Implemented in `app/tools/recommendation_tool_runtime.py`.

2. **tavily_search** (MCP, from `tools_config.json`)  
   - Web search for prices/deals.  
   - Arg: `query` (required).

## System prompt (orchestration)

The node uses a fixed system prompt that tells the LLM:

- **Product suggestions** → call `get_internal_recommendations`
- **Price comparison** → call `tavily_search`
- **General recommendation** → call `get_internal_recommendations`
- **"Best deal"** → call **both** tools, then compare and present:
  - "From Our Store:"
  - "From Other Websites:"
- Never fabricate prices; only use tool results.

## Graph changes

- **Removed:** `recommendation_node`, `price_compare_node` (nodes and edges).
- **Added:** `reasoning_node`.
- **Routing:** `intent_router` → if intent in `["recommendation", "price_compare"]` → `reasoning` → END.

## Tool-call loop

The node implements the required loop:

1. Build messages: `[SystemMessage, HumanMessage(user_message)]`.
2. Invoke LLM with `model.bind_tools(tools)`.
3. If the response has **no** `tool_calls` → use `response.content` as final answer → set `state["response"]` and return.
4. If the response **has** `tool_calls`:
   - Append the AIMessage (with tool_calls) to messages.
   - For each tool call: execute the corresponding tool (by name from `tool_map`), append a `ToolMessage` with the result.
   - Go to step 2 (next LLM invoke).
5. Cap at `_MAX_TOOL_ROUNDS` (8); if hit, one final invoke and use that as the answer.

This ensures multi-step reasoning (e.g. call internal recommendations, then Tavily, then synthesize).

## Files

- `app/graph/nodes/chat/reasoning.py` — reasoning node and system prompt.
- `app/tools/recommendation_tool_runtime.py` — `get_internal_recommendations(user_id, order_id?)`.
- `app/graph/builder.py` — routing and single `reasoning` node.
- Old nodes `recommendation.py` and `price_compare.py` remain in the repo but are no longer used by the graph.
