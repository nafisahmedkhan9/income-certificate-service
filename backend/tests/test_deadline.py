from datetime import UTC, date, datetime

from app.schemas.settings import SystemSettings
from app.services.checklist import required_categories
from app.services.deadline import compute_due_at
from app.utils.time import IST


def due_day(start: datetime, **settings) -> date:
    return compute_due_at(start, SystemSettings(**settings)).astimezone(IST).date()


FRIDAY = datetime(2026, 1, 2, 6, 0, tzinfo=UTC)


def test_calendar_days_end_at_midnight_ist():
    due = compute_due_at(FRIDAY, SystemSettings())
    assert due == datetime(2026, 1, 17, 18, 29, 59, 999999, tzinfo=UTC)


def test_start_day_is_the_indian_date():
    late_evening_utc = datetime(2026, 1, 2, 20, 0, tzinfo=UTC)  # already 3 January in India
    assert due_day(late_evening_utc, service_days=1) == date(2026, 1, 4)


def test_working_days_skip_weekly_offs_and_holidays():
    assert due_day(FRIDAY, day_type="working", service_days=1) == date(2026, 1, 5)
    assert due_day(
        FRIDAY, day_type="working", service_days=1, holidays=["2026-01-05"]
    ) == date(2026, 1, 6)
    assert due_day(
        FRIDAY, day_type="working", service_days=1, weekly_offs=[6]
    ) == date(2026, 1, 3)


def test_required_categories_depend_on_the_application():
    def codes(purpose: str, minor: bool) -> set[str]:
        found = required_categories(SystemSettings(), purpose=purpose, applicant_is_minor=minor)
        return {c.code.value for c in found}

    basic = {"identity_proof", "address_proof", "income_proof", "self_declaration"}
    assert codes("education", False) == basic
    assert codes("education", True) == basic | {"age_proof"}
    assert codes("medical", False) == basic | {"additional"}
