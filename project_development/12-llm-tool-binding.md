# LLM layer – tool binding support

**Date:** 2026-02-28

## Overview

The LLM abstraction was extended to support LangChain tool binding while keeping existing `generate()` behavior unchanged. This is the foundational refactor for the tool platform and MCP integration.

## Changes

### 1. Types (`app/llm/base.py`)

- **ToolCall** (TypedDict): `name: str`, `arguments: dict`.
- **LLMResponse** extended with optional **tool_calls**: `List[ToolCall] | None` (via `NotRequired`). Existing fields `content`, `model`, `provider`, `latency_ms` unchanged.

### 2. BaseLLMProvider (`app/llm/base.py`)

- **get_chat_model()** (abstract): Returns the underlying LangChain chat model instance.
- **model_name** (abstract property): Model identifier for this provider.
- **provider_name** (abstract property): Provider identifier (e.g. `"ollama"`, `"openai"`).
- **_convert_messages()** (abstract): Converts canonical `List[Message]` to LangChain message types; used by `generate_with_tools`.
- **generate_with_tools(messages, tools, trace_id)** (concrete):
  - Converts messages via `_convert_messages(messages)`.
  - Gets chat model via `get_chat_model()`, binds tools with `chat_model.bind_tools(tools)`.
  - Invokes the model.
  - Extracts `content` and `tool_calls` (name + arguments) from the response.
  - Logs input/output at DEBUG (`llm_tools_input`, `llm_tools_output`) and logs `llm_call` with latency.
  - Returns **LLMResponse** with `tool_calls` set when the model returned tool calls.

### 3. Providers (`app/llm/providers/`)

- **OllamaProvider** / **OpenAIProvider**:
  - Implement **get_chat_model()** returning `self._chat` (ChatOllama / ChatOpenAI).
  - Implement **model_name** and **provider_name** properties (internal state uses `_model_name` to avoid shadowing).
  - **generate()** and **_generate_impl()** unchanged; **LLMResponse** from `generate()` does not include `tool_calls`.

### 4. LLMClient (`app/llm/client.py`)

- **generate_with_tools(messages, tools, trace_id)** delegates to `self._provider.generate_with_tools(...)`.
- **generate()** unchanged.

### 5. Exports (`app/llm/__init__.py`)

- **ToolCall** exported for type hints and tool handling.

## Usage

```python
from app.llm import LLMClient, Message, ToolCall

client = LLMClient("app/config/llm.yaml")
tools = [...]  # e.g. from ToolLoader or MCP client

response = client.generate_with_tools(
    messages=[{"role": "user", "content": "Compare best price for laptop."}],
    tools=tools,
    trace_id="my-trace",
)

# response["content"] – text reply
# response.get("tool_calls") – list of ToolCall (name, arguments) or None
if response.get("tool_calls"):
    for tc in response["tool_calls"]:
        name, args = tc["name"], tc["arguments"]
        # execute tool and optionally call again with tool results
```

## Backward compatibility

- **generate()** behavior and return shape unchanged; no `tool_calls` in response.
- Existing callers (intent_router, policy_validation, etc.) continue to use `generate()` only.
- Reasoning node and other tool-using code can use **generate_with_tools** or continue using the provider’s **get_chat_model()** for custom tool loops.

## Testing

See “Steps to test the LLM tool-binding” in SUMMARY.md (section 6 or 7).
