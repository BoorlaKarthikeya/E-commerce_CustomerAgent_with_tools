"""Policy query node: retrieve policy, call LLM with full policy object, set response."""

import json

from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.rag.retriever import PolicyRetriever

logger = get_logger(__name__)

_retriever: PolicyRetriever | None = None


def _get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever


def _format_policy_for_llm(policy: dict) -> str:
    """Format complete policy object for LLM (exclude embed_text)."""
    return json.dumps({k: v for k, v in policy.items() if k != "embed_text"}, indent=2)


POLICY_QUERY_SYSTEM = (
    "You are a helpful assistant. Answer the user's question about refund or cancellation policy "
    "using ONLY the following policy (complete object). Be concise. If the policy does not contain the answer, say so."
)


def policy_query_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Retrieve relevant policy, pass full policy object to LLM, return state with response."""
    trace_id = state["trace_id"]
    user_message = (state.get("user_message") or "").strip()
    retriever = _get_retriever()
    policy = retriever.retrieve_policy(user_message)
    if not policy:
        policy_context = "No matching policy found."
    else:
        policy_context = _format_policy_for_llm(policy)
    chat_history = state.get("chat_history") or []
    messages = [{"role": "system", "content": f"{POLICY_QUERY_SYSTEM}\n\nPolicy (complete object):\n{policy_context}"}]
    for h in chat_history[-10:]:
        messages.append({"role": h.get("role", "user"), "content": (h.get("content") or "")[:800]})
    messages.append({"role": "user", "content": user_message})
    response = llm_client.generate(messages, trace_id)
    response_text = (response.get("content") or "I couldn't find policy details for that.").strip()
    log_structured(
        logger,
        "policy_query_answered",
        trace_id=trace_id,
        extra={"node": "policy_query"},
    )
    return {"response": response_text}
