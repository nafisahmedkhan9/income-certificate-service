"""Groq, through its OpenAI-compatible API."""

import logging
from typing import Self

import httpx

from app.ai import checks, prompts, texts
from app.ai.checks import ProviderError
from app.ai.snapshot import Snapshot
from app.config import Settings
from app.models.enums import FallbackReason, Language
from app.schemas.ai import Finding, ReviewContent

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 15
MAX_TOKENS = 3000
MAX_MODEL_FINDINGS = 3


class GroqProvider:
    """Extends a rule-based review. It receives a snapshot, never the database."""

    def __init__(
        self, api_key: str, base_url: str, model: str, transport: httpx.BaseTransport | None = None
    ):
        self.model = model
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=TIMEOUT_SECONDS,
            transport=transport,
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> Self | None:
        if not settings.groq_api_key:
            return None
        return cls(settings.groq_api_key, settings.groq_base_url, settings.chat_model)

    def close(self) -> None:
        self._client.close()

    def extend(self, base: ReviewContent, snapshot: Snapshot, language: Language) -> ReviewContent:
        """Add the model's summary and findings. The rule-based findings always stay."""
        raw = self._complete(snapshot, base.findings, language)
        output = checks.check(raw, snapshot, language)
        known = {(f.type, f.evidence_reference) for f in base.findings}
        extra = [
            f
            for f in output.additional_findings
            if (f.type, f.evidence_reference) not in known
            and f.evidence_reference != "family_size"  # the rules compare it exactly
            and (
                not (f.evidence_reference or "").startswith("document:")
                or f.evidence_reference in snapshot.settled_documents()
            )
        ][:MAX_MODEL_FINDINGS]

        def tidy(text: str) -> str:
            return texts.tidy(text, language)

        return base.model_copy(
            update={
                "summary": tidy(output.summary),
                "suggested_next_step": tidy(output.suggested_next_step),
                "draft_remarks": tidy(output.draft_remarks),
                "findings": [
                    *base.findings,
                    *(
                        Finding(
                            id=f"a{i}",
                            source="ai",
                            type=f.type,
                            severity=f.severity,
                            message=tidy(f.message),
                            evidence_reference=f.evidence_reference,
                            recommendation=tidy(f.recommendation),
                        )
                        for i, f in enumerate(extra, 1)
                    ),
                ],
            }
        )

    def _complete(self, snapshot: Snapshot, findings: list[Finding], language: Language) -> str:
        body = {
            "model": self.model,
            "messages": prompts.messages(snapshot, findings, language),
            "temperature": 0.2,
            "max_completion_tokens": MAX_TOKENS,
            "reasoning_effort": "medium",
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "review",
                    "strict": True,
                    "schema": prompts.response_schema(snapshot),
                },
            },
        }
        try:
            response = self._client.post("/chat/completions", json=body)
        except httpx.TimeoutException:
            raise ProviderError(FallbackReason.TIMEOUT) from None
        except httpx.HTTPError as error:
            raise ProviderError(FallbackReason.PROVIDER_ERROR, type(error).__name__) from None
        if response.status_code == 429:
            raise ProviderError(FallbackReason.RATE_LIMITED)
        if response.status_code != 200:
            raise ProviderError(FallbackReason.PROVIDER_ERROR, f"HTTP {response.status_code}")
        try:
            return response.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError(FallbackReason.INVALID_OUTPUT, "unexpected response") from None
