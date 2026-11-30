import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)


def get_provider_settings() -> dict:
    """Return the active LLM provider settings from the environment."""
    provider = os.getenv("ACTIVE_LLM_PROVIDER", "groq").strip().lower()

    if provider == "ollama":
        return {
            "provider": "ollama",
            "model": "qwen2.5:1.5b",
            "base_url": "http://localhost:11434/v1",
            "api_key": "ollama-local",
        }

    if provider == "groq":
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set.")
        return {
            "provider": "groq",
            "model": "llama-3.3-70b-versatile",
            "base_url": "https://api.groq.com/openai/v1",
            "api_key": api_key,
        }

    raise ValueError("ACTIVE_LLM_PROVIDER must be either 'groq' or 'ollama'.")
