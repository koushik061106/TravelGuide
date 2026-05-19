"""
Application configuration loaded from environment variables via python-dotenv.

Imported as a module-level singleton:
    from utils.config import settings

The app will crash with a clear message at startup if any required key is missing.
"""

import os
from functools import lru_cache

from dotenv import load_dotenv

# Load .env before anything reads os.environ
load_dotenv()


class Settings:
    """Typed access to environment variables.

    Required vars:
        OPENROUTER_API_KEY  — OpenRouter key (sk-or-...) for the agent LLM.

    Optional vars:
        LOG_LEVEL           — Logging verbosity (default: INFO).
    """

    def __init__(self) -> None:
        self.openrouter_api_key: str = self._require("OPENROUTER_API_KEY")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    @staticmethod
    def _require(key: str) -> str:
        """Return the value of *key* or raise a descriptive EnvironmentError."""
        value = os.getenv(key)
        if not value:
            raise EnvironmentError(
                f"[TravelGuide] Required environment variable '{key}' is not set. "
                f"Please add it to your .env file and restart."
            )
        return value


@lru_cache(maxsize=1)
def _get_settings() -> Settings:
    return Settings()


# Module-level singleton — import this everywhere
settings: Settings = _get_settings()
