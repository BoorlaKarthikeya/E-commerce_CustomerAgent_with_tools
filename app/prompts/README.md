# System prompts

All LLM system prompts live in `prompts.json` for better documentation and project structure. Nodes retrieve them via `get_prompt(name, **kwargs)` from `app.prompts`.

## Structure

- **prompts.json** – Single JSON file with all prompts. Placeholders use `{placeholder_name}` syntax.
- **loader.py** – `get_prompt(name, **kwargs)` loads and substitutes placeholders via `.format(**kwargs)`.

## Prompts and placeholders

| Name | Placeholders | Used by |
|------|--------------|---------|
| intent_router | none | intent_router_node |
| reasoning | none | reasoning_node |
| policy_query | `{policy_context}` | policy_query_node |
| policy_validation | `{policy_context}` | policy_validation_node |
| price_compare | none | price_compare_node |
| triage | none | triage_node |

## Usage

```python
from app.prompts import get_prompt

# No placeholders
system_text = get_prompt("reasoning")

# With placeholders
system_text = get_prompt("policy_query", policy_context=json.dumps(policy))
```

## Adding a prompt

1. Add a new key to `prompts.json` with the prompt text.
2. Use `{placeholder_name}` for any dynamic values.
3. Call `get_prompt("name", placeholder_name=value)` from the node.
