"""Load .env from project root so LOG_LEVEL and API keys are available.

Import this module early (e.g. in main.py before other app imports) so that
os.environ is populated from .env before any code reads LOG_LEVEL or API keys.
"""

from pathlib import Path

from dotenv import load_dotenv

# Project root: app/config/env.py -> config -> app -> project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


def get_env(key: str, default: str | None = None) -> str | None:
    """Return environment variable; values from .env are loaded when this module is imported."""
    import os

    return os.environ.get(key, default)
