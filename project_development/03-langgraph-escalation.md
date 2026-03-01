# Step 03: LangGraph escalation workflow

**Logged:** 2026-02-28

## Goal

Add an **orchestration layer** using LangGraph: linear escalation workflow (triage → fraud → decision → execution) with state propagation.

## What was done

- **Dependency:** `langgraph` in pyproject.toml.
- **EscalationState** TypedDict: `trace_id`, `ticket_id`, `customer_message`, `issue_type`, `fraud_probability`, `fraud_risk_level`, `decision`, `execution_status`.
- **Nodes:**  
  - **triage** – LLM classifies issue (refund/delivery/damaged/other); sets `issue_type`; logs `triage_completed`.  
  - **fraud** – (Added in Step 05; here the graph is triage → decision → execution or triage → fraud → decision → execution once fraud exists.)  
  - **decision** – If `issue_type == "refund"` → `auto_refund`, else `manual_review`; logs `decision_made`.  
  - **execution** – If `decision == "auto_refund"` → `refund_processed`, else `escalated_to_human`; logs `execution_completed`.
- **Builder:** `get_graph(config_path)` – StateGraph(EscalationState), linear edges START → triage → … → execution → END; triage uses bound LLMClient.
- **main.py:** Builds initial state, invokes graph, prints final state (issue_type, decision, execution_status).

## Run

```bash
uv run python app/main.py
```
