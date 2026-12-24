from datetime import datetime, timedelta

import pytest
from sqlalchemy import event

from app.utils.time import IST, utc_now

NEW = {
    "applicant_name": "  कविता नामदेव राऊत ",
    "applicant_address": "घर क्र. ५, मु. पो. वाघोली",
    "village": "वाघोली",
    "taluka": "हवेली",
    "district": "पुणे",
    "income_year": "2025-26",
    "annual_family_income": 98000,
    "family_size": 2,
    "purpose": "medical",
    "applicant_category": "daily_wage",
    "family_members": [
        {"name": "कविता नामदेव राऊत", "relationship": "self", "annual_income": 98000}
    ],
}


def search(client, **params):
    response = client.get("/api/applications", params={"page_size": 100} | params)
    assert response.status_code == 200, response.text
    return response.json()


def test_dashboard_counts_match_the_applications(officers):
    everything = search(officers["clerk"])["items"]
    assert len(everything) == 25
    pending = ("submitted", "clerk_review", "reviewer_review", "final_review")
    for role in ("clerk", "reviewer", "officer"):
        summary = officers[role].get("/api/dashboard/summary").json()

        def count(test):
            return sum(1 for a in everything if test(a))

        assert summary["office"] == {
            "total": 25,
            "awaiting_correction": count(lambda a: a["status"] == "returned"),
            "approved": count(lambda a: a["status"] == "approved"),
            "rejected": count(lambda a: a["status"] == "rejected"),
            "overdue": count(lambda a: a["priority"] == "overdue"),
            "due_soon": count(lambda a: a["priority"] == "due_soon"),
        }
        mine = [
            a for a in everything
            if a["status"] in pending and a["assigned_to"]["role"] == role
        ]
        assert summary["mine"] == {
            "pending": len(mine),
            "overdue": sum(a["priority"] == "overdue" for a in mine),
            "due_soon": sum(a["priority"] == "due_soon" for a in mine),
        }
        assert len(mine) > 0


def test_priority_queue_order_and_scope(officers):
    items = officers["clerk"].get("/api/dashboard/priority-applications?limit=50").json()
    assert {a["assigned_to"]["role"] for a in items} == {"clerk"}

    def rank(a):
        if a["status"] == "returned":
            return 4
        return {"overdue": 1, "due_soon": 2, "normal": 3}[a["priority"]]

    ranks = [rank(a) for a in items]
    assert ranks == sorted(ranks) and set(ranks) == {1, 2, 3, 4}
    normal = [a["submitted_at"] for a in items if rank(a) == 3]
    assert normal == sorted(normal)


def test_overdue_follows_the_clock(officers):
    app = next(a for a in search(officers["clerk"])["items"] if a["priority"] == "normal")
    assert datetime.fromisoformat(app["due_at"]) > utc_now()
    for delta, expected in ((-timedelta(minutes=1), "overdue"), (timedelta(days=1), "due_soon")):
        from sqlalchemy import update

        from app.models import Application

        with officers.app.state.database.write_session() as db:
            db.execute(
                update(Application).where(Application.id == app["id"]).values(due_at=utc_now() + delta)
            )
            db.commit()
        assert officers.detail(app["id"])["priority"] == expected


def test_search_by_marathi_name_and_reference(officers):
    clerk = officers["clerk"]
    assert [a["applicant_name"] for a in search(clerk, q="पवार")["items"]] == ["सुनीता रमेश पवार"]
    # The same letter typed as two code points
    assert search(clerk, q="नऱ्हे")["total"] == search(clerk, q="नर\u093cहे")["total"]
    assert search(clerk, q="inc-")["total"] == 25
    assert search(clerk, q="%")["total"] == 0
    assert search(clerk, q="   ")["total"] == 25


