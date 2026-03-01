# Prompts folder – centralized system prompts

**Date:** 2026-02-28

## Overview

All LLM system prompts live in a single `prompts.json` file in `app/prompts/`. Nodes retrieve prompts via `get_prompt(name, **kwargs)`; placeholders (e.g. `{policy_context}`) are substituted from kwargs.

## Structure

```
app/prompts/
  __init__.py       # exports get_prompt, list_prompts
  loader.py         # loads prompts.json; get_prompt(name, **kwargs) for placeholder substitution
  prompts.json      # all prompts; placeholders use {placeholder_name}
  README.md         # prompt index and usage
```

## Usage

```python
from app.prompts import get_prompt

# No placeholders
system_text = get_prompt("reasoning")

# With placeholders
system_text = get_prompt("policy_query", policy_context=json.dumps(policy))
```

## Prompts and placeholders

| Prompt | Placeholders | Node | Purpose |
|--------|--------------|------|---------|
| intent_router | none | intent_router_node | Classify user intent |
| reasoning | none | reasoning_node | Tool orchestration for recommendations/price compare |
| policy_query | `{policy_context}` | policy_query_node | Answer policy questions |
| policy_validation | `{policy_context}` | policy_validation_node | ALLOW/DISALLOW decision |
| price_compare | none | price_compare_node | Price comparison tool use |
| triage | none | triage_node | Issue type classification |

## Adding a prompt

1. Add a new key to `prompts.json` with the prompt text.
2. Use `{placeholder_name}` for dynamic values.
3. Call `get_prompt("name", placeholder_name=value)` from the node.
