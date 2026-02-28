"""Load system prompts from app/prompts/prompts.json. Supports placeholders via kwargs."""

import json
from pathlib import Path

_PROMPTS_PATH = Path(__file__).resolve().parent / "prompts.json"

_cached: dict[str, str] | None = None


def _load_prompts() -> dict[str, str]:
    global _cached
    if _cached is None:
        _cached = json.loads(_PROMPTS_PATH.read_text())
    return _cached


def get_prompt(name: str, **kwargs: str) -> str:
    """
    Return the system prompt for the given name.
    Pass placeholder values as kwargs (e.g. policy_context="..." for policy_query, policy_validation).
    Raises KeyError if name is unknown.
    """
    prompts = _load_prompts()
    if name not in prompts:
        raise KeyError(f"Unknown prompt: {name}. Available: {list(prompts.keys())}")
    template = prompts[name].strip()
    if kwargs:
        return template.format(**kwargs)
    return template


def list_prompts() -> list[str]:
    """Return list of available prompt names."""
    return list(_load_prompts().keys())