def test_filters(officers):
    clerk = officers["clerk"]
    everything = search(clerk)["items"]
    assert search(clerk, status=["approved", "rejected"])["total"] == 5
    assert {a["status"] for a in search(clerk, stage="clerk")["items"]} == {
        "submitted", "clerk_review"
    }
    assert search(clerk, stage="clerk", status="approved")["total"] == 0
    options = clerk.get("/api/applications/filter-options").json()
    assert options["talukas"] == ["Baramati", "Shirur", "मुळशी", "हवेली"]
    assert sum(search(clerk, taluka=t)["total"] for t in options["talukas"]) == 25
    assert search(clerk, village=options["villages"][0])["total"] == 1
    mine = search(officers["officer"], scope="mine")["items"]
    assert {a["status"] for a in mine} == {"final_review"}

    def day(a, field):
        return datetime.fromisoformat(a[field]).astimezone(IST).date().isoformat()

    for prefix, field in (("submitted", "submitted_at"), ("due", "due_at")):
        chosen = day(everything[0], field)
        found = search(clerk, **{f"{prefix}_from": chosen, f"{prefix}_to": chosen})["items"]
        assert {a["id"] for a in found} == {a["id"] for a in everything if day(a, field) == chosen}


def test_sorting_and_pages_cover_everything_once(officers):
    clerk = officers["clerk"]
    pages = [search(clerk, page=p, page_size=5) for p in range(1, 7)]
    assert [len(p["items"]) for p in pages] == [5, 5, 5, 5, 5, 0]
    assert len({a["id"] for p in pages for a in p["items"]}) == 25
    newest = [a["submitted_at"] for a in search(clerk, sort="-submitted_at")["items"]]
    assert newest == sorted(newest, reverse=True)


@pytest.mark.parametrize(
    "params", [{"page": 0}, {"page_size": 101}, {"status": "nope"}, {"sort": "id"}, {"due_to": "x"}]
)
def test_invalid_search_parameters(officers, params):
    assert officers["clerk"].get("/api/applications", params=params).status_code == 422


def test_query_count_does_not_grow_with_results(officers):
    clerk, statements = officers["clerk"], []
    engine = officers.app.state.database.engine
    event.listen(engine, "before_cursor_execute", lambda *args: statements.append(args[2]))

    def queries(url, **params):
        statements.clear()
        assert clerk.get(url, params=params).status_code == 200
        return len(statements)

    assert queries("/api/applications", page_size=1) == queries("/api/applications", page_size=100)
    long_history = officers.find("approved")["id"]
    short_history = officers.find("submitted")["id"]
    for suffix in ("", "/history"):
        assert queries(f"/api/applications/{long_history}{suffix}") <= queries(
            f"/api/applications/{short_history}{suffix}"
        ) + 1  # one lookup of the officers named in the records


def test_missing_application(officers):
    for path in ("", "/history", "/documents"):
        response = officers["clerk"].get(f"/api/applications/9999{path}")
        assert (response.status_code, response.json()["code"]) == (404, "NOT_FOUND")


@pytest.mark.parametrize("record_id", [0, -1, 2**63, "abc"])
def test_impossible_ids_are_refused(officers, record_id):
    for path in (f"applications/{record_id}", f"documents/{record_id}/file"):
        assert officers["clerk"].get(f"/api/{path}").status_code == 422


def test_register_application(officers):
    response = officers["clerk"].post("/api/applications", json=NEW)
    assert response.status_code == 201, response.text
    app = response.json()
    assert app["applicant_name"] == "कविता नामदेव राऊत"
    assert app["reference_number"].endswith("-0026")
    assert app["status"] == "submitted" and app["assigned_to"]["role"] == "clerk"
    assert app["allowed_actions"] == ["start_review"]
    required = {c["category"] for c in app["checklist"] if c["required"]}
    assert required == {
        "identity_proof", "address_proof", "income_proof", "self_declaration", "additional"
    }
    assert all(c["state"] == "missing" for c in app["checklist"] if c["required"])
    history = officers.history(app["id"])
    assert [(e["action"], e["from_status"], e["to_status"]) for e in history] == [
        ("submit", None, "submitted")
    ]
    for role in ("reviewer", "officer"):
        denied = officers[role].post("/api/applications", json=NEW)
        assert denied.json()["code"] == "ROLE_NOT_PERMITTED"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("applicant_name", " "),
        ("income_year", "2025-27"),
        ("income_year", "2025"),
        ("annual_family_income", -1),
        ("annual_family_income", 10.5),
        ("family_size", 0),
        ("family_members", []),
        ("purpose", "travel"),
        ("status", "approved"),
    ],
)
def test_register_validation(officers, field, value):
    response = officers["clerk"].post("/api/applications", json=NEW | {field: value})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"].startswith(field)


