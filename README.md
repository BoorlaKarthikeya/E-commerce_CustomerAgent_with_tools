# customer-escalation-ai

Provider-agnostic LLM layer for customer escalation AI. Supports Ollama (local) and OpenAI (production), configurable via YAML.

## Setup

1. Copy `.env.example` to `.env` and set variables as needed:
   ```bash
   cp .env.example .env
   ```
2. In `.env` set at least:
   - `LOG_LEVEL=INFO` (or `DEBUG` for development)
   - `OPENAI_API_KEY=...` when using OpenAI as the active provider
   - `GEMINI_API_KEY=...` when adding a Gemini provider later

## Run

```bash
uv run python app/main.py
```

Switch providers by editing `app/config/llm.yaml` and changing `active_provider` to `ollama` or `openai`.

## Logging

- **Production:** Use `LOG_LEVEL=INFO` in `.env` (default). Only INFO logs (application_started, llm_call, triage_completed, decision_made, execution_completed).
- **Debug:** Set `LOG_LEVEL=DEBUG` in `.env` to see node input/output at each step.
- Optional: `LOG_FILE` in `.env` overrides the log file path (default `logs/app.log`).
