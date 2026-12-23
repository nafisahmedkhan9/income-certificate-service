import threading

import pytest
from sqlalchemy import text

from app.models.enums import RESTING_STATUSES
from app.repositories import events

ACTIONS = ["start-review", "forward", "return", "resubmit", "approve", "reject"]
ALLOWED = {
    ("clerk", "submitted", "start-review"): "clerk_review",
    ("clerk", "clerk_review", "forward"): "reviewer_review",
    ("clerk", "clerk_review", "return"): "returned",
    ("clerk", "returned", "resubmit"): "clerk_review",
    ("reviewer", "reviewer_review", "forward"): "final_review",
    ("reviewer", "reviewer_review", "return"): "returned",
    ("officer", "final_review", "return"): "returned",
    ("officer", "final_review", "approve"): "approved",
    ("officer", "final_review", "reject"): "rejected",
}


@pytest.mark.parametrize("status", [s.value for s in RESTING_STATUSES])
@pytest.mark.parametrize("role", ["clerk", "reviewer", "officer"])
def test_only_listed_transitions_work(officers, role, status):
    """Every action from every status by every role."""
    app = officers.find(status)
    offered = {a.replace("_", "-") for a in officers.detail(app["id"], role)["allowed_actions"]}
    permitted = {a for a in ACTIONS if (role, status, a) in ALLOWED}
    assert offered & set(ACTIONS) == permitted

    before = officers.history(app["id"])
    for action in set(ACTIONS) - permitted:
        response = officers.act(role, app["id"], action)
        assert response.status_code in (403, 409), (role, status, action)
    assert officers.detail(app["id"])["status"] == status
    assert officers.history(app["id"]) == before


@pytest.mark.parametrize(("role", "status", "action"), ALLOWED)
def test_listed_transitions(officers, role, status, action):
    app = officers.find(status)
    before = officers.history(app["id"])
    response = officers.act(role, app["id"], action)
    assert response.status_code == 200, response.text
    after = response.json()
    expected = ALLOWED[role, status, action]
    assert after["status"] == expected
    assert after["version"] == app["version"] + 1
    receiver = {
        "clerk_review": "clerk", "returned": "clerk",
        "reviewer_review": "reviewer", "final_review": "officer",
    }.get(expected)
    assert (after["assigned_to"] or {}).get("role") == receiver
    assert bool(after["decided_at"]) == (expected in ("approved", "rejected"))

    history = officers.history(app["id"])
    assert history[: len(before)] == before  # nothing earlier changed
    new = history[len(before):]
    assert new[0]["from_status"] == status and new[-1]["to_status"] == expected
    assert {e["actor_role"] for e in new} == {role}
    if action != "start-review":
        assert new[0]["remarks"] == "Checked all details and evidence"


def test_scenario_approval_with_correction(officers):
    """Clerk returns, applicant corrects, reviewer returns again, then approval."""
    app = officers.find("submitted")
    i = app["id"]

    def do(role, action, **body):
        response = officers.act(role, i, action, **body)
        assert response.status_code == 200, response.text
        return response.json()

    do("clerk", "start-review")
    returned = do("clerk", "return", reason="Income proof is not readable")
    assert returned["corrections"][-1]["returned_from"] == "clerk_review"
    assert returned["corrections"][-1]["resubmitted_at"] is None
    back = do("clerk", "resubmit", remarks="New income proof received",
              changes={"annual_family_income": 111000})
    assert back["annual_family_income"] == 111000
    assert back["corrections"][-1]["resubmission_remarks"] == "New income proof received"
    do("clerk", "forward")
    again = do("reviewer", "return", reason="Address does not match")
    assert again["assigned_to"]["role"] == "clerk"
    do("clerk", "resubmit")
    do("clerk", "forward")
    do("reviewer", "forward")
    final = do("officer", "approve")
    assert [c["returned_from"] for c in final["corrections"]] == ["clerk_review", "reviewer_review"]
    steps = [e["action"] for e in officers.history(i) if e["category"] == "workflow"]
    assert steps == [
        "submit", "start_review", "return", "resubmit", "accept_resubmission", "forward",
        "return", "resubmit", "accept_resubmission", "forward", "forward", "approve",
    ]
    linked = [e for e in officers.history(i) if e["correction_id"]]
    assert len(linked) == 6


def test_resubmission_requires_fresh_verification(officers):
    app = officers.find("final_review")
    assert officers.act("officer", app["id"], "return").status_code == 200
    # Verdicts remain until the applicant responds, then everything is checked again.
    result = officers.act("clerk", app["id"], "resubmit").json()
    documents = [d for c in result["checklist"] for d in c["documents"]]
    assert {d["verification_status"] for d in documents} == {"pending"}
    forward = officers.act("clerk", app["id"], "forward", acknowledge_unresolved=False)
    assert forward.json()["code"] == "UNRESOLVED_ITEMS"


def test_unresolved_documents_must_be_acknowledged(officers):
    app = officers.find("clerk_review")
    response = officers.act("clerk", app["id"], "forward", acknowledge_unresolved=False)
    assert response.status_code == 409
    listed = {e["category"] for e in response.json()["errors"]}
    assert listed == {
        c["category"] for c in app["checklist"] if c["required"] and c["state"] != "resolved"
    }
    assert officers.act("clerk", app["id"], "forward").status_code == 200
    recorded = officers.history(app["id"])[-1]["details"]["acknowledged_unresolved"]
    assert set(recorded) == listed


