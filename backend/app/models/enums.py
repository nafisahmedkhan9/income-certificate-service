"""Language-independent identifiers. Display labels belong to the frontend."""

from enum import StrEnum


class Role(StrEnum):
    CLERK = "clerk"
    REVIEWER = "reviewer"
    OFFICER = "officer"


class Status(StrEnum):
    SUBMITTED = "submitted"
    CLERK_REVIEW = "clerk_review"
    REVIEWER_REVIEW = "reviewer_review"
    FINAL_REVIEW = "final_review"
    RETURNED = "returned"
    RESUBMITTED = "resubmitted"  # recorded in events only, never a resting status
    APPROVED = "approved"
    REJECTED = "rejected"


CLOSED_STATUSES = (Status.APPROVED, Status.REJECTED)
REVIEW_STATUSES = (Status.CLERK_REVIEW, Status.REVIEWER_REVIEW, Status.FINAL_REVIEW)
RESTING_STATUSES = tuple(s for s in Status if s is not Status.RESUBMITTED)


class Purpose(StrEnum):
    EDUCATION = "education"
    SCHOLARSHIP = "scholarship"
    MEDICAL = "medical"
    GOVERNMENT_SCHEME = "government_scheme"
    OTHER = "other"


class ApplicantCategory(StrEnum):
    SALARIED = "salaried"
    PENSIONER = "pensioner"
    LANDOWNER = "landowner"
    SELF_EMPLOYED = "self_employed"
    DAILY_WAGE = "daily_wage"
    OTHER = "other"


class Relationship(StrEnum):
    SELF = "self"
    SPOUSE = "spouse"
    FATHER = "father"
    MOTHER = "mother"
    SON = "son"
    DAUGHTER = "daughter"
    BROTHER = "brother"
    SISTER = "sister"
    OTHER = "other"


class DocumentCategory(StrEnum):
    IDENTITY_PROOF = "identity_proof"
    ADDRESS_PROOF = "address_proof"
    INCOME_PROOF = "income_proof"
    AGE_PROOF = "age_proof"
    SELF_DECLARATION = "self_declaration"
    ADDITIONAL = "additional"


class VerificationStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    INVALID = "invalid"
    REQUIRES_CLARIFICATION = "requires_clarification"
    NOT_APPLICABLE = "not_applicable"


class EventCategory(StrEnum):
    WORKFLOW = "workflow"
    RECORD = "record"
    DOCUMENT = "document"
    AI = "ai"


class EventAction(StrEnum):
    SUBMIT = "submit"
    START_REVIEW = "start_review"
    FORWARD = "forward"
    RETURN = "return"
    RESUBMIT = "resubmit"
    ACCEPT_RESUBMISSION = "accept_resubmission"
    APPROVE = "approve"
    REJECT = "reject"
    APPLICATION_UPDATED = "application_updated"
    DOCUMENT_UPLOADED = "document_uploaded"
    DOCUMENT_STATUS_CHANGED = "document_status_changed"
    AI_REVIEW_GENERATED = "ai_review_generated"
    AI_FEEDBACK_RECORDED = "ai_feedback_recorded"


class Language(StrEnum):
    MARATHI = "mr"
    ENGLISH = "en"


class AIProviderName(StrEnum):
    GEMINI = "gemini"
    RULES = "rules"


class FeedbackDecision(StrEnum):
    ACCEPTED = "accepted"
    IGNORED = "ignored"
    OVERRIDDEN = "overridden"
