"""System prompts for LLM calls. Load from app/prompts/ for documentation and structure."""

from app.prompts.loader import get_prompt, list_prompts, load_prompt

__all__ = ["get_prompt", "list_prompts", "load_prompt"]
