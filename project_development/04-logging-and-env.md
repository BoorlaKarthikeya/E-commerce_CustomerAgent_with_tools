# Step 04: Logging and .env

**Logged:** 2026-02-28

## Goal

Make logging **configurable** (INFO vs DEBUG) and centralise configuration (including API keys) in a **.env** file.

## What was done

- **LOG_LEVEL:** Read from environment (default INFO). `LOG_LEVEL=DEBUG` shows node input/output and LLM call input/output.
- **.env loading:** `python-dotenv`; `app/config/env.py` loads `.env` from project root on import; main imports it first so all code sees env vars.
- **.env.example:** Documents `LOG_LEVEL`, `LOG_FILE`, `OPENAI_API_KEY`, `GEMINI_API_KEY`; copy to `.env` and fill.
- **API keys:** `LLMClient` uses `OPENAI_API_KEY` from env when OpenAI provider has no `api_key` in YAML.
- **Logger:** `LOG_FILE` env overrides default log file path. Formatter flattens `extra` and skips internal LogRecord fields; supports message and traceback for errors.
- **Debug logs:** Each graph node can log DEBUG `node_input` (state) and `node_output` (state_update). LLM base logs DEBUG `llm_call_input` and `llm_call_output` when level is DEBUG.
- **.gitignore:** `.env`, `project_development/`, logs, .venv, etc.

## Run

- Production: `LOG_LEVEL=INFO` in `.env` or unset.
- Debug: `LOG_LEVEL=DEBUG` in `.env` or `LOG_LEVEL=DEBUG uv run python app/main.py`.
