"""Streamlit UI for the chat agent. Persistent history, full context, flow stage + tool progress."""

import queue
import sys
import threading
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if _ROOT not in sys.path:
    sys.path.insert(0, str(_ROOT))

import app.config.env  # noqa: E402, F401

import streamlit as st

from app.db.seed import seed_database
from app.observability import generate_trace_id
from app.graph import get_chat_graph

CHATS_DIR = _ROOT / "data" / "chats"


def _config_path() -> str:
    return str(_ROOT / "app" / "config" / "llm.yaml")


def _ensure_chats_dir() -> Path:
    CHATS_DIR.mkdir(parents=True, exist_ok=True)
    return CHATS_DIR


def _list_saved_chats() -> list[dict]:
    """Return list of {id, path, created_at} for saved chats."""
    _ensure_chats_dir()
    chats = []
    for p in sorted(CHATS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            import json
            data = json.loads(p.read_text())
            chats.append({
                "id": p.stem,
                "path": str(p),
                "created_at": data.get("created_at", ""),
                "preview": (data.get("messages", [{}])[0].get("content", "")[:50] if data.get("messages") else ""),
            })
        except Exception:
            pass
    return chats[:20]


def _save_chat(messages: list, chat_id: str | None = None) -> str:
    import json
    from datetime import datetime
    _ensure_chats_dir()
    cid = chat_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    path = CHATS_DIR / f"{cid}.json"
    path.write_text(json.dumps({
        "created_at": datetime.now().isoformat(),
        "messages": messages,
    }, indent=2))
    return cid


def _load_chat(chat_id: str) -> list:
    import json
    path = CHATS_DIR / f"{chat_id}.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    return data.get("messages", [])


def _run_graph(graph, state: dict, config: dict, result: list, done_queue: queue.Queue) -> None:
    """Run graph in thread; result appended when done."""
    try:
        final = graph.invoke(state, config=config)
        result.append(final)
    except Exception as e:
        result.append({"response": f"Error: {e}", "error": str(e)})
    finally:
        try:
            done_queue.put_nowait(True)
        except Exception:
            pass


def main() -> None:
    st.set_page_config(page_title="Escalation Agent", page_icon="🤖", layout="centered")
    st.title("🤖 Escalation Chat Agent")
    st.caption("Ask about orders, recommendations, policies, or price comparison.")

    if "initialized" not in st.session_state:
        with st.spinner("Initializing..."):
            seed_database()
            st.session_state.graph = get_chat_graph(_config_path())
            st.session_state.initialized = True

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "current_chat_id" not in st.session_state:
        st.session_state.current_chat_id = None

    with st.sidebar:
        st.subheader("Chat history")
        if st.button("➕ New chat"):
            st.session_state.messages = []
            st.session_state.current_chat_id = None
            st.rerun()
        st.divider()
        saved = _list_saved_chats()
        if saved:
            st.caption("Load a previous chat:")
            for c in saved:
                if st.button(f"📄 {c['created_at'][:19]} - {c['preview'][:30]}...", key=c["id"]):
                    st.session_state.messages = _load_chat(c["id"])
                    st.session_state.current_chat_id = c["id"]
                    st.rerun()
        else:
            st.caption("No saved chats yet.")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Type your message..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            progress_queue = queue.Queue()
            done_queue = queue.Queue()
            trace_id = generate_trace_id()
            chat_history = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.messages[:-1]
            ]
            state = {
                "trace_id": trace_id,
                "user_message": prompt,
                "chat_history": chat_history,
                "email": st.session_state.get("email", ""),
                "user_id": st.session_state.get("user_id", ""),
                "orders": st.session_state.get("orders", []),
                "selected_order_id": "",
                "intent": "",
                "fraud_probability": 0.0,
                "fraud_risk_level": "",
                "decision": "",
                "execution_status": "",
                "response": "",
            }
            config = {"configurable": {"progress_queue": progress_queue}}

            stage_info = st.empty()
            result: list = []

            stage_info.caption("Processing...")
            thread = threading.Thread(target=_run_graph, args=(st.session_state.graph, state, config, result, done_queue))
            thread.start()

            while thread.is_alive():
                try:
                    msg = progress_queue.get(timeout=0.3)
                    if msg.get("stage") == "tool_call":
                        stage_info.caption(f"**Calling tool:** `{msg.get('tool', '')}`")
                except queue.Empty:
                    pass

            thread.join()
            stage_info.empty()

            final_state = result[0] if result else {}
            response = final_state.get("response") or "I couldn't generate a response."
            with st.expander("🔍 Debug Info"):
                debug_payload = {
                    "intent": final_state.get("intent"),
                    "fraud_probability": final_state.get("fraud_probability"),
                    "fraud_risk_level": final_state.get("fraud_risk_level"),
                    "policy_allowed": final_state.get("policy_allowed"),
                    "decision": final_state.get("decision"),
                    "selected_order_id": final_state.get("selected_order_id"),
                    "last_tool_calls": final_state.get("last_tool_calls"),
                    "trace_id": final_state.get("trace_id"),
                }
                st.json(debug_payload)
            st.markdown(response)

            if final_state.get("user_id"):
                st.session_state.user_id = final_state["user_id"]
            if final_state.get("email"):
                st.session_state.email = final_state["email"]
            if final_state.get("orders") is not None:
                st.session_state.orders = final_state["orders"]

        st.session_state.messages.append({"role": "assistant", "content": response})
        cid = _save_chat(st.session_state.messages, st.session_state.current_chat_id)
        st.session_state.current_chat_id = cid

        st.rerun()


if __name__ == "__main__":
    main()
