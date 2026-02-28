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


def load_prompt(key: str, **kwargs: str) -> str:
    """
    Load prompt from prompts.json by key.
    Pass placeholder values as kwargs (e.g. policy_context="...", state_context="...").
    Raises KeyError if key is unknown.
    """
    prompts = _load_prompts()
    if key not in prompts:
        raise KeyError(f"Unknown prompt: {key}. Available: {list(prompts.keys())}")
    template = prompts[key].strip()
    if kwargs:
        for k, v in kwargs.items():
            template = template.replace("{" + k + "}", str(v))
        return template
    return template


def get_prompt(name: str, **kwargs: str) -> str:
    """Alias for load_prompt."""
    return load_prompt(name, **kwargs)


def list_prompts() -> list[str]:
    """Return list of available prompt names."""
    return list(_load_prompts().keys())
