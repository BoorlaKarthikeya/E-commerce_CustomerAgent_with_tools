# Step 02: LLM message-based API

**Logged:** 2026-02-28

## Goal

Refactor the LLM layer to a **message-based interface** (system/user/assistant, multi-turn) and structured responses instead of a single prompt string.

## What was done

- **Message** TypedDict: `role` ("system" | "user" | "assistant"), `content`.
- **LLMResponse** TypedDict: `content`, `model`, `provider`, `latency_ms`.
- **BaseLLMProvider:**  
  - Concrete `generate(messages, trace_id)` that logs DEBUG input/output and calls `_generate_impl()`.  
  - Abstract `_generate_impl(messages, trace_id) -> LLMResponse`.
- **Providers (OpenAI, Ollama):** `_convert_messages()` maps roles to LangChain message types; implement `_generate_impl()`; measure latency; log `llm_call` (INFO).
- **LLMClient:** `generate(messages: List[Message], trace_id) -> LLMResponse`; no message manipulation in client.
- **Debug logging:** When `LOG_LEVEL=DEBUG`, base layer logs `llm_call_input` (messages) and `llm_call_output` (response).

## Run

```bash
uv run python app/main.py
```
