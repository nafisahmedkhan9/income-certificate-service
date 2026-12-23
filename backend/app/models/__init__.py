"""Importing this package registers every table on Base.metadata."""

from app.models.ai import AIFindingFeedback, AIReview
from app.models.application import Application, FamilyMember
from app.models.base import Base
from app.models.document import Document
from app.models.setting import SystemSetting
from app.models.user import User
from app.models.workflow import ApplicationAssignment, ApplicationCorrection, WorkflowEvent

__all__ = [
    "AIFindingFeedback",
    "AIReview",
    "Application",
    "ApplicationAssignment",
    "ApplicationCorrection",
    "Base",
    "Document",
    "FamilyMember",
    "SystemSetting",
    "User",
    "WorkflowEvent",
]
