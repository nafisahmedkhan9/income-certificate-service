from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import AppSettings, CurrentUser, ReadDb, RecordId, WriteDb
from app.models.enums import DocumentCategory
from app.schemas.applications import ChecklistItem, DocumentOut, DocumentVerify
from app.schemas.common import error_responses
from app.services import documents

router = APIRouter(tags=["Documents"], responses=error_responses(401, 404))


@router.get(
    "/applications/{application_id}/documents",
    response_model=list[ChecklistItem],
    summary="Document checklist",
)
def list_documents(
    application_id: RecordId, _: CurrentUser, db: ReadDb, include_replaced: bool = False
) -> list[ChecklistItem]:
    return documents.list_documents(db, application_id, include_replaced)


@router.post(
    "/applications/{application_id}/documents",
    response_model=DocumentOut,
    status_code=201,
    summary="Upload a document",
    responses=error_responses(403, 409, 413, 415, 422),
)
def upload(
    application_id: RecordId,
    user: CurrentUser,
    db: WriteDb,
    settings: AppSettings,
    file: Annotated[UploadFile, File(description="PDF, JPEG or PNG, up to 4 MB")],
    category: Annotated[DocumentCategory, Form()],
    document_type: Annotated[str, Form(max_length=60)],
    replaces_document_id: Annotated[int | None, Form()] = None,
) -> DocumentOut:
    """Use synthetic files only. A replaced file is kept and marked as not current."""
    return documents.upload(
        db,
        user,
        application_id,
        settings.uploads_dir,
        file=file.file,
        file_name=file.filename,
        content_type=file.content_type,
        category=category,
        document_type=document_type,
        replaces_document_id=replaces_document_id,
    )


@router.put(
    "/documents/{document_id}/verify",
    response_model=DocumentOut,
    summary="Set verification status",
    responses=error_responses(403, 409, 422),
)
def verify(
    document_id: RecordId, body: DocumentVerify, user: CurrentUser, db: WriteDb
) -> DocumentOut:
    return documents.verify(db, user, document_id, body)


@router.get(
    "/documents/{document_id}/file", response_class=FileResponse, summary="View a document"
)
def get_file(
    document_id: RecordId, _: CurrentUser, db: ReadDb, settings: AppSettings
) -> FileResponse:
    path, document = documents.get_file(db, document_id, settings.uploads_dir)
    return FileResponse(
        path,
        media_type=document.mime_type,
        filename=document.file_name,
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )
