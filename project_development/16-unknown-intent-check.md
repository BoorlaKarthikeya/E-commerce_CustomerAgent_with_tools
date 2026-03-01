# Step 16: Unknown intent – tool capability check

**Logged:** 2026-02-28

## Goal

When the intent router classifies a message as **unknown**, first check whether available tools can handle the request before falling back to the static greeting. If tools can help (e.g. recommendations, price comparison), route to the reasoning node instead of showing the help message.

## What was done

### 1. Unknown intent check node (`app/graph/nodes/chat/unknown_intent_check.py`)

- Runs when intent is `unknown`.
- Loads tool names and descriptions from `tools_config.json` (python_tools + mcp_servers).
- Calls LLM with `tool_capability_check` prompt: "Can any of these tools handle the user's request? Reply yes or no."
- Returns `tools_can_handle: True` if LLM says yes, else `False`.
- If no tools are configured, returns `tools_can_handle: False`.

### 2. Tool capability check prompt (`app/prompts/prompts.json`)

- New prompt `tool_capability_check` with placeholders: `{tools_list}`, `{user_message}`.
- Instructs LLM: yes = at least one tool can help (recommendations, price comparison, product search); no = no tool can help (order status, policy, cancellation, general greeting).
- Reply format: exactly one word, `yes` or `no`.

### 3. ChatState update (`app/graph/state.py`)

- Added `tools_can_handle: bool` for routing after the unknown intent check.

### 4. Graph routing (`app/graph/builder.py`)

- **Before:** `unknown` → `unknown_intent` → response_formatter → END.
- **After:** `unknown` → `unknown_intent_check` → conditional:
  - If `tools_can_handle` → **reasoning** → response_formatter → END.
  - Else → **response_formatter** (greeting already in state) → END.

- **unknown_intent_node** removed; greeting logic merged into `unknown_intent_check_node`.

### 5. Conditional edge

- `_route_after_unknown_check(state)` returns `"reasoning"` or `"response_formatter"` based on `state["tools_can_handle"]`.

## Flow

```
intent_router → unknown
    → unknown_intent_check (LLM: can tools handle this?)
        → yes: reasoning (get_internal_recommendations, tavily_search)
        → no: unknown_intent (greeting)
```

## Example

- **User:** "what headphones do you recommend?" (intent: unknown)
- **unknown_intent_check:** LLM sees tools: get_internal_recommendations, tavily_search → replies "yes"
- **Result:** Routes to reasoning; tools are invoked; user gets recommendations.

- **User:** "hello" (intent: unknown)
- **unknown_intent_check:** LLM sees no tool can help → replies "no"
- **Result:** unknown_intent_check sets response=greeting; routes to response_formatter; user gets greeting.

## Files touched/added

- `app/graph/nodes/chat/unknown_intent_check.py` – node (tool check + greeting when tools cannot handle)
- `app/graph/state.py` – `tools_can_handle` field
- `app/prompts/prompts.json` – `tool_capability_check` prompt
- `app/graph/builder.py` – unknown_intent_check node, conditional edges; unknown_intent_node removed
- `app/graph/nodes/chat/__init__.py` – export unknown_intent_check_node only
