# Customer Chat Agent

A production-ready **chat agent** for e-commerce customer support, built with LangGraph. It serves as a **customer agent** first, with a configurable tool platform that lets you extend it into a **customizable personal assistant**.

**Core services:** Database integration (SQLite), RAG-powered policy retrieval, and MCP tools configuration. The main flow is the chat agent—order management, refund policies, and internal recommendations. **Web search** (Tavily) and **expense tracking** are external tools that can be configured dynamically to showcase MCP server connectivity and extend the agent's capabilities.

> **Development journey:** This product was developed entirely through **vibe coding**. The work was split into small tasks, and each feature was built one by one. The full process is documented in the [`project_development/`](project_development/) folder—refer to it to understand the flow for each feature and the complete project development journey.

## Features

### Core (Chat Agent)

- **Order management** — Check orders, cancel in-transit or delivered orders (policy-based), fraud risk scoring
- **Policy retrieval** — RAG-powered refund/return policy lookup by product
- **Recommendations** — Internal store recommendations based on purchase history
- **Database integration** — SQLite for users, products, and orders
- **Multi-provider LLM** — Ollama (local), OpenAI, Gemini, Grok — configurable via YAML

### External (Configurable Add-ons)

- **Web search** — Tavily integration for product deals and price comparison (external tool, configurable dynamically)
- **Expense tracking** — MCP integration to add orders to an expense tracker (external tool, configurable dynamically)
- **MCP servers** — Any MCP server can be configured easily in `tools_config.json` and used without code changes

---

## Technology & Modules

### Technology Stack

| Category | Technologies |
|----------|--------------|
| **Orchestration** | LangGraph, LangChain (core, OpenAI, Ollama, Google GenAI, xAI) |
| **Database** | SQLAlchemy 2.x, SQLite |
| **RAG** | Custom retriever, embeddings client, cosine similarity |
| **LLM Providers** | Ollama (local), OpenAI, Gemini, Grok — configurable via YAML |
| **Web UI** | Streamlit |
| **External Tools** | Tavily (web search), MCP (Model Context Protocol) |
| **Config** | PyYAML, python-dotenv |
| **Async** | aiohttp (MCP transports) |

### Key Modules

| Module | Purpose |
|--------|---------|
| `app/graph/` | LangGraph state machine: intent routing, chat nodes, builder |
| `app/graph/nodes/chat/` | Intent router, identity, order_action, policy_query, policy_validation, reasoning, fraud, decision, execution, response_formatter |
| `app/db/` | SQLAlchemy models (User, Product, Order), session, seed, repositories |
| `app/rag/` | Policy store, retriever (product_id lookup + semantic search), embeddings |
| `app/llm/` | LLM client, providers (Ollama, OpenAI, Gemini, Grok) |
| `app/tool_platform/` | ToolLoader, ToolRegistry, MCP client — loads tools from config |
| `app/tools/` | Python tool runtimes: recommendations, Tavily search |
| `app/fraud/` | Fraud scoring (pluggable strategy: mock, ML-ready) |
| `app/embeddings/` | Embedding client for RAG |
| `app/observability/` | Trace ID generation, structured logging |
| `app/prompts/` | System prompts (JSON) with template placeholders |

---

## Architecture

### Architecture Diagram

(from `assets/architecture.mmd`)

```mermaid
flowchart TB
    subgraph Presentation["Presentation Layer"]
        Streamlit["Streamlit Web UI"]
        CLI["CLI (main.py)"]
    end

    subgraph Orchestration["Orchestration (LangGraph)"]
        IR["intent_router"]
        ID["identity"]
        SO["summarize_orders"]
        OA["order_action"]
        PQ["policy_query"]
        R["reasoning"]
        F["fraud"]
        PV["policy_validation"]
        D["decision"]
        E["execution"]
        RF["response_formatter"]
    end

    subgraph DataServices["Data & Services"]
        DB["DB (SQLite)"]
        RAG["RAG (policies)"]
        Fraud["Fraud scoring"]
        Tools["MCP / Tool config"]
    end

    Streamlit --> IR
    CLI --> IR
    IR --> ID
    IR --> OA
    IR --> PQ
    IR --> R
    ID --> SO
    OA --> F
    F --> PV
    PV --> D
    D --> E
    E --> RF
    PQ --> RF
    R --> RF
    SO --> RF

    OA --> DB
    F --> DB
    F --> Fraud
    PV --> RAG
    PQ --> RAG
    R --> Tools
    Tools --> DB
```

### Chat Graph Flow

The chat agent routes user messages by intent and executes the appropriate workflow:

```
START → intent_router
          ├─ identity          → summarize_orders → response_formatter → END
          ├─ show_orders       → summarize_orders → response_formatter → END
          ├─ order_action     → fraud → policy_validation → decision → execution → response_formatter → END
          ├─ policy_query     → response_formatter → END
          ├─ reasoning       → response_formatter → END  (tool-call loop: recommendations + external tools)
          └─ unknown         → unknown_intent_check → reasoning | response_formatter → END
```

**Chat agent graph** (from `assets/chat_graph.mmd`):

