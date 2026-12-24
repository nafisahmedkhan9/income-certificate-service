"""Creates, lists and rates AI reviews. Nothing here changes an application."""

import logging

from sqlalchemy.orm import Session

from app.ai import rules
from app.ai.checks import ProviderError
from app.ai.groq import GroqProvider
from app.ai.snapshot import Correction, DocumentEntry, DocumentGroup, Member, Redactor, Remark, Snapshot
from app.database import Database
from app.models import AIFindingFeedback, AIReview, Application, User
from app.models.enums import (
    AIProviderName,
    EventAction,
    EventCategory,
    FallbackReason,
    Language,
)
from app.repositories import ai_reviews as repo
from app.repositories import applications as applications_repo
from app.repositories import events, users
from app.schemas.ai import AIReviewOut, FeedbackOut, FeedbackRequest, FindingOut, ReviewContent
from app.security.permissions import Capability
from app.services import access
from app.services import settings as settings_service
from app.services.applications import checklist_out, make_clock, officer_out
from app.services.workflow_rules import AI_STATUSES
from app.utils.errors import AppError
from app.utils.time import utc_now

logger = logging.getLogger(__name__)

MAX_REMARKS = 10


def _get_for_ai(db: Session, user: User, application_id: int) -> Application:
    return access.get_for_change(db, user, application_id, Capability.USE_AI, AI_STATUSES)


def build_snapshot(db: Session, application: Application) -> Snapshot:
    settings = settings_service.load(db)
    row = applications_repo.get_summary(db, application.id, make_clock(settings))
    history = [
        event
        for event, _ in events.history(db, application.id, EventCategory.WORKFLOW)
        if event.remarks
    ]
    members = sorted(application.family_members, key=lambda m: m.id)
    officers = users.list_all(db)
    clean = Redactor(
        names=[
            application.applicant_name,
            *(m.name for m in members),
            *(o.name for o in officers),
            *(o.name_mr or "" for o in officers),
        ],
        places=[
            application.applicant_address,
            application.village,
            application.taluka,
            application.district,
        ],
    )
    total = sum(m.annual_income for m in members)
    return Snapshot(
        stage=application.status,
        deadline=row.priority,
        purpose=application.purpose,
        purpose_details=clean(application.purpose_details),
        applicant_category=application.applicant_category,
        applicant_is_minor=bool(application.applicant_is_minor),
        income_year=application.income_year,
        annual_family_income=application.annual_family_income,
        family_members_income_total=total,
        income_difference=abs(total - application.annual_family_income),
        family_size=application.family_size,
        members=tuple(
            Member(
                number=i,
                relationship=m.relationship_,
                occupation=clean(m.occupation),
                annual_income=m.annual_income,
                income_source=clean(m.income_source),
            )
            for i, m in enumerate(members, 1)
        ),
        documents=tuple(
            DocumentGroup(
                category=item.category.value,
                required=item.required,
                state=item.state.value,
                documents=tuple(
                    DocumentEntry(
                        document_type=d.document_type,
                        status=d.verification_status.value,
                        remarks=clean(d.remarks),
                    )
                    for d in item.documents
                ),
            )
            for item in checklist_out(application, settings, {})
            if item.required or item.documents
        ),
        remarks=tuple(
            Remark(number=i, role=e.actor_role, action=e.action, text=clean(e.remarks) or "")
            for i, e in enumerate(history, 1)
        )[-MAX_REMARKS:],
        corrections=tuple(
            Correction(
                number=i,
                returned_from=c.returned_from,
                reason=clean(c.correction_reason) or "",
                response=clean(c.resubmission_remarks),
            )
            for i, c in enumerate(sorted(application.corrections, key=lambda c: c.id), 1)
        ),
    )