def test_verified_application_needs_no_acknowledgement(officers):
    app = officers.find("final_review")
    response = officers.act("officer", app["id"], "approve", acknowledge_unresolved=False)
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("role", "status", "action", "field"),
    [
        ("clerk", "clerk_review", "forward", "remarks"),
        ("officer", "final_review", "approve", "remarks"),
        ("officer", "final_review", "reject", "reason"),
        ("reviewer", "reviewer_review", "return", "reason"),
        ("clerk", "returned", "resubmit", "remarks"),
    ],
)
def test_meaningful_remarks_are_required(officers, role, status, action, field):
    app = officers.find(status)
    for value in ("", "ok", "             ", None):
        response = officers.act(role, app["id"], action, **{field: value})
        assert response.status_code == 422
        assert response.json()["errors"][0]["field"] == field
    assert officers.detail(app["id"])["status"] == status


def test_stale_page_cannot_decide(officers):
    app = officers.find("clerk_review")
    document = app["checklist"][0]["documents"][0]["id"]
    officers["clerk"].put(f"/api/documents/{document}/verify", json={"status": "verified"})
    response = officers.act("clerk", app["id"], "forward", version=app["version"])
    assert (response.status_code, response.json()["code"]) == (409, "STALE_VERSION")


def test_simultaneous_clicks_act_once(officers):
    app = officers.find("final_review")
    i, version = app["id"], app["version"]
    bodies = {
        "approve": {"version": version, "remarks": "Everything is in order", "acknowledge_unresolved": True},
        "reject": {"version": version, "reason": "Everything is not in order"},
    }
    client, results = officers["officer"], []
    barrier = threading.Barrier(6)

    def send(action):
        barrier.wait()
        response = client.post(f"/api/applications/{i}/{action}", json=bodies[action])
        results.append(response.status_code)

    threads = [threading.Thread(target=send, args=(a,)) for a in ["approve", "reject"] * 3]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [200, 409, 409, 409, 409, 409]
    decisions = [e for e in officers.history(i) if e["action"] in ("approve", "reject")]
    assert len(decisions) == 1


@pytest.mark.parametrize(
    ("role", "status", "action"),
    [("clerk", "clerk_review", "forward"), ("clerk", "returned", "resubmit"),
     ("reviewer", "reviewer_review", "return"), ("officer", "final_review", "approve")],
)
def test_nothing_changes_if_the_event_cannot_be_saved(officers, monkeypatch, role, status, action):
    app = officers.find(status)
    history = officers.history(app["id"])
    original = events.record

    def fail(*_, **__):
        raise RuntimeError("event failed")

    monkeypatch.setattr(events, "record", fail)
    with pytest.raises(RuntimeError):
        officers.act(role, app["id"], action)
    monkeypatch.setattr(events, "record", original)
    assert officers.detail(app["id"]) == app
    assert officers.history(app["id"]) == history


def _sql(officers, statement):
    with officers.app.state.database.write_session() as db:
        db.execute(text(statement))
        db.commit()


def test_no_available_officer_stops_the_action(officers):
    _sql(officers, "UPDATE users SET is_active = 0 WHERE role = 'reviewer'")
    app = officers.find("clerk_review")
    response = officers.act("clerk", app["id"], "forward")
    assert (response.status_code, response.json()["code"]) == (409, "NO_OFFICER_AVAILABLE")
    assert officers.detail(app["id"])["status"] == "clerk_review"


def test_work_goes_to_the_least_busy_officer_and_only_they_can_act(officers):
    _sql(
        officers,
        "INSERT INTO users (name, email, password_hash, role, created_at) "
        "SELECT 'Second Reviewer', 'reviewer2@sevasetu.demo', password_hash, role, created_at "
        "FROM users WHERE role = 'reviewer'",
    )
    app = officers.find("clerk_review")
    forwarded = officers.act("clerk", app["id"], "forward").json()
    assert forwarded["assigned_to"]["name"] == "Second Reviewer"
    denied = officers.act("reviewer", app["id"], "forward")
    assert (denied.status_code, denied.json()["code"]) == (403, "NOT_ASSIGNED")
    assert officers.detail(app["id"], "reviewer")["allowed_actions"] == []
    assert officers.act("reviewer2", app["id"], "return").status_code == 200


@pytest.mark.parametrize(("mode", "moves"), [("keep", False), ("restart", True)])
def test_deadline_on_resubmission_setting(officers, mode, moves):
    officers["officer"].put(
        "/api/admin/settings", json={"settings": {"deadline_on_resubmission": mode}}
    )
    app = officers.find("returned")
    after = officers.act("clerk", app["id"], "resubmit").json()
    assert (after["due_at"] != app["due_at"]) == moves


def test_history_filter(officers):
    app = officers.find("approved")
    only = officers["clerk"].get(
        f"/api/applications/{app['id']}/history", params={"category": "document"}
    ).json()
    assert only and {e["category"] for e in only} == {"document"}
