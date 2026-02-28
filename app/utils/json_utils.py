"""Safe JSON parsing utilities."""

import json

from app.observability.logger import get_logger

logger = get_logger(__name__)


def safe_parse_json(text: str) -> dict:
    """
    Parse JSON from text. Tries json.loads first; on failure, extracts first { ... } block via regex.
    Raises ValueError if parsing fails.
    """
    if not text or not text.strip():
        raise ValueError("Empty or whitespace-only text cannot be parsed as JSON")

    s = text.strip()

    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass

    start = s.find("{")
    if start != -1:
        depth = 0
        for i, c in enumerate(s[start:], start):
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        parsed = json.loads(s[start : i + 1])
                        logger.warning("safe_parse_json used brace-extraction fallback")
                        return parsed
                    except json.JSONDecodeError:
                        break

    raise ValueError("Could not parse valid JSON from text")
