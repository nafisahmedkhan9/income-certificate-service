"""Checks on model output. Anything that fails is discarded and the rule-based review is used."""

import re
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from app.ai.snapshot import Snapshot
from app.models.enums import FallbackReason, FindingType, Language, Severity

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]

# Decisions, eligibility and claims about authenticity belong to officers. Matching words, not
# meaning, refuses some harmless sentences too; the rule-based review then takes over.
_FORBIDDEN = re.compile(
    r"approv|reject|eligib|entitle|authentic|genuine|forge|fraud|fake|sanction"
    r"|मंजूर|मंजुर|नाकार|फेटाळ|पात्र|अस्वीकार|स्वीकृत|अस्सल|बनावट|फसवणूक",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d[\d,]*")
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_LATIN = re.compile(r"[A-Za-z]")


class ProviderError(Exception):
    def __init__(self, reason: FallbackReason, detail: str = ""):
        super().__init__(detail or reason.value)
        self.reason = reason


class ModelFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: FindingType
    severity: Severity
    message: Text
    evidence_reference: str | None
    recommendation: Text


class ModelOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: Text
    additional_findings: list[ModelFinding] = Field(max_length=10)
    suggested_next_step: Text
    draft_remarks: Text

    def texts(self) -> list[str]:
        return [
            self.summary,
            self.suggested_next_step,
            self.draft_remarks,
            *(t for f in self.additional_findings for t in (f.message, f.recommendation)),
        ]


def _numbers(text: str) -> set[int]:
    """int() also reads Devanagari digits."""
    return {int(n.replace(",", "")) for n in _NUMBER.findall(text)}


def check(raw: str, snapshot: Snapshot, language: Language) -> ModelOutput:
    try:
        output = ModelOutput.model_validate_json(raw)
    except ValidationError as error:
        # Error types only: the message would copy model text into the log.
        problems: list[Any] = [(e["loc"], e["type"]) for e in error.errors()]
        raise ProviderError(FallbackReason.INVALID_OUTPUT, str(problems)) from None

    known = set(snapshot.references())
    for finding in output.additional_findings:
        if finding.evidence_reference is not None and finding.evidence_reference not in known:
            raise ProviderError(FallbackReason.INVALID_OUTPUT, "unknown evidence reference")

    for text in output.texts():
        if match := _FORBIDDEN.search(text):
            raise ProviderError(FallbackReason.UNSAFE_OUTPUT, f"forbidden wording: {match[0]}")

    invented = {n for t in output.texts() for n in _numbers(t) if n >= 1000}
    invented -= _numbers(snapshot.to_json())
    if invented:
        raise ProviderError(FallbackReason.INVALID_OUTPUT, "a figure is not in the application")

    for text in (output.summary, output.suggested_next_step, output.draft_remarks):
        marathi = len(_DEVANAGARI.findall(text)) > len(_LATIN.findall(text))
        if marathi != (language is Language.MARATHI):
            raise ProviderError(FallbackReason.INVALID_OUTPUT, "wrong language")
    return output
