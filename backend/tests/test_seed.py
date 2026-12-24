import json
from collections import Counter

import pytest
from sqlalchemy import func, select, text

from app import cli
from app.config import get_settings
from app.database import Database
from app.models import Application, Document, SystemSetting, User, WorkflowEvent
from app.models.enums import CLOSED_STATUSES, RESTING_STATUSES, Status
from app.services import bootstrap
from app.utils.time import utc_now
from tests.conftest import make_settings

STAGE_ROLE = {
    "submitted": "clerk",
    "clerk_review": "clerk",
    "returned": "clerk",
    "reviewer_review": "reviewer",
    "final_review": "officer",
}


@pytest.fixture
def db(database):
    with database.read_session() as session:
        yield session


@pytest.fixture
def applications(db):
    return list(db.scalars(select(Application)))


def test_covers_every_status_and_deadline_state(applications):
    assert len(applications) >= 14
    assert set(Counter(a.status for a in applications)) == {s.value for s in RESTING_STATUSES}
    now = utc_now()
    days_left = [
        (a.due_at - now).total_seconds() / 86400
        for a in applications
        if a.status not in CLOSED_STATUSES
    ]
    assert any(d < 0 for d in days_left)
    assert any(0 <= d <= 3 for d in days_left)
    assert any(d > 3 for d in days_left)


def test_every_status_has_marathi_and_english_samples(applications):
    for english in (True, False):
        chosen = [a for a in applications if a.applicant_name.isascii() == english]
        assert {a.status for a in chosen} == {s.value for s in RESTING_STATUSES}
        for app in chosen:
            texts = [app.applicant_address, app.village, app.taluka, app.district]
            texts += [t for m in app.family_members for t in (m.name, m.occupation)]
            texts += [e.remarks for e in app.events if e.remarks]
            assert all(t.isascii() == english for t in texts), app.applicant_name


def test_each_officer_has_an_overdue_application(db, applications):
    roles = {u.id: u.role for u in db.scalars(select(User))}
    overdue = {
        roles[next(x for x in a.assignments if x.is_active).assigned_to]
        for a in applications
        if a.status in ("clerk_review", "reviewer_review", "final_review") and a.due_at < utc_now()
    }
    assert overdue == {"clerk", "reviewer", "officer"}


def test_history_is_a_continuous_chain_ending_at_the_current_status(applications):
    for app in applications:
        steps = [e for e in app.events if e.category == "workflow"]
        assert steps[0].action == "submit" and steps[0].from_status is None
        for previous, current in zip(steps, steps[1:]):
            assert current.from_status == previous.to_status
        assert steps[-1].to_status == app.status
        times = [e.created_at for e in app.events]
        assert times == sorted(times)
        assert times[0] == app.submitted_at and times[-1] <= utc_now()


def test_assignments_and_corrections_agree_with_status(db, applications):
    roles = {u.id: u.role for u in db.scalars(select(User))}
    for app in applications:
        active = [roles[a.assigned_to] for a in app.assignments if a.is_active]
        expected = [] if app.status in CLOSED_STATUSES else [STAGE_ROLE[app.status]]
        assert active == expected
        open_corrections = [c for c in app.corrections if c.resubmitted_at is None]
        assert len(open_corrections) == (app.status == Status.RETURNED)
        for correction in app.corrections:
            linked = [e.action for e in app.events if e.correction_id == correction.id]
            assert linked[0] == "return"


def test_documents_exist_on_disk_and_missing_ones_are_recorded(db, settings, applications):
    for document in db.scalars(select(Document).where(Document.stored_name.is_not(None))):
        content = (settings.uploads_dir / document.stored_name).read_bytes()
        assert content.startswith(b"%PDF-") and len(content) == document.size_bytes
    for app in applications:
        empty = [d.category for d in app.documents if d.stored_name is None]
        assert json.loads(app.events[0].details_json)["missing_categories"] == empty


def test_passwords_are_hashed(db):
    for user in db.scalars(select(User)):
        assert user.password_hash.startswith("$argon2id$")


def test_restart_keeps_data_and_does_not_seed_again(database, settings):
    with database.write_session() as db:
        db.execute(text("UPDATE users SET name = 'Changed' WHERE id = 1"))
        db.execute(text("UPDATE system_settings SET setting_value='21' WHERE setting_key='service_days'"))
        db.commit()
        before = db.scalar(select(func.count()).select_from(WorkflowEvent))
    database.dispose()

    reopened = Database(settings.database_path)
    bootstrap.initialize(reopened, settings)
    with reopened.read_session() as db:
        assert db.get(User, 1).name == "Changed"
        assert db.scalar(select(func.count()).select_from(User)) == 3
        assert db.scalar(select(func.count()).select_from(WorkflowEvent)) == before
        value = db.scalar(
            select(SystemSetting.setting_value).where(SystemSetting.setting_key == "service_days")
        )
        assert value == "21"
    reopened.dispose()


def test_seeding_can_be_disabled(tmp_path):
    settings = make_settings(tmp_path, seed_demo_data=False)
    database = Database(settings.database_path)
    bootstrap.initialize(database, settings)
    with database.read_session() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
        assert db.scalar(select(func.count()).select_from(SystemSetting)) == 8
    database.dispose()


@pytest.fixture
def cli_environment(monkeypatch, settings):
    monkeypatch.setenv("DATA_DIR", str(settings.data_dir))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_reset_demo_rebuilds_everything(database, settings, cli_environment):
    with database.write_session() as db:
        db.execute(text("UPDATE users SET name = 'Changed'"))
        db.commit()
    old_files = {p.name for p in settings.uploads_dir.iterdir()}

    cli.main(["reset-demo", "--yes"])

    with database.read_session() as db:  # an already open database sees the new data
        assert db.get(User, 1).name != "Changed"
        assert db.scalar(select(func.count()).select_from(Application)) >= 14
    new_files = {p.name for p in settings.uploads_dir.iterdir()}
    assert len(new_files) == len(old_files) and not new_files & old_files


def test_reset_demo_requires_confirmation(database, cli_environment):
    with pytest.raises(SystemExit):
        cli.main(["reset-demo"])
    with database.read_session() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 3
