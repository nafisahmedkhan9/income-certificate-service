"""Typed definition of every allowed system setting, with its default."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import DocumentCategory

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TypeCode = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{2,60}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BilingualLabel(StrictModel):
    mr: Label
    en: Label


class Condition(StrEnum):
    ALWAYS = "always"
    APPLICANT_IS_MINOR = "applicant_is_minor"
    MEDICAL_PURPOSE = "medical_purpose"
    OPTIONAL = "optional"


class ChecklistCategory(StrictModel):
    code: DocumentCategory
    required_when: Condition
    accepted_types: list[TypeCode] = Field(min_length=1)


def _default_checklist() -> list[ChecklistCategory]:
    def category(code: DocumentCategory, when: Condition, types: str) -> ChecklistCategory:
        return ChecklistCategory(code=code, required_when=when, accepted_types=types.split())

    return [
        category(
            DocumentCategory.IDENTITY_PROOF,
            Condition.ALWAYS,
            "aadhaar_card pan_card passport voter_id driving_licence rsby_card mnrega_job_card "
            "government_id_card applicant_photograph",
        ),
        category(
            DocumentCategory.ADDRESS_PROOF,
            Condition.ALWAYS,
            "aadhaar_card ration_card passport voter_id electricity_bill water_bill telephone_bill "
            "driving_licence property_tax_receipt rent_receipt land_record_7_12_8a",
        ),
        category(
            DocumentCategory.INCOME_PROOF,
            Condition.ALWAYS,
            "income_tax_return form_16 salary_certificate pension_certificate "
            "circle_officer_report talathi_report land_record_7_12_8a",
        ),
        category(DocumentCategory.SELF_DECLARATION, Condition.ALWAYS, "self_declaration"),
        category(
            DocumentCategory.AGE_PROOF,
            Condition.APPLICANT_IS_MINOR,
            "birth_certificate school_leaving_certificate bonafide_certificate",
        ),
        category(
            DocumentCategory.ADDITIONAL,
            Condition.MEDICAL_PURPOSE,
            "medical_certificate payment_receipt other",
        ),
    ]


class SystemSettings(StrictModel):
    """Field names are the setting keys."""

    service_days: int = Field(default=15, ge=1, le=365)
    day_type: Literal["calendar", "working"] = "calendar"
    # Monday is 0. At least one working day must remain.
    weekly_offs: set[Annotated[int, Field(ge=0, le=6)]] = Field(default={5, 6}, max_length=6)
    holidays: set[date] = Field(default_factory=set, max_length=1000)
    due_soon_days: int = Field(default=3, ge=0, le=60)
    deadline_on_resubmission: Literal["keep", "restart"] = "keep"
    designated_authority: BilingualLabel = BilingualLabel(mr="नायब तहसीलदार", en="Nayab Tahsildar")
    document_checklist: list[ChecklistCategory] = Field(
        default_factory=_default_checklist, min_length=1
    )


class SettingsUpdate(BaseModel):
    """Only the keys provided are changed."""

    settings: dict[str, Any] = Field(min_length=1, examples=[{"service_days": 15}])
