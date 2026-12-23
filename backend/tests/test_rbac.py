import json

import pytest
from sqlalchemy import select

from app.models import Application, User
from app.models.enums import Role
from app.security.permissions import Capability, role_can
from app.services.access import ensure_assigned
from app.utils.errors import AppError

ADMIN_REQUESTS = [
    ("GET", "/api/admin/users", None),
    ("GET", "/api/admin/settings", None),
    ("PUT", "/api/admin/settings", {"settings": {"service_days": 10}}),
]
PUBLIC = {("/api/health", "GET"), ("/api/auth/login", "POST"), ("/api/auth/logout", "POST")}


def test_every_endpoint_requires_login_unless_listed_as_public(client):
    """Covers endpoints added in later phases too."""
    checked = 0
    for path, operations in client.app.openapi()["paths"].items():
        for method in operations:
            if (path, method.upper()) in PUBLIC:
                continue
            response = client.request(method, path.replace("{", "").replace("}", ""))
            assert response.status_code == 401, f"{method} {path}"
            checked += 1
    assert checked >= 4


@pytest.mark.parametrize("role", ["clerk", "reviewer"])
@pytest.mark.parametrize(("method", "path", "body"), ADMIN_REQUESTS)
def test_only_the_final_officer_can_administer(client, login, role, method, path, body):
    login(role)
    response = client.request(method, path, json=body)
    assert response.status_code == 403
    assert response.json()["code"] == "ROLE_NOT_PERMITTED"


def test_role_change_applies_to_an_existing_session(client, login):
    login("officer")
    assert client.get("/api/admin/users").status_code == 200
    with client.app.state.database.write_session() as db:
        db.scalar(select(User).where(User.role == "officer")).role = "clerk"
        db.commit()
    assert client.get("/api/admin/users").status_code == 403


def test_decision_capabilities():
    def holders(capability):
        return {r for r in Role if role_can(r, capability)}

    assert holders(Capability.APPROVE) == holders(Capability.REJECT) == {Role.OFFICER}
    assert holders(Capability.FORWARD) == {Role.CLERK, Role.REVIEWER}
    assert holders(Capability.VERIFY_DOCUMENT) == {Role.CLERK, Role.REVIEWER}
    assert holders(Capability.RETURN) == set(Role)
    assert holders(Capability.RESUBMIT) == holders(Capability.START_REVIEW) == {Role.CLERK}


@pytest.mark.parametrize(
    ("status", "assignee"),
    [("clerk_review", "clerk"), ("reviewer_review", "reviewer"), ("approved", None)],
)
def test_only_the_assigned_officer_passes_the_assignment_check(database, status, assignee):
    with database.read_session() as db:
        app = db.scalar(select(Application).where(Application.status == status))
        for user in db.scalars(select(User)):
            if user.role == assignee:
                ensure_assigned(db, user, app.id)
            else:
                with pytest.raises(AppError) as error:
                    ensure_assigned(db, user, app.id)
                assert error.value.code == "NOT_ASSIGNED"


def test_officer_lists_users_without_hashes(client, login):
    login("officer")
    users = client.get("/api/admin/users").json()
    assert [u["role"] for u in users] == ["clerk", "reviewer", "officer"]
    assert "argon2" not in json.dumps(users)


def test_settings_update_changes_only_given_keys(client, login):
    login("officer")
    before = client.get("/api/admin/settings").json()
    assert before["service_days"] == 15
    label = {"mr": "तहसीलदार", "en": "Tahsildar"}
    changes = {"day_type": "working", "holidays": ["2026-01-26"], "designated_authority": label}
    response = client.put("/api/admin/settings", json={"settings": changes})
    assert response.status_code == 200
    assert response.json() == client.get("/api/admin/settings").json() == before | changes


@pytest.mark.parametrize(
    "changes",
    [
        {"service_days": 0},
        {"weekly_offs": [0, 1, 2, 3, 4, 5, 6]},
        {"weekly_offs": [9]},
        {"unknown_key": 1},
        {"document_checklist": []},
        {"service_days": 20, "day_type": "lunar"},
        {},
    ],
)
def test_invalid_settings_are_refused_and_nothing_is_saved(client, login, changes):
    login("officer")
    before = client.get("/api/admin/settings").json()
    response = client.put("/api/admin/settings", json={"settings": changes})
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert client.get("/api/admin/settings").json() == before
