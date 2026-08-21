"""
The LLMProvider Protocol and factory function.

WHY A PROTOCOL (INTERFACE)?
Your application code calls `provider.extract_rules(text)` and doesn't care
whether it's talking to Gemini's API or a hardcoded mock. This means:
  1. You can develop and test the full pipeline OFFLINE (MockProvider)
  2. You can swap to a different LLM (Claude, GPT) by adding one new class
  3. No application code changes — only the factory function changes

This is called the Strategy Pattern in software design.
"""

import os
from typing import Any, Optional, Protocol, runtime_checkable


@runtime_checkable
class LLMProvider(Protocol):
    """
    Interface that any LLM provider must implement.
    Both GeminiProvider and MockProvider implement this.
    """

    async def extract_rules(self, full_text: str) -> list[dict[str, Any]]:
        """
        Takes the full text of a policy document.
        Returns a list of dictionaries, each representing one extracted rule.
        Each dict should match the schema defined in prompts.py.
        """
        ...


def get_llm_provider(offline_mode: Optional[bool] = None, api_key: Optional[str] = None) -> LLMProvider:
    """
    Factory function: returns MockProvider if offline_mode is True, else GeminiProvider.
    Defaults to reading OFFLINE_MODE environment variable (default: True for safe local testing).
    """
    if offline_mode is None:
        offline_mode = os.getenv("OFFLINE_MODE", "true").lower() in ("true", "1", "yes")

    if offline_mode:
        from app.core.llm.mock import MockProvider
        return MockProvider()

    from app.core.llm.gemini import GeminiProvider
    return GeminiProvider(api_key=api_key)
