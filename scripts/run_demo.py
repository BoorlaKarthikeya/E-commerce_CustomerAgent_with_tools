#!/usr/bin/env python3
"""
Run the stakeholder demo flow programmatically.
Steps 1-7: No Tavily, no expense tracker.
Steps 8-9: Require Tavily (edit tools_config + TAVILY_API_KEY).
Steps 10-11: Require expense tracker MCP server.

Usage: uv run python scripts/run_demo.py [--steps 1-7]
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app.config.env  # noqa: E402, F401

from app.db.seed import seed_database
from app.observability import generate_trace_id
from app.graph import get_chat_graph
from app.utils.response_utils import response_to_display


def _config_path() -> str:
    return str(ROOT / "app" / "config" / "llm.yaml")


def _invoke(graph, state: dict, msg: str) -> dict:
    state["user_message"] = msg
    return graph.invoke(state)


def _display(state: dict) -> str:
    formatted = state.get("formatted_response")
    response = state.get("response")
    return formatted if formatted else response_to_display(response)


def run_demo(max_steps: int = 7) -> bool:
    """Run demo steps 1 through max_steps. Returns True if all passed."""
    # Reset DB: remove app.db so seed runs fresh (session.py uses app.db in project root)
    db_path = ROOT / "app.db"
    if db_path.exists():
        db_path.unlink()
        print(f"  Removed app.db")

    seed_database()
    graph = get_chat_graph(_config_path())
    trace_id = generate_trace_id()
    state = {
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

    # Step 1: Identity (must run first — sets user_id/orders for order_action and recommendations)
    steps = [
        ("Step 1: Identity + Check Orders", "I am karthik@gmail.com", ["101", "102", "103", "104", "105", "999", "order"]),
        ("Step 2: Check Refund Policy", "What is the refund policy for order 103?", ["30 days", "Phone Case", "refund"]),
        ("Step 3: Cancel In-Transit (Success)", "Cancel order 101", ["approved", "cancellation", "refund", "success"]),
        ("Step 4: Cancel Delivered (Success)", "Cancel order 103", ["approved", "103", "refund"]),
        ("Step 5: Cancel Delivered (Denied)", "Cancel order 102", ["sorry", "cannot", "policy", "in_transit", "denied"]),
        ("Step 6: Fraud Manual Review", "Cancel order 999", ["manual", "review", "fraud"]),
        ("Step 7: Internal Recommendations", "Give me product recommendations", ["recommendation", "Laptop Stand", "USB-C", "Electronics", "product"]),
    ]

    passed = 0
    for i, (name, msg, keywords) in enumerate(steps[:max_steps], 1):
        print(f"\n--- {name} ---")
        print(f"User: {msg}")
        try:
            state = _invoke(graph, state, msg)
            out = _display(state)
            print(f"Agent: {out[:500]}{'...' if len(out) > 500 else ''}")
            # Check keywords (any match)
            out_lower = out.lower()
            if any(kw.lower() in out_lower for kw in keywords):
                print(f"  [PASS] Response contains expected content")
                passed += 1
            else:
                print(f"  [CHECK] Expected one of: {keywords}")
        except Exception as e:
            print(f"  [FAIL] {e}")
            import traceback
            traceback.print_exc()

    print(f"\n--- Demo complete: {passed}/{max_steps} steps passed ---")
    return passed == max_steps


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=7, help="Max steps to run (1-7 without Tavily/expense)")
    args = parser.parse_args()
    ok = run_demo(max_steps=args.steps)
    sys.exit(0 if ok else 1)
