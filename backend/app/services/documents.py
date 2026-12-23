import re
import unicodedata
import uuid
from pathlib import Path
from typing import Annotated, BinaryIO

from sqlalchemy.orm import Session

from app.models import Document, User
from app.models.enums import DocumentCategory, EventAction, EventCategory, VerificationStatus
from app.repositories import events, users
from app.schemas.applications import MIN_REMARKS, ChecklistItem, DocumentOut, DocumentVerify
from app.security.permissions import Capability
from app.services import access
from app.services import settings as settings_service
from app.services.applications import checklist_out, document_out
from app.services.workflow_rules import UPLOAD_STATUSES, VERIFY_STATUSES
from app.utils.errors import AppError
from app.utils.time import utc_now

MAX_FILE_BYTES = 4 * 1024 * 1024
Signature = Annotated[bytes, "leading bytes of the file"]
# extension -> (stored extension, MIME type, signature)
FILE_TYPES: dict[str, tuple[str, str, Signature]] = {
    "pdf": ("pdf", "application/pdf", b"%PDF-"),
    "png": ("png", "image/png", b"\x89PNG\r\n\x1a\n"),
    "jpg": ("jpg", "image/jpeg", b"\xff\xd8\xff"),
    "jpeg": ("jpg", "image/jpeg", b"\xff\xd8\xff"),
}
NEEDS_REMARKS = (
    VerificationStatus.INVALID,
    VerificationStatus.REQUIRES_CLARIFICATION,
    VerificationStatus.NOT_APPLICABLE,
)


def _field_error(field: str, type_: str, message: str) -> AppError:
    return AppError(
        422,
        "VALIDATION_ERROR",
        "Some of the submitted information is not valid.",
        [{"field": field, "type": type_, "message": message}],
    )


def _get(db: Session, document_id: int) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise AppError(404, "NOT_FOUND", "The document was not found.")
    return document


def list_documents(
    db: Session, application_id: int, include_replaced: bool
) -> list[ChecklistItem]:
    application = access.get_application(db, application_id)
    officers = users.by_ids(db, [d.verified_by for d in application.documents])
    return checklist_out(
        application, settings_service.load(db), officers, include_replaced=include_replaced
    )


def clean_file_name(name: str | None) -> str:
    """A display name only. It is never used as a path."""
    base = re.split(r"[\\/]", unicodedata.normalize("NFC", name or ""))[-1]
    printable = "".join(c for c in base if unicodedata.category(c) not in ("Cc", "Zl", "Zp"))
    return printable.strip()[-150:] or "document"


def _read_file(file: BinaryIO, name: str, content_type: str | None) -> tuple[bytes, str, str]:
    file_type = FILE_TYPES.get(name.rpartition(".")[2].lower())
    content = file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise AppError(413, "FILE_TOO_LARGE", "The file is larger than 4 MB.")
    if (
        file_type is None
        or content_type != file_type[1]
        or not content.startswith(file_type[2])
    ):
        raise AppError(
            415, "FILE_TYPE_NOT_ALLOWED", "Only genuine PDF, JPEG and PNG files are accepted."
        )
    return content, file_type[0], file_type[1]


def upload(
    db: Session,
    user: User,
    application_id: int,
    uploads_dir: Path,
    *,
    file: BinaryIO,
    file_name: str | None,
    content_type: str | None,
    category: DocumentCategory,
    document_type: str,
    replaces_document_id: int | None,
) -> DocumentOut:
    application = access.get_for_change(
        db, user, application_id, Capability.UPLOAD_DOCUMENT, UPLOAD_STATUSES
    )
    accepted = {
        c.code: c.accepted_types for c in settings_service.load(db).document_checklist
    }
    if document_type not in accepted.get(category, ()):
        raise _field_error("document_type", "not_accepted", "Not accepted for this category.")
    name = clean_file_name(file_name)
    content, extension, mime_type = _read_file(file, name, content_type)

    current = [d for d in application.documents if d.is_current and d.category == category]
    if replaces_document_id is not None:
        replaced = next(
            (d for d in current if d.id == replaces_document_id and d.stored_name), None
        )
        if replaced is None:
            raise _field_error("replaces_document_id", "not_found", "That document is not current.")
        replaced.is_current = 0
        document = None
    else:
        document = next((d for d in current if d.stored_name is None), None)

    now = utc_now()
    if document is None:
        document = Document(category=category.value, created_at=now)
        application.documents.append(document)
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    document.document_type = document_type
    document.file_name = name
    document.stored_name = stored_name
    document.mime_type = mime_type
    document.size_bytes = len(content)
    document.uploaded_by = user.id
    document.uploaded_at = now
    document.verification_status = VerificationStatus.PENDING.value
    document.verified_by = document.verified_at = document.remarks = None

    path = uploads_dir / stored_name
    try:
        path.write_bytes(content)
        application.version += 1
        db.flush()
        events.record(
            db, application, user, EventAction.DOCUMENT_UPLOADED, now,
            category=EventCategory.DOCUMENT,
            details={
                "document_id": document.id,
                "category": category.value,
                "document_type": document_type,
                "file_name": name,
                "replaces_document_id": replaces_document_id,
            },
        )
        db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return document_out(document, {})


def verify(db: Session, user: User, document_id: int, data: DocumentVerify) -> DocumentOut:
    access.ensure_capability(user, Capability.VERIFY_DOCUMENT)
    document = _get(db, document_id)
    application = access.get_for_change(
        db, user, document.application_id, Capability.VERIFY_DOCUMENT, VERIFY_STATUSES
    )
    if not document.is_current:
        raise AppError(409, "DOCUMENT_REPLACED", "This document has been replaced by a newer one.")
    if data.status in NEEDS_REMARKS and len(data.remarks or "") < MIN_REMARKS:
        raise _field_error("remarks", "string_too_short", "Please explain in at least 10 characters.")
    if data.status is VerificationStatus.VERIFIED and document.stored_name is None:
        raise _field_error("status", "no_file", "There is no file to verify.")

    now, old = utc_now(), document.verification_status
    pending = data.status is VerificationStatus.PENDING
    document.verification_status = data.status.value
    document.remarks = data.remarks or None
    document.verified_by = None if pending else user.id
    document.verified_at = None if pending else now
    application.version += 1
    events.record(
        db, application, user, EventAction.DOCUMENT_STATUS_CHANGED, now,
        category=EventCategory.DOCUMENT,
        remarks=data.remarks or None,
        details={
            "document_id": document.id,
            "category": document.category,
            "document_type": document.document_type,
            "old": old,
            "new": data.status.value,
        },
    )
    db.commit()
    return document_out(document, {user.id: user})


def get_file(db: Session, document_id: int, uploads_dir: Path) -> tuple[Path, Document]:
    document = _get(db, document_id)
    if document.stored_name is None:
        raise AppError(404, "NOT_FOUND", "No file has been uploaded for this document.")
    path = uploads_dir / document.stored_name
    if not path.is_file():
        raise AppError(404, "NOT_FOUND", "The stored file is missing.")
    return path, document