```mermaid
graph TD;
	__start__([__start__]):::first
	intent_router(intent_router)
	identity(identity)
	summarize_orders(summarize_orders)
	order_action(order_action)
	unknown_intent_check(unknown_intent_check)
	policy_query(policy_query)
	reasoning(reasoning)
	fraud(fraud)
	policy_validation(policy_validation)
	decision(decision)
	execution(execution)
	response_formatter(response_formatter)
	__end__([__end__]):::last
	__start__ --> intent_router;
	decision --> execution;
	execution --> response_formatter;
	fraud --> policy_validation;
	identity --> summarize_orders;
	intent_router -.-> identity;
	intent_router -.-> order_action;
	intent_router -.-> policy_query;
	intent_router -.-> reasoning;
	intent_router -. show_orders .-> summarize_orders;
	intent_router -. unknown .-> unknown_intent_check;
	order_action --> fraud;
	policy_query --> response_formatter;
	policy_validation --> decision;
	reasoning --> response_formatter;
	summarize_orders --> response_formatter;
	unknown_intent_check -.-> reasoning;
	unknown_intent_check -.-> response_formatter;
	response_formatter --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

> **Note:** Run `uv run python scripts/plot_graph.py` to export PNG versions to `assets/`.

### External Tools & MCP Configuration

**Web search** and **expense tracking** are external tools that can be configured dynamically into the application. Any MCP server you have can be added easily via `app/config/tools_config.json`—no code changes required. Tools are loaded at runtime when the reasoning node runs; enable or disable them in the config to extend the agent from a customer agent into a customizable personal assistant. This showcases MCP server connectivity and knowledge integration.

### Project Structure

```
app/
├── main.py                 # CLI entry point
├── streamlit_app.py        # Web UI
├── config/
│   ├── llm.yaml            # LLM provider (ollama, openai, gemini, grok)
│   └── tools_config.json   # MCP servers + python tools (web search, expense, etc.)
├── graph/
│   ├── builder.py          # get_chat_graph()
│   ├── state.py            # ChatState
│   └── nodes/chat/         # Intent router, identity, order_action, policy, reasoning, etc.
├── db/                     # DB integration: SQLite, models, seed, repositories
├── rag/                    # RAG: policy store, retriever, embeddings
├── llm/                    # LLM providers
├── tools/                  # Python tool runtimes (recommendations, Tavily)
├── tool_platform/          # ToolLoader, MCP client, registry (external tools)
├── fraud/                  # Fraud scoring (mock, pluggable)
└── observability/          # Tracing, structured logging

scripts/
├── run_demo.py             # Automated demo (steps 1–7)
└── plot_graph.py           # Generate graph diagrams

project_development/        # Complete development journey (vibe coding, feature-by-feature)
├── ARCHITECTURE.md         # Detailed architecture
├── DEMO_PLAN.md            # Step-by-step demo
└── README.md               # Step index & development log
```

---

## Quick Start

### Prerequisites

- **Python 3.10+**
- **uv** (recommended) or pip
- **Ollama** (for local LLM) — [install](https://ollama.ai) and run `ollama pull gpt-oss:20b`

### 1. Clone and Install

```bash
git clone <repo-url>
cd <project-directory>
uv sync   # or: pip install -e .
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:

- `LOG_LEVEL=INFO` (or `DEBUG` for development)
- `OPENAI_API_KEY`, `GOOGLE_API_KEY`, etc. — only if using those providers
- `TAVILY_API_KEY` — for web search (optional)

### 3. Run the Chat Agent

**Web UI (recommended):**

```bash
uv run streamlit run app/streamlit_app.py
```

Opens at `http://localhost:8501`.

**CLI:**

```bash
uv run python app/main.py
```

---

## Running Different Parts

### Streamlit Web UI

```bash
uv run streamlit run app/streamlit_app.py
```

- Chat interface with persistent history (`data/chats/*.json`)
- Tool progress display during processing
- Debug info expander per response

### CLI (Interactive)

```bash
uv run python app/main.py
```

- Terminal-based chat loop
- Same graph, no chat history persistence

### Automated Demo

Runs the core flow (identity, policy, cancel, fraud, recommendations) without Tavily or expense tracker:

```bash
uv run python scripts/run_demo.py --steps 7
```

**Prerequisites:** Ollama running with `gpt-oss:20b`.

### Generate Graph Diagrams

```bash
uv run python scripts/plot_graph.py
```

Produces `assets/chat_graph.mmd` and `assets/chat_graph.png`.

---

## Configuration

### LLM Provider

Edit `app/config/llm.yaml`:

```yaml
active_provider: "ollama"   # or openai, gemini, grok

llm:
  ollama:
    model_name: "gpt-oss:20b"
    base_url: "http://localhost:11434"
    temperature: 0
  openai:
    model_name: "gpt-4o"
    # ...
```

### Tools

Edit `app/config/tools_config.json`:

- **python_tools** — `get_internal_recommendations` (core), `tavily_search` (external web search)
- **mcp_servers** — Add any MCP server (e.g. `expense_tracker` at `http://localhost:8000`). Configure `base_url` and `enabled`; tools load at runtime—no restart needed.

External tools like **web search** (Tavily) and **expense tracking** (MCP) are configured dynamically. Add new MCP servers to the config to extend the agent as a customizable personal assistant.

---

## Demo Flow

For a full walkthrough, see [project_development/DEMO_PLAN.md](project_development/DEMO_PLAN.md).

**Core steps (Streamlit):**

1. `I am karthik@gmail.com` — Identity + list orders
2. `What is the refund policy for order 103?` — Policy query
3. `Cancel order 101` — Success (in-transit)
4. `Cancel order 103` — Success (delivered, policy allows)
5. `Cancel order 102` — Denied (policy: cancel only when in-transit)
6. `Cancel order 999` — Manual review (high fraud risk)
7. `Give me product recommendations` — Internal recommendations

**External add-ons** (enable in config to showcase MCP connectivity):

- Web search (Tavily): `Search the web for best laptop deals`
- Expense tracker (MCP): `Add all my orders to my expense tracker`

---

## Logging

- **Production:** `LOG_LEVEL=INFO` in `.env`
- **Debug:** `LOG_LEVEL=DEBUG` for node input/output
- Log file: `logs/app.log` (override with `LOG_FILE` in `.env`)