def test_update_records_old_and_new_values(officers):
    app = officers.find("clerk_review")
    url = f"/api/applications/{app['id']}"
    family = [{"name": "नवीन सदस्य", "relationship": "self", "annual_income": 5}]
    changes = {
        "annual_family_income": 123456, "applicant_is_minor": True,
        "village": app["village"], "family_members": family,
    }
    response = officers["clerk"].put(url, json=changes | {"version": app["version"]})
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["annual_family_income"] == 123456 and len(updated["family_members"]) == 1
    age = next(c for c in updated["checklist"] if c["category"] == "age_proof")
    assert age["required"] and len(age["documents"]) == 1  # a slot that can be acted on

    last = officers.history(app["id"])[-1]
    assert last["action"] == "application_updated" and last["category"] == "record"
    recorded = last["details"]["changes"]
    assert set(recorded) == {"annual_family_income", "applicant_is_minor", "family_members"}
    assert recorded["annual_family_income"] == {"old": app["annual_family_income"], "new": 123456}
    assert len(recorded["family_members"]["old"]) == len(app["family_members"])

    stale = officers["clerk"].put(url, json={"village": "x", "version": app["version"]})
    assert (stale.status_code, stale.json()["code"]) == (409, "STALE_VERSION")
    unchanged = officers["clerk"].put(
        url, json={"annual_family_income": 123456, "version": updated["version"]}
    )
    assert unchanged.json()["version"] == updated["version"]
    assert len(officers.history(app["id"])) == last_count(officers, app["id"], last["id"])


def last_count(officers, application_id, last_id):
    history = officers.history(application_id)
    assert history[-1]["id"] == last_id
    return len(history)


@pytest.mark.parametrize("status", ["submitted", "reviewer_review", "final_review", "returned",
                                    "approved", "rejected"])
def test_data_is_locked_outside_clerk_review(officers, status):
    app = officers.find(status)
    for role in ("clerk", "reviewer", "officer"):
        response = officers[role].put(
            f"/api/applications/{app['id']}", json={"village": "x", "version": app["version"]}
        )
        assert response.status_code in (403, 409)
    assert officers.detail(app["id"])["village"] == app["village"]


def test_report_metrics_match_the_seeded_history(officers):
    report = officers["reviewer"].get("/api/reports/metrics").json()
    # Decided after 10, 18, 11, 9 and 10 days; the 18-day one missed its deadline.
    assert report["average_processing_days"] == {"value": 11.6, "sample_size": 5}
    assert report["median_processing_days"] == {"value": 10.0, "sample_size": 5}
    assert report["decided_within_deadline_percent"] == {"value": 80.0, "sample_size": 5}
    assert report["returned_percent"] == {"value": 24.0, "sample_size": 25}
    assert report["complete_at_first_submission_percent"] == {"value": 72.0, "sample_size": 25}
    office = officers["clerk"].get("/api/dashboard/summary").json()["office"]
    assert report["currently_overdue"] == office["overdue"]
    # Final stage: 3, 4, 3, 3 and 3 days when decided, and 3 days before the one that was returned.
    assert report["average_stage_days"]["officer"] == {"value": 3.2, "sample_size": 6}


def test_report_without_data_shows_no_numbers(officers):
    report = officers["clerk"].get(
        "/api/reports/metrics", params={"from": "2001-01-01", "to": "2001-01-31"}
    ).json()
    assert report["average_processing_days"] == {"value": None, "sample_size": 0}
    assert report["currently_overdue"] == 0
