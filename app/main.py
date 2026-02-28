"""Entry point: run LangGraph escalation workflow."""

import json
import sys
from pathlib import Path

# Ensure project root is on path when running as python app/main.py
_ROOT = Path(__file__).resolve().parent.parent
if _ROOT not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Load .env first so LOG_LEVEL and API keys are available to all app code
import app.config.env  # noqa: E402, F401

from app.observability import generate_trace_id, get_logger, log_structured
from app.graph import get_graph

logger = get_logger(__name__)


def _config_path() -> str:
    """Resolve path to llm.yaml (works from project root or app/)."""
    root = Path(__file__).resolve().parent.parent
    return str(root / "app" / "config" / "llm.yaml")


def main() -> None:
    trace_id = generate_trace_id()
    log_structured(logger, "application_started", trace_id=trace_id)

    initial_state = {
        "trace_id": trace_id,
        "ticket_id": "T123",
        "customer_message": "I have not received my refund yet.",
        "issue_type": "",
        "fraud_probability": 0.0,
        "fraud_risk_level": "",
        "decision": "",
        "execution_status": "",
    }

    graph = get_graph(_config_path())
    final_state = graph.invoke(initial_state)

    # Print final state (key workflow fields)
    out = {
        "issue_type": final_state.get("issue_type"),
        "fraud_probability": final_state.get("fraud_probability"),
        "fraud_risk_level": final_state.get("fraud_risk_level"),
        "decision": final_state.get("decision"),
        "execution_status": final_state.get("execution_status"),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