def generate(
    db: Session,
    database: Database,
    provider: GroqProvider | None,
    user: User,
    application_id: int,
    language: Language,
) -> AIReviewOut:
    application = _get_for_ai(db, user, application_id)
    version, stage = application.version, application.status
    existing = repo.latest(db, application_id, stage=stage, language=language, version=version)
    if existing and (existing.provider == AIProviderName.GROQ or provider is None):
        return _out(db, application, [existing])[0]  # nothing changed, so nothing new to say
    snapshot = build_snapshot(db, application)
    db.close()  # hold no connection while waiting for the provider

    content = rules.review(snapshot, language)
    reason: FallbackReason | None = None
    if provider is None:
        reason = FallbackReason.NOT_CONFIGURED
    else:
        try:
            content = provider.extend(content, snapshot, language)
        except ProviderError as error:
            reason = error.reason
            logger.warning("AI provider not used (%s): %s", reason.value, error)

    with database.write_session() as write:
        application = _get_for_ai(write, user, application_id)
        if application.status != stage:
            raise access.invalid_transition()
        used = AIProviderName.RULES if reason else AIProviderName.GROQ
        review = AIReview(
            application_id=application_id,
            officer_id=user.id,
            stage=stage,
            language=language.value,
            provider=used.value,
            model=None if reason else provider.model,
            fallback_reason=reason.value if reason else None,
            application_version=version,
            request_summary=snapshot.describe(),
            response_json=content.model_dump_json(),
            created_at=utc_now(),
        )
        write.add(review)
        write.flush()
        events.record(
            write, application, user, EventAction.AI_REVIEW_GENERATED, review.created_at,
            category=EventCategory.AI,
            details={"review_id": review.id, "provider": used.value},
        )
        result = _out(write, application, [review])[0]
        write.commit()
        return result


def list_reviews(db: Session, application_id: int) -> list[AIReviewOut]:
    application = access.get_application(db, application_id)
    return _out(db, application, repo.for_application(db, application_id))


def record_feedback(
    db: Session, user: User, review_id: int, finding_id: str, data: FeedbackRequest
) -> FeedbackOut:
    access.ensure_capability(user, Capability.USE_AI)
    review = repo.get(db, review_id)
    if review is None:
        raise AppError(404, "NOT_FOUND", "The AI review was not found.")
    application = _get_for_ai(db, user, review.application_id)
    if review.officer_id != user.id:
        raise AppError(403, "NOT_ASSIGNED", "Another officer asked for this review.")
    content = ReviewContent.model_validate_json(review.response_json)
    finding = next((f for f in content.findings if f.id == finding_id), None)
    if finding is None:
        raise AppError(404, "NOT_FOUND", "The finding was not found.")

    now = utc_now()
    feedback = repo.feedback_for(db, review_id, finding_id)
    if feedback is None:
        feedback = AIFindingFeedback(ai_review_id=review_id, finding_id=finding_id)
        db.add(feedback)
    feedback.officer_id = user.id
    feedback.decision = data.decision.value
    feedback.remarks = data.remarks or None
    feedback.created_at = now
    events.record(
        db, application, user, EventAction.AI_FEEDBACK_RECORDED, now,
        category=EventCategory.AI, remarks=feedback.remarks,
        details={
            "review_id": review_id,
            "finding_id": finding_id,
            "decision": feedback.decision,
            "message": finding.message,
        },
    )
    db.commit()
    return _feedback_out(feedback)


def _feedback_out(feedback: AIFindingFeedback) -> FeedbackOut:
    return FeedbackOut(
        decision=feedback.decision, remarks=feedback.remarks, created_at=feedback.created_at
    )


def _out(db: Session, application: Application, reviews) -> list[AIReviewOut]:
    officers = users.by_ids(db, [r.officer_id for r in reviews])
    given = {
        (f.ai_review_id, f.finding_id): _feedback_out(f)
        for f in repo.feedback(db, [r.id for r in reviews])
    }
    result = []
    for review in reviews:
        content = ReviewContent.model_validate_json(review.response_json)
        result.append(
            AIReviewOut(
                **content.model_dump(exclude={"findings"}),
                findings=[
                    FindingOut(**f.model_dump(), feedback=given.get((review.id, f.id)))
                    for f in content.findings
                ],
                id=review.id,
                application_id=review.application_id,
                officer=officer_out(officers[review.officer_id]),
                stage=review.stage,
                language=review.language,
                provider=review.provider,
                model=review.model,
                fallback_reason=review.fallback_reason,
                outdated=review.application_version != application.version,
                created_at=review.created_at,
            )
        )
    return result
