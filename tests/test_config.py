import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import get_provider_settings


class ProviderConfigTests(unittest.TestCase):
    def test_ollama_provider_defaults(self):
        with patch.dict(os.environ, {"ACTIVE_LLM_PROVIDER": "ollama", "GROQ_API_KEY": ""}, clear=True):
            settings = get_provider_settings()
            self.assertEqual(settings["provider"], "ollama")
            self.assertEqual(settings["model"], "qwen2.5:1.5b")
            self.assertEqual(settings["base_url"], "http://localhost:11434/v1")

    def test_groq_provider_requires_api_key(self):
        with patch.dict(os.environ, {"ACTIVE_LLM_PROVIDER": "groq"}, clear=True):
            with self.assertRaises(ValueError):
                get_provider_settings()


if __name__ == "__main__":
    unittest.main()
