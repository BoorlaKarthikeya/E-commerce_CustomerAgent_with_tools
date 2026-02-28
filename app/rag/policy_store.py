"""Static policy store by product (product_id + product details). RAG source; LLM gets full policy object."""

from typing import Any

# Policies keyed by product_id; no order_id. Embedding uses embed_text; LLM gets full object.
POLICIES: list[dict[str, Any]] = [
    {
        "id": "policy_laptop",
        "product_id": 1,
        "product_name": "Laptop",
        "category": "Electronics",
        "description": "Cancel when in_transit. Refund when delivered within 7 days for unopened items. Contact support for exceptions.",
        "eligibility": "Unopened, original packaging; receipt required.",
        "embed_text": "Laptop Electronics: Cancel when in_transit. Refund when delivered within 7 days for unopened items.",
    },
    {
        "id": "policy_headphones",
        "product_id": 2,
        "product_name": "Headphones",
        "category": "Electronics",
        "description": "Cancel when in_transit. Refund when delivered within 30 days. Exchanges within 14 days of delivery.",
        "eligibility": "Defective items may be exchanged with proof of purchase.",
        "embed_text": "Headphones Electronics: Cancel when in_transit. Refund when delivered within 30 days. Exchanges within 14 days.",
    },
    {
        "id": "policy_shoes",
        "product_id": 3,
        "product_name": "Shoes",
        "category": "Fashion",
        "description": "Cancel when in_transit. Refund when delivered within 7 days. After 7 days, store credit only.",
        "eligibility": "Unworn, in original box.",
        "embed_text": "Shoes Fashion: Cancel when in_transit. Refund when delivered within 7 days. After 7 days, store credit only.",
    },
    {
        "id": "policy_backpack",
        "product_id": 4,
        "product_name": "Backpack",
        "category": "Accessories",
        "description": "Cancel when in_transit. Refund when delivered within 7 days for unopened items. Exchanges within 14 days.",
        "eligibility": "Tags attached; no signs of use.",
        "embed_text": "Backpack Accessories: Cancel when in_transit. Refund when delivered within 7 days. Exchanges within 14 days.",
    },
]
