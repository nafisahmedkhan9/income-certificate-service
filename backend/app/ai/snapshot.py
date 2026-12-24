"""The only view of an application that AI code receives.

It is immutable and redacted, and gives no access to the database or the workflow, so nothing in
app/ai can change a record or make a decision.
"""

import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass

_LONG_NUMBER = re.compile(r"\d(?:[ -]?\d){7,}")  # Aadhaar, phone, account or reference numbers
_EMAIL = re.compile(r"\S+@\S+")
MAX_TEXT = 500


class Redactor:
    """Removes known names and places, long numbers and email addresses from free text.

    It knows only the spellings on record. A name written in another script is not recognized.
    """

    def __init__(self, names: Iterable[str], places: Iterable[str]):
        self._patterns = [
            (self._pattern(names), "[name]"),
            (self._pattern(places), "[place]"),
        ]

    @staticmethod
    def _pattern(phrases: Iterable[str]) -> re.Pattern[str] | None:
        words = {p for p in phrases if p} | {w for p in phrases for w in p.split()}
        words = {w.strip(".,()") for w in words}
        # Longest first. The start must be a word start, because short names also occur inside
        # ordinary words. Marathi adds endings to names, so only Latin words need an end: "Tal"
        # in an address must not match "Talathi".
        # House numbers are not names, and would also match the start of an amount.
        ordered = sorted(
            (w for w in words if len(w) >= 3 and not w.isdecimal()), key=len, reverse=True
        )
        if not ordered:
            return None
        joined = "|".join(
            re.escape(w) + ("(?![A-Za-z])" if w[-1].isascii() else "") for w in ordered
        )
        return re.compile(rf"(?<![\w\u0900-\u097f])(?:{joined})", re.IGNORECASE)

    def __call__(self, text: str | None) -> str | None:
        if not text:
            return None
        text = _EMAIL.sub("[email]", text)
        text = _LONG_NUMBER.sub("[number]", text)
        for pattern, label in self._patterns:
            if pattern:
                text = pattern.sub(label, text)
        return text[:MAX_TEXT]


@dataclass(frozen=True)
class Member:
    number: int
    relationship: str
    occupation: str | None
    annual_income: int
    income_source: str | None


@dataclass(frozen=True)
class DocumentEntry:
    document_type: str | None
    status: str
    remarks: str | None


@dataclass(frozen=True)
class DocumentGroup:
    category: str
    required: bool
    state: str  # missing, unresolved or resolved
    documents: tuple[DocumentEntry, ...]


@dataclass(frozen=True)
class Remark:
    number: int  # position on the Officer remarks tab
    role: str
    action: str
    text: str


@dataclass(frozen=True)
class Correction:
    number: int
    returned_from: str
    reason: str
    response: str | None


@dataclass(frozen=True)
class Snapshot:
    stage: str
    deadline: str  # overdue, due_soon or normal
    purpose: str
    purpose_details: str | None
    applicant_category: str
    applicant_is_minor: bool
    income_year: str
    annual_family_income: int
    family_members_income_total: int
    income_difference: int
    family_size: int
    members: tuple[Member, ...]
    documents: tuple[DocumentGroup, ...]
    remarks: tuple[Remark, ...]
    corrections: tuple[Correction, ...]

    def references(self) -> list[str]:
        """Evidence a finding may point to."""
        return [
            "annual_family_income",
            "family_size",
            "family_members",
            *(["purpose_details"] if self.purpose_details or self.purpose == "other" else []),
            "due_at",
            *(f"member:{m.number}" for m in self.members),
            *(f"document:{d.category}" for d in self.documents),
            *(f"remark:{r.number}" for r in self.remarks),
            *(f"correction:{c.number}" for c in self.corrections),
        ]

    def settled_documents(self) -> set[str]:
        """References of documents an officer has looked at. The rule-based checks fully describe
        the others: they are missing, or received and waiting to be checked."""
        return {
            f"document:{g.category}"
            for g in self.documents
            if any(d.status != "pending" for d in g.documents)
        }

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    def describe(self) -> str:
        """What was shared, for the stored review."""
        return (
            f"Redacted snapshot: {len(self.members)} family members, "
            f"{len(self.documents)} document categories, {len(self.remarks)} remarks, "
            f"{len(self.corrections)} corrections. No names, addresses, files or reference numbers."
        )
