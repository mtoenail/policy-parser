"""
Policy Ingestion Service — extracts text from PDF and transforms it into validated PolicyRule IR.
"""

import io
from typing import Any, BinaryIO, List, Optional, Tuple, Union
# pyrefly: ignore [missing-import]
import pdfplumber
from pydantic import ValidationError

from app.core.llm.provider import LLMProvider, get_llm_provider
from app.schemas.rule import PolicyRule, RuleStatus


class IngestionService:
    """
    Orchestrates: PDF text extraction -> LLM extraction -> Pydantic validation.
    """

    @staticmethod
    def extract_text_from_pdf(pdf_source: Union[str, bytes, BinaryIO]) -> str:
        """
        Extracts clean text from all pages of a PDF file using pdfplumber.
        """
        text_chunks: List[str] = []

        if isinstance(pdf_source, bytes):
            pdf_file = io.BytesIO(pdf_source)
        else:
            pdf_file = pdf_source

        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_chunks.append(page_text.strip())

        return "\n\n".join(text_chunks)

    @classmethod
    async def process_policy_text(
        cls,
        text: str,
        provider: Optional[LLMProvider] = None,
        policy_id: Optional[Any] = None,
    ) -> Tuple[List[PolicyRule], List[dict]]:
        """
        Takes policy text, runs extraction through the provider, and validates each rule with Pydantic.
        Returns:
            (valid_rules, malformed_raw_rules)
        """
        if not provider:
            provider = get_llm_provider()

        raw_rules = await provider.extract_rules(text)
        valid_rules: List[PolicyRule] = []
        errors: List[dict] = []

        for raw_rule in raw_rules:
            try:
                # Ensure status is DRAFT upon extraction
                rule_data = dict(raw_rule)
                rule_data["status"] = RuleStatus.DRAFT
                if policy_id:
                    rule_data["policy_id"] = policy_id

                rule = PolicyRule(**rule_data)
                valid_rules.append(rule)
            except (ValidationError, TypeError, ValueError) as err:
                errors.append({
                    "raw": raw_rule,
                    "error": str(err),
                })

        return valid_rules, errors
