"""Rule-based checks. They always run, need no account, and give the same answer every time."""

from app.ai.labels import LABELS
from app.ai.snapshot import Snapshot
from app.ai.texts import TEXTS, number, rupees
from app.models.enums import FindingType, Language, Role, Severity, Status, VerificationStatus
from app.schemas.ai import Finding, ReviewContent

_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}
LARGE_DIFFERENCE = 0.2  # share of the declared income
MAX_QUOTE = 200


def _quote(text: str) -> str:
    return text if len(text) <= MAX_QUOTE else text[: MAX_QUOTE - 1].rstrip() + "…"


def find(s: Snapshot, language: Language) -> list[Finding]:
    texts, labels = TEXTS[language], LABELS[language]
    found: list[Finding] = []

    def add(kind: FindingType, severity: Severity, key: str, reference: str | None, **values):
        message, recommendation = texts[key]
        found.append(
            Finding(
                id="", source="rules", type=kind, severity=severity,
                message=message.format(**values),
                evidence_reference=reference, recommendation=recommendation,
            )
        )

    unchecked = []
    for group in s.documents:
        name, reference = labels["documentCategory"][group.category], f"document:{group.category}"
        statuses = {d.status for d in group.documents}
        if group.state == "resolved":
            continue
        if group.state == "missing":
            if group.required:
                add(FindingType.MISSING_DOCUMENT, Severity.MEDIUM, "missing_document", reference,
                    document=name)
        elif VerificationStatus.INVALID in statuses:
            add(FindingType.UNRESOLVED_OBSERVATION, Severity.HIGH, "invalid_document", reference,
                document=name)
        elif VerificationStatus.REQUIRES_CLARIFICATION in statuses:
            add(FindingType.UNRESOLVED_OBSERVATION, Severity.MEDIUM, "unclear_document", reference,
                document=name)
        else:
            unchecked.append((name, reference))
    if unchecked:
        add(FindingType.VERIFICATION_POINT, Severity.LOW, "unchecked",
            unchecked[0][1] if len(unchecked) == 1 else None,
            documents=", ".join(name for name, _ in unchecked))

    if s.income_difference:
        large = s.income_difference >= LARGE_DIFFERENCE * s.annual_family_income
        add(FindingType.POSSIBLE_INCONSISTENCY, Severity.HIGH if large else Severity.MEDIUM,
            "income_difference", "annual_family_income",
            amount=rupees(s.income_difference, language))
    if s.annual_family_income == 0:
        add(FindingType.VERIFICATION_POINT, Severity.MEDIUM, "zero_income", "annual_family_income")
    if s.family_size != len(s.members):
        add(FindingType.POSSIBLE_INCONSISTENCY, Severity.MEDIUM, "family_size", "family_size",
            size=number(s.family_size, language), listed=number(len(s.members), language))
    without_source = [m.number for m in s.members if m.annual_income and not m.income_source]
    if without_source:
        add(FindingType.MISSING_INFORMATION, Severity.LOW, "income_source",
            f"member:{without_source[0]}" if len(without_source) == 1 else "family_members",
            members=", ".join(number(n, language) for n in without_source))
    if s.purpose == "other" and not s.purpose_details:
        add(FindingType.MISSING_INFORMATION, Severity.LOW, "purpose_details", "purpose_details")
    if s.corrections:
        latest = s.corrections[-1]
        add(FindingType.UNRESOLVED_OBSERVATION, Severity.MEDIUM, "correction",
            f"correction:{latest.number}", reason=_quote(latest.reason))
    if s.deadline in ("overdue", "due_soon"):
        add(FindingType.VERIFICATION_POINT,
            Severity.HIGH if s.deadline == "overdue" else Severity.MEDIUM, s.deadline, "due_at")

    found.sort(key=lambda f: _ORDER[f.severity])
    return [f.model_copy(update={"id": f"r{i}"}) for i, f in enumerate(found, 1)]


def review(s: Snapshot, language: Language) -> ReviewContent:
    texts, labels, findings = TEXTS[language], LABELS[language], find(s, language)
    required = [d for d in s.documents if d.required]
    counts = {
        "done": number(sum(d.state == "resolved" for d in required), language),
        "required": number(len(required), language),
    }
    summary = [
        texts["summary"].format(
            purpose=labels["purpose"][s.purpose],
            year=s.income_year,
            declared=rupees(s.annual_family_income, language),
            total=rupees(s.family_members_income_total, language),
            **counts,
        )
    ]
    if s.corrections:
        summary.append(
            texts["summary_corrections"].format(count=number(len(s.corrections), language))
        )
    if s.stage != Status.CLERK_REVIEW:
        # The latest remark of each earlier officer.
        for role in (Role.CLERK, Role.REVIEWER):
            remarks = [r for r in s.remarks if r.role == role]
            if remarks:
                summary.append(
                    texts["summary_remark"].format(
                        role=labels["role"][role], text=_quote(remarks[-1].text)
                    )
                )

    # The deadline is about the work, not the applicant, so it stays out of the draft.
    substantive = [f for f in findings if f.evidence_reference != "due_at"]
    points = [f.message for f in substantive]
    draft = texts["draft"].format(**counts) + " "
    draft += texts["draft_points"].format(points=" ".join(points)) if points else texts["draft_none"]
    return ReviewContent(
        summary=" ".join(summary),
        findings=findings,
        suggested_next_step=substantive[0].recommendation if substantive else texts["next_step"],
        draft_remarks=draft,
        limitations=texts["limitations"],
        disclaimer=texts["disclaimer"],
    )
