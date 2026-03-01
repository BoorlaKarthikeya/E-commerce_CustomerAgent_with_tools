"""Policy validation node: retrieve policy by product, ask LLM with full policy object, set policy_allowed."""

import json
import re

from app.db.repositories import get_order_by_id
from app.graph.state import ChatState
from app.llm.client import LLMClient
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt
from app.rag.retriever import PolicyRetriever

logger = get_logger(__name__)

_retriever: PolicyRetriever | None = None


def _get_retriever() -> PolicyRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PolicyRetriever()
    return _retriever


def _format_policy_for_llm(policy: dict) -> str:
    """Format complete policy object for LLM context (no truncation)."""
    return json.dumps({k: v for k, v in policy.items() if k != "embed_text"}, indent=2)


def _parse_policy_validation_response(raw: str) -> tuple[bool, str]:
    """Parse strict JSON from LLM; return (policy_allowed, policy_reason). Fallback to plain-text parsing."""
    s = raw.strip()
    # Extract JSON object
    for pattern in (r"```(?:json)?\s*(\{.*?\})\s*```", r"(\{.*\})"):
        m = re.search(pattern, s, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(1))
                decision = (obj.get("decision") or "").strip().upper()
                reason = (obj.get("reason") or "").strip()
                allowed = "DISALLOW" not in decision and decision == "ALLOW"
                return allowed, reason or ("Policy check completed." if allowed else "Request does not meet the policy criteria.")
            except json.JSONDecodeError:
                pass
    try:
        obj = json.loads(s)
        decision = (obj.get("decision") or "").strip().upper()
        reason = (obj.get("reason") or "").strip()
        allowed = "DISALLOW" not in decision and decision == "ALLOW"
        return allowed, reason or ("Policy check completed." if allowed else "Request does not meet the policy criteria.")
    except json.JSONDecodeError:
        pass
    # Fallback: plain-text ALLOW/DISALLOW
    raw_upper = raw.upper()
    allow_match = re.search(r"\bALLOW\b", raw_upper)
    disallow_match = re.search(r"\bDISALLOW\b", raw_upper)
    if allow_match and (not disallow_match or allow_match.start() < disallow_match.start()):
        policy_allowed = True
    elif disallow_match:
        policy_allowed = False
    else:
        policy_allowed = False
        return policy_allowed, "Unable to determine policy eligibility."
    lines = [ln.strip() for ln in raw.split("\n") if ln.strip()]
    reason = lines[1].strip() if len(lines) >= 2 else ""
    if not reason:
        reason = "Policy check completed." if policy_allowed else "Request does not meet the policy criteria."
    return policy_allowed, reason


def _is_cancel_request(user_message: str) -> bool:
    """True if user wants to cancel (not refund/return)."""
    msg = (user_message or "").lower()
    has_cancel = "cancel" in msg
    has_refund = "refund" in msg
    has_return = "return" in msg
    return has_cancel and not has_refund and not has_return


def policy_validation_node(state: ChatState, llm_client: LLMClient) -> dict:
    """Resolve order's product; retrieve policy by product; pass full policy object to LLM; set policy_allowed."""
    trace_id = state["trace_id"]
    selected_order_id = state.get("selected_order_id") or ""
    user_message = (state.get("user_message") or "").strip()
    order = get_order_by_id(selected_order_id) if selected_order_id else None
    order_status = (order.get("status") or "").strip() if order else ""
    product_name = (order.get("product_name", "") or "").strip() if order else ""
    product_id = order.get("product_id") if order else None
    order_date = (order.get("order_date") or order.get("created_at") or "").strip() if order else ""
    request_type = "cancel" if _is_cancel_request(user_message) else "refund"

    query = f"product {product_name} refund policy" if product_name else f"order {selected_order_id} refund policy"
    retriever = _get_retriever()
    policy = retriever.retrieve_policy(query, product_id=product_id)
    policy_text = (policy.get("description", "") or "") if policy else ""

    if not policy:
        policy_allowed = False
        policy_reason = "No applicable policy found for this product."
        log_structured(
            logger,
            "policy_checked",
            trace_id=trace_id,
            extra={
                "node": "policy_validation",
                "selected_order_id": selected_order_id,
                "policy_allowed": policy_allowed,
                "reason": "no_policy",
            },
        )
        return {
            "policy_text": "",
            "policy_allowed": policy_allowed,
            "policy_reason": policy_reason,
            "order_status": order_status,
            "request_type": request_type,
        }

    policy_context = _format_policy_for_llm(policy)
    system = load_prompt("policy_validation", policy_context=policy_context)
    user_content = f"Customer request: {user_message or 'Refund/cancel'}. Order: {selected_order_id or 'unknown'}. Product: {product_name or 'unknown'}. Order status: {order_status or 'unknown'}. Order date: {order_date or 'unknown'}."
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_content},
    ]
    response = llm_client.generate(messages, trace_id)
    raw = (response.get("content") or "").strip()
    policy_allowed, policy_reason = _parse_policy_validation_response(raw)

    log_structured(
        logger,
        "policy_checked",
        trace_id=trace_id,
        extra={
            "node": "policy_validation",
            "selected_order_id": selected_order_id,
            "policy_allowed": policy_allowed,
            "policy_reason": policy_reason[:100],
        },
    )
    return {
        "policy_text": policy_text,
        "policy_allowed": policy_allowed,
        "policy_reason": policy_reason,
        "order_status": order_status,
        "request_type": request_type,
    }
