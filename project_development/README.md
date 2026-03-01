# Project development log

Step-by-step record of how **customer-escalation-ai** is built.  
Use this folder to track and visualise the coding process (can be kept in `.gitignore` for local-only use).

---

## Quick links

- **[SUMMARY.md](SUMMARY.md)** – Complete summary of the **current status** of the project
- **[ARCHITECTURE.md](ARCHITECTURE.md)** – Architecture overview for diagrams and demos
- **[DEMO_PLAN.md](DEMO_PLAN.md)** – Step-by-step demo plan with commands and expected outcomes

---

## Step-by-step index

| Step | File | Summary |
|------|------|---------|
| 1 | [01-project-setup.md](01-project-setup.md) | uv project, app layout, config, observability, LLM layer |
| 2 | [02-llm-message-api.md](02-llm-message-api.md) | Message-based LLM API, structured response, debug logging |
| 3 | [03-langgraph-escalation.md](03-langgraph-escalation.md) | EscalationState, linear graph, triage/decision/execution |
| 4 | [04-logging-and-env.md](04-logging-and-env.md) | LOG_LEVEL, .env, LOG_FILE, API keys from env |
| 5 | [05-fraud-pluggable-strategy.md](05-fraud-pluggable-strategy.md) | FraudStrategy, mock/ML, FraudService, fraud node |
| 6 | [06-chat-agent-phase1.md](06-chat-agent-phase1.md) | ChatState, intent router, identity, orders, order_action, chat graph, main loop |
| 7 | [07-rag-policy-phase2.md](07-rag-policy-phase2.md) | Embeddings, policy store, retriever, policy_validation, policy_query |
| 8 | [08-database-sqlite.md](08-database-sqlite.md) | SQLite + SQLAlchemy, models, session, seed, repositories |
| 9 | [09-recommendation.md](09-recommendation.md) | Recommendation intent, product_repo, recommendation_node |
| 10 | [10-tavily-mcp.md](10-tavily-mcp.md) | Tavily as MCP tool, price_compare_node |
| 11 | [11-reasoning-node.md](11-reasoning-node.md) | Reasoning node, orchestration prompt, tool-call loop |
| 12 | [12-llm-tool-binding.md](12-llm-tool-binding.md) | LLM get_chat_model(), generate_with_tools(), ToolCall |
| 13 | [13-tool-platform.md](13-tool-platform.md) | Tool platform: ToolLoader, ToolRegistry, McpClient, transports |
| 14 | [14-streamlit-ui.md](14-streamlit-ui.md) | Streamlit UI: chat, persistent history, chat_history, tool progress |
| 15 | [15-prompts-folder.md](15-prompts-folder.md) | System prompts in prompts.json; get_prompt(name, **kwargs) with placeholders |
| 16 | [16-unknown-intent-check.md](16-unknown-intent-check.md) | Unknown intent: LLM checks if tools can handle request; yes → reasoning, no → greeting |
| 17 | [17-mcp-session-handshake.md](17-mcp-session-handshake.md) | MCP session handshake: initialize → notifications/initialized; Mcp-Session-Id; path /mcp |

Each step file describes what was done in that step. For the **overall picture** and **current status**, use **SUMMARY.md**.
