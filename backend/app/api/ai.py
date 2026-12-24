from typing import Annotated

from fastapi import APIRouter, Path, Request

from app.api.deps import CurrentUser, ReadDb, RecordId, WriteDb
from app.schemas.ai import AIReviewOut, AssistRequest, FeedbackOut, FeedbackRequest
from app.schemas.common import error_responses
from app.services import ai_reviews

router = APIRouter(tags=["AI assistance"], responses=error_responses(401, 404))


@router.post(
    "/applications/{application_id}/ai-assist",
    response_model=AIReviewOut,
    summary="Ask for an AI review",
    responses=error_responses(403, 409, 422),
)
def assist(
    application_id: RecordId, body: AssistRequest, request: Request, user: CurrentUser, db: ReadDb
) -> AIReviewOut:
    """Advice only: it never changes the application. An unchanged application returns the review
    it already has. If the AI provider cannot be used, the review holds the rule-based checks."""
    state = request.app.state
    return ai_reviews.generate(
        db, state.database, state.ai_provider, user, application_id, body.language
    )


@router.get(
    "/applications/{application_id}/ai-reviews",
    response_model=list[AIReviewOut],
    summary="AI reviews, newest first",
)
def list_reviews(application_id: RecordId, _: CurrentUser, db: ReadDb) -> list[AIReviewOut]:
    return ai_reviews.list_reviews(db, application_id)


@router.put(
    "/ai-reviews/{review_id}/findings/{finding_id}/feedback",
    response_model=FeedbackOut,
    summary="Record what the officer thought of a finding",
    responses=error_responses(403, 409, 422),
)
def feedback(
    review_id: RecordId,
    finding_id: Annotated[str, Path(max_length=10)],
    body: FeedbackRequest,
    user: CurrentUser,
    db: WriteDb,
) -> FeedbackOut:
    return ai_reviews.record_feedback(db, user, review_id, finding_id, body)
