"""Entry point: multi-turn chat agent (Phase 1)."""

import sys
from pathlib import Path

# Ensure project root is on path when running as python app/main.py
_ROOT = Path(__file__).resolve().parent.parent
if _ROOT not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Load .env first so LOG_LEVEL and API keys are available to all app code
import app.config.env  # noqa: E402, F401

from app.db.seed import seed_database
from app.observability import generate_trace_id, get_logger, log_structured
from app.graph import get_chat_graph
from app.utils.response_utils import response_to_display

logger = get_logger(__name__)


def _config_path() -> str:
    """Resolve path to llm.yaml."""
    root = Path(__file__).resolve().parent.parent
    return str(root / "app" / "config" / "llm.yaml")


def main() -> None:
    trace_id = generate_trace_id()
    log_structured(logger, "application_started", trace_id=trace_id)

    seed_database()

    graph = get_chat_graph(_config_path())
    state: dict = {
        "trace_id": trace_id,
        "user_message": "",
        "email": "",
        "user_id": "",
        "orders": [],
        "selected_order_id": "",
        "intent": "",
        "fraud_probability": 0.0,
        "fraud_risk_level": "",
        "decision": "",
        "execution_status": "",
        "response": None,
    }

    print("Chat agent ready. Type your message and press Enter. (Ctrl+C or empty line to exit.)\n")
    while True:
        try:
            user_input = input("User: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input:
            break
        state["user_message"] = user_input
        state = graph.invoke(state)
        formatted = state.get("formatted_response")
        response = state.get("response")
        display = formatted if formatted else response_to_display(response)
        print(f"Agent: {display}\n")

    log_structured(logger, "application_ended", trace_id=trace_id)


if __name__ == "__main__":
    main()
