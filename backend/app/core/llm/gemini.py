"""
GeminiProvider — live LLM extraction provider using Google GenAI SDK.
"""

import json
import os
from typing import Any, Optional
from google import genai
# pyrefly: ignore [missing-import]
from google.genai import types

from app.core.llm.prompts import EXTRACTION_SYSTEM_PROMPT


class GeminiProvider:
    """
    Extracts structured compliance rules using Gemini 2.0 Flash in native JSON mode.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Gemini API key is required when OFFLINE_MODE=false. "
                "Set GEMINI_API_KEY environment variable or pass api_key."
            )
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = "gemini-2.0-flash"

    async def extract_rules(self, full_text: str) -> list[dict[str, Any]]:
        """
        Sends the full document text to Gemini in a single prompt call with JSON mode enabled.
        """
        if not full_text or not full_text.strip():
            return []

        user_prompt = f"""
Here is the full text of the policy document:

--- BEGIN POLICY DOCUMENT ---
{full_text}
--- END POLICY DOCUMENT ---

Extract all testable compliance rules as a JSON array matching the required schema.
""".strip()

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=EXTRACTION_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.1,  # Low temperature for factual extraction
                ),
            )

            raw_text = response.text
            if not raw_text:
                return []

            parsed_json = json.loads(raw_text)

            # Defensive handling: ensure we got a list
            if isinstance(parsed_json, dict) and "rules" in parsed_json:
                parsed_json = parsed_json["rules"]

            if not isinstance(parsed_json, list):
                raise ValueError(f"Expected a JSON list of rules, got {type(parsed_json).__name__}")

            return parsed_json

        except json.JSONDecodeError as e:
            raise ValueError(f"Gemini returned malformed JSON: {e}") from e
        except Exception as e:
            raise RuntimeError(f"Gemini API call failed: {e}") from e
