"""Static policy store by product (product_id + product details). RAG source; LLM gets full policy object."""

from typing import Any

# Policies keyed by product_id; no order_id. Embedding uses embed_text; LLM gets full object.
POLICIES: list[dict[str, Any]] = [
    {
        "id": "policy_laptop",
        "product_id": 1,
        "product_name": "Laptop",
        "category": "Electronics",
        "description": "Refund within 7 days for unopened items. Contact support for exceptions.",
        "eligibility": "Unopened, original packaging; receipt required.",
        "embed_text": "Laptop Electronics: Refund within 7 days for unopened items. Contact support for exceptions.",
    },
    {
        "id": "policy_headphones",
        "product_id": 2,
        "product_name": "Headphones",
        "category": "Electronics",
        "description": "No refunds after 30 days. Exchanges allowed within 14 days.",
        "eligibility": "Defective items may be exchanged with proof of purchase.",
        "embed_text": "Headphones Electronics: No refunds after 30 days. Exchanges allowed within 14 days.",
    },
    {
        "id": "policy_shoes",
        "product_id": 3,
        "product_name": "Shoes",
        "category": "Fashion",
        "description": "Cancel within 7 days for full refund. After 7 days, store credit only.",
        "eligibility": "Unworn, in original box.",
        "embed_text": "Shoes Fashion: Cancel within 7 days for full refund. After 7 days, store credit only.",
    },
    {
        "id": "policy_backpack",
        "product_id": 4,
        "product_name": "Backpack",
        "category": "Accessories",
        "description": "Refund within 7 days for unopened items. Exchanges within 14 days.",
        "eligibility": "Tags attached; no signs of use.",
        "embed_text": "Backpack Accessories: Refund within 7 days for unopened items. Exchanges within 14 days.",
    },
]
