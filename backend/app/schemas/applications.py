import unicodedata
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.models.enums import (
    ApplicantCategory,
    DocumentCategory,
    EventAction,
    EventCategory,
    Purpose,
    Relationship,
    Role,
    Status,
    VerificationStatus,
)

MIN_REMARKS = 10


def normalize(value: Any) -> Any:
    """One Unicode form for Marathi text, so equal-looking text is stored and searched alike."""
    return unicodedata.normalize("NFC", value).strip() if isinstance(value, str) else value


def _check_income_year(value: str) -> str:
    if (int(value[:4]) + 1) % 100 != int(value[5:]):
        raise ValueError("The second year must follow the first")
    return value


def _text(max_length: int, min_length: int = 1):
    return Annotated[
        str,
        BeforeValidator(normalize),
        StringConstraints(min_length=min_length, max_length=max_length),
    ]


Name = _text(120, 2)
ShortText = _text(120)
LongText = _text(500)
Remarks = _text(2000, MIN_REMARKS)
Rupees = Annotated[int, Field(ge=0, le=10_000_000_000)]
IncomeYear = Annotated[
    str, StringConstraints(pattern=r"^20\d{2}-\d{2}$"), AfterValidator(_check_income_year)
]


class Stage(StrEnum):
    CLERK = "clerk"
    REVIEWER = "reviewer"
    OFFICER = "officer"
    APPLICANT = "applicant"
    CLOSED = "closed"


STAGE_STATUSES: dict[Stage, tuple[Status, ...]] = {
    Stage.CLERK: (Status.SUBMITTED, Status.CLERK_REVIEW),
    Stage.REVIEWER: (Status.REVIEWER_REVIEW,),
    Stage.OFFICER: (Status.FINAL_REVIEW,),
    Stage.APPLICANT: (Status.RETURNED,),
    Stage.CLOSED: (Status.APPROVED, Status.REJECTED),
}
STAGE_OF = {status: stage for stage, statuses in STAGE_STATUSES.items() for status in statuses}


class Priority(StrEnum):
    OVERDUE = "overdue"
    DUE_SOON = "due_soon"
    NORMAL = "normal"
    CLOSED = "closed"


class AllowedAction(StrEnum):
    START_REVIEW = "start_review"
    FORWARD = "forward"
    RETURN = "return"
    RESUBMIT = "resubmit"
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"
    UPLOAD_DOCUMENT = "upload_document"
    VERIFY_DOCUMENT = "verify_document"
    USE_AI = "use_ai"


# Requests


class FamilyMemberIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    relationship: Relationship
    occupation: ShortText | None = None
    annual_income: Rupees = 0
    income_source: ShortText | None = None


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicant_name: Name
    applicant_address: LongText
    village: ShortText
    taluka: ShortText
    district: ShortText
    income_year: IncomeYear
    annual_family_income: Rupees
    family_size: int = Field(ge=1, le=50)
    purpose: Purpose
    purpose_details: LongText | None = None
    applicant_category: ApplicantCategory
    applicant_is_minor: bool = False
    payment_reference: ShortText | None = None
    family_members: list[FamilyMemberIn] = Field(min_length=1, max_length=50)


NULLABLE_FIELDS = {"purpose_details", "payment_reference"}


class ApplicationChanges(BaseModel):
    """Only the fields provided are changed. A family list replaces the previous one."""

    model_config = ConfigDict(extra="forbid")

    applicant_name: Name | None = None
    applicant_address: LongText | None = None
    village: ShortText | None = None
    taluka: ShortText | None = None
    district: ShortText | None = None
    income_year: IncomeYear | None = None
    annual_family_income: Rupees | None = None
    family_size: int | None = Field(default=None, ge=1, le=50)
    purpose: Purpose | None = None
    purpose_details: LongText | None = None
    applicant_category: ApplicantCategory | None = None
    applicant_is_minor: bool | None = None
    payment_reference: ShortText | None = None
    family_members: list[FamilyMemberIn] | None = Field(default=None, min_length=1, max_length=50)

    @model_validator(mode="after")
    def _no_null_for_required_fields(self) -> Self:
        for name in self.model_fields_set - NULLABLE_FIELDS - {"version"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self


class ApplicationUpdate(ApplicationChanges):
    version: int


class VersionedRequest(BaseModel):
    """`version` is the application version the officer was looking at."""

    version: int


class DecisionRequest(VersionedRequest):
    remarks: Remarks
    acknowledge_unresolved: bool = False


class ReasonRequest(VersionedRequest):
    reason: Remarks


class ResubmitRequest(VersionedRequest):
    remarks: Remarks
    changes: ApplicationChanges | None = None


class DocumentVerify(BaseModel):
    status: VerificationStatus
    remarks: Annotated[str, BeforeValidator(normalize), StringConstraints(max_length=2000)] | None = (
        None
    )


# Responses


class OfficerOut(BaseModel):
    id: int
    name: str
    name_mr: str | None
    role: Role


class ApplicationSummary(BaseModel):
    id: int
    reference_number: str
    applicant_name: str
    village: str
    taluka: str
    purpose: Purpose
    annual_family_income: int
    status: Status
    stage: Stage
    priority: Priority
    submitted_at: datetime
    due_at: datetime
    decided_at: datetime | None
    days_pending: int
    assigned_to: OfficerOut | None
    last_remarks: str | None


class ApplicationPage(BaseModel):
    items: list[ApplicationSummary]
    total: int
    page: int
    page_size: int


class FilterOptions(BaseModel):
    talukas: list[str]
    villages: list[str]


class FamilyMemberOut(BaseModel):
    id: int
    name: str
    relationship: Relationship
    occupation: str | None
    annual_income: int
    income_source: str | None


class DocumentOut(BaseModel):
    id: int
    application_id: int
    category: DocumentCategory
    document_type: str | None
    file_name: str | None
    mime_type: str | None
    size_bytes: int | None
    has_file: bool
    is_current: bool
    verification_status: VerificationStatus
    remarks: str | None
    uploaded_at: datetime | None
    verified_by: OfficerOut | None
    verified_at: datetime | None


class ChecklistState(StrEnum):
    MISSING = "missing"
    UNRESOLVED = "unresolved"
    RESOLVED = "resolved"


class ChecklistItem(BaseModel):
    category: DocumentCategory
    required: bool
    state: ChecklistState
    accepted_types: list[str]
    documents: list[DocumentOut]


class CorrectionOut(BaseModel):
    id: int
    returned_from: Status
    correction_reason: str
    requested_by: OfficerOut
    created_at: datetime
    resubmitted_at: datetime | None
    resubmission_remarks: str | None


class ApplicationDetail(ApplicationSummary):
    version: int
    applicant_address: str
    district: str
    income_year: str
    family_size: int
    purpose_details: str | None
    applicant_category: ApplicantCategory
    applicant_is_minor: bool
    payment_reference: str | None
    family_members: list[FamilyMemberOut]
    checklist: list[ChecklistItem]
    corrections: list[CorrectionOut]
    allowed_actions: list[AllowedAction]


class EventOut(BaseModel):
    id: int
    category: EventCategory
    action: EventAction
    actor_name: str
    actor_name_mr: str | None
    actor_role: Role
    from_status: Status | None
    to_status: Status
    remarks: str | None
    correction_id: int | None
    details: dict[str, Any] | None
    created_at: datetime


SortKey = Literal["priority", "submitted_at", "-submitted_at", "due_at", "-due_at"]
