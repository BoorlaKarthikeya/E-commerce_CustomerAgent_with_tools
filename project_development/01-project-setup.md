# Step 01: Project setup

**Logged:** 2026-02-28

## Goal

Establish the **customer-escalation-ai** project with uv, app layout, config, observability, and a provider-agnostic LLM layer.

## What was done

- **uv-based Python project:** `pyproject.toml` with `customer-escalation-ai`, Python ≥3.10; no requirements.txt.
- **App layout:** `app/main.py`, `app/config/`, `app/utils/`, `app/observability/`, `app/llm/` (base, client, providers).
- **Config:** `app/config/llm.yaml` with `active_provider` (ollama/openai) and per-provider settings; switching provider = change YAML only.
- **Config loader:** `app/utils/config_loader.py` – `load_yaml(path)` using PyYAML.
- **Observability:**  
  - `app/observability/tracing.py` – `generate_trace_id()` (UUID).  
  - `app/observability/logger.py` – structured JSON logging (timestamp, event, message, level, trace_id, …); console + file; `LOG_LEVEL` from env.
- **LLM layer:**  
  - `app/llm/base.py` – `Message`, `LLMResponse` TypedDicts; `BaseLLMProvider.generate(messages, trace_id) -> LLMResponse`.  
  - `app/llm/client.py` – `LLMClient(config_path)` loads YAML, instantiates active provider, delegates `generate()`.  
  - `app/llm/providers/` – OpenAI and Ollama providers using LangChain `ChatOpenAI` / `ChatOllama`; implement `_generate_impl()`.

## Run

```bash
uv run python app/main.py
```

(At this step, main may run the linear escalation graph or a simple LLM test depending on later steps.)
