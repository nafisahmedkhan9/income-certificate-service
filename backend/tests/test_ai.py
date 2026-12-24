import json
import sqlite3

import httpx
import pytest

from app.ai.checks import ProviderError, check
from app.ai.groq import GroqProvider
from app.ai.labels import LABELS
from app.ai.snapshot import Redactor
from app.ai.texts import EN, MR, rupees, tidy
from app.config import BACKEND_DIR
from app.database import Database
from app.models.enums import Language
from app.services.ai_reviews import build_snapshot
from app.services.access import get_application

STAGES = [
    ("clerk", "clerk_review"),
    ("reviewer", "reviewer_review"),
    ("officer", "final_review"),
]
GOOD = {
    "summary": "The clerk stage is open and some documents are not checked.",
    "additional_findings": [
        {
            "type": "verification_point",
            "severity": "low",
            "message": "The occupation and the income source should be compared.",
            "evidence_reference": "member:1",
            "recommendation": "Compare them with the income evidence.",
        }
    ],
    "suggested_next_step": "Check the income evidence first.",
    "draft_remarks": "The record shows the income details. Some points remain open.",
}


class FakeGroq:
    """Stands in for the provider's server and keeps what was sent to it."""

    def __init__(self, app):
        self.requests: list[dict] = []
        self.answer = GOOD
        app.state.ai_provider = GroqProvider(
            "test-key", "https://groq.test/v1", "test-model", httpx.MockTransport(self._handle)
        )

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(json.loads(request.content))
        if isinstance(self.answer, Exception):
            raise self.answer
        if isinstance(self.answer, httpx.Response):
            return self.answer
        content = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


@pytest.fixture
def groq(client):
    return FakeGroq(client.app)


def assist(officers, role, application_id, language="en"):
    return officers[role].post(
        f"/api/applications/{application_id}/ai-assist", json={"language": language}
    )


def rows(database_path, table):
    with sqlite3.connect(database_path) as connection:
        return connection.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()


# Rule-based checks


@pytest.mark.parametrize(("role", "status"), STAGES)
@pytest.mark.parametrize("language", ["mr", "en"])
def test_rules_work_without_a_provider(officers, role, status, language):
    app = officers.find(status)
    response = assist(officers, role, app["id"], language)
    assert response.status_code == 200, response.text
    review = response.json()
    assert (review["provider"], review["fallback_reason"]) == ("rules", "not_configured")
    assert (review["stage"], review["language"], review["model"]) == (status, language, None)
    assert review["outdated"] is False
    texts = MR if language == "mr" else EN
    assert review["disclaimer"] == texts["disclaimer"]
    assert review["limitations"] and review["draft_remarks"] and review["suggested_next_step"]
    assert {f["source"] for f in review["findings"]} <= {"rules"}


def test_rules_find_the_recorded_problems(officers):
    apps = officers["clerk"].get("/api/applications", params={"status": "clerk_review"}).json()
    differs = next(a for a in apps["items"] if a["annual_family_income"] == 95000)
    findings = assist(officers, "clerk", differs["id"]).json()["findings"]
    income = next(f for f in findings if f["evidence_reference"] == "annual_family_income")
    assert income["type"] == "possible_inconsistency" and income["severity"] == "high"
    assert "₹1,20,000" in income["message"]

    apps = officers["clerk"].get("/api/applications", params={"status": "reviewer_review"}).json()
    for app in apps["items"]:
        detail = officers.detail(app["id"])
        missing = {i["category"] for i in detail["checklist"] if i["required"] and i["state"] == "missing"}
        findings = assist(officers, "reviewer", app["id"]).json()["findings"]
        reported = {f["evidence_reference"] for f in findings if f["type"] == "missing_document"}
        assert reported == {f"document:{c}" for c in missing}


def test_both_languages_have_the_same_wording_keys():
    assert EN.keys() == MR.keys()
    for language, labels in LABELS.items():
        path = BACKEND_DIR.parent / "frontend" / "src" / "i18n" / f"{language.value}.json"
        interface = json.loads(path.read_text(encoding="utf-8"))
        assert labels == {group: interface[group] for group in labels}
    assert rupees(1234567, Language.ENGLISH) == "₹12,34,567"
    assert rupees(95000, Language.MARATHI) == "₹९५,०००"
    assert rupees(0, Language.ENGLISH) == "₹0"
    assert tidy("₹१८०,000, 2025-26, 5 of 5", Language.MARATHI) == "₹१,८०,०००, २०२५-२६, ५ of ५"
    assert tidy("पुरावाा", Language.MARATHI) == "पुरावा"
    assert tidy("168000 rupees in 2025-26", Language.ENGLISH) == "1,68,000 rupees in 2025-26"


# Provider


def test_model_findings_are_added_to_the_rules(officers, groq):
    app = officers.find("clerk_review")
    review = assist(officers, "clerk", app["id"]).json()
    assert (review["provider"], review["model"], review["fallback_reason"]) == (
        "groq", "test-model", None,
    )
    assert review["summary"] == GOOD["summary"]
    sources = [f["source"] for f in review["findings"]]
    assert sources == ["rules"] * (len(sources) - 1) + ["ai"]
    assert review["findings"][-1]["id"] == "a1"


def test_the_model_cannot_call_a_received_document_missing(officers, groq):
    """Seen with the real model: unchecked documents were described as not received."""
    app = officers.find("clerk_review")
    states = {i["category"]: i["state"] for i in app["checklist"] if i["required"]}
    assert states["identity_proof"] == "unresolved"
    claim = GOOD["additional_findings"][0] | {
        "message": "Identity proof has not been received.",
        "evidence_reference": "document:identity_proof",
    }
    groq.answer = {**GOOD, "additional_findings": [claim]}
    review = assist(officers, "clerk", app["id"]).json()
    assert review["provider"] == "groq"
    assert all(f["source"] == "rules" for f in review["findings"])
    data = json.loads(groq.requests[0]["messages"][1]["content"])
    identity = next(d for d in data["application"]["documents"] if d["ref"] == "document:identity_proof")
    assert identity["situation"] == "RECEIVED"


def test_an_unchanged_application_is_not_sent_again(officers, groq):
    app = officers.find("clerk_review")
    first = assist(officers, "clerk", app["id"]).json()
    assert assist(officers, "clerk", app["id"]).json() == first
    assert len(groq.requests) == 1
    assist(officers, "clerk", app["id"], "mr")
    assert len(groq.requests) == 2


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (httpx.ReadTimeout("slow"), "timeout"),
        (httpx.ConnectError("down"), "provider_error"),
        (httpx.Response(429, json={}), "rate_limited"),
        (httpx.Response(500, text="oops"), "provider_error"),
        (httpx.Response(200, text="<html>"), "invalid_output"),
        (httpx.Response(200, json={"choices": []}), "invalid_output"),
        ("not json", "invalid_output"),
        ({**GOOD, "decision": "approve"}, "invalid_output"),
        ({**GOOD, "summary": " "}, "invalid_output"),
        ({**GOOD, "summary": "The family earns ₹9,87,654 a year."}, "invalid_output"),
        ({**GOOD, "summary": "अर्जातील माहिती तपासावी."}, "invalid_output"),
        ({**GOOD, "suggested_next_step": "Approve the application."}, "unsafe_output"),
        ({**GOOD, "draft_remarks": "The applicant is eligible."}, "unsafe_output"),
        ({**GOOD, "summary": "The documents are authentic."}, "unsafe_output"),
        (
            {**GOOD, "additional_findings": [
                GOOD["additional_findings"][0] | {"evidence_reference": "document:bank_statement"}
            ]},
            "invalid_output",
        ),
    ],
)
def test_provider_problems_fall_back_to_rules(officers, groq, answer, reason):
    groq.answer = answer
    app = officers.find("clerk_review")
    review = assist(officers, "clerk", app["id"]).json()
    assert (review["provider"], review["fallback_reason"]) == ("rules", reason)
    assert review["summary"] and all(f["source"] == "rules" for f in review["findings"])
    assert officers.act("clerk", app["id"], "forward").status_code == 200  # work continues

    # Once the provider recovers, asking again uses it.
    groq.answer = GOOD
    other = officers.find("clerk_review")
    assert assist(officers, "clerk", other["id"]).json()["provider"] == "groq"


@pytest.mark.parametrize(
    "text", ["अर्ज मंजूर करावा.", "अर्ज नामंजूर करावा.", "अर्जदार पात्र आहे.", "कागदपत्र बनावट आहे."]
)
def test_marathi_decisions_are_refused(database, text):
    with database.read_session() as db:
        snapshot = build_snapshot(db, get_application(db, 4))
    good = {
        "summary": "अर्जातील माहिती व कागदपत्रे तपासणे बाकी आहे.",
        "additional_findings": [],
        "suggested_next_step": "उत्पन्नाचा पुरावा तपासा.",
        "draft_remarks": "प्रमाणपत्रासाठी आवश्यक कागदपत्रांची तपासणी बाकी आहे.",
    }
    check(json.dumps(good), snapshot, Language.MARATHI)
    with pytest.raises(ProviderError) as error:
        check(json.dumps(good | {"draft_remarks": text}), snapshot, Language.MARATHI)
    assert error.value.reason == "unsafe_output"


# Privacy


def test_personal_details_are_not_sent(officers, groq, client):
    app = officers.find("clerk_review")
    detail = officers.detail(app["id"])
    text = (
        f"{detail['applicant_name']} यांचा आधार 1234 5678 9012, फोन ९८७६५४३२१०, "
        f"मेल a.b@example.com, गाव {detail['village']}, लिपिक Asha Kamble"
    )
    assert officers.act("clerk", app["id"], "forward", remarks=text).status_code == 200
    assert assist(officers, "reviewer", app["id"]).status_code == 200
    [request] = groq.requests
    sent = json.dumps(request, ensure_ascii=False)
    private = [
        detail["applicant_name"], detail["applicant_address"], detail["village"], detail["taluka"],
        detail["reference_number"], detail["payment_reference"], "5678", "९८७६५४३२१०",
        "example.com", "Asha", "Kamble", *(m["name"] for m in detail["family_members"]),
        *(w for m in detail["family_members"] for w in m["name"].split()),
    ]
    assert [p for p in private if p in sent] == []
    assert "[name]" in sent and "[number]" in sent


def test_redaction_keeps_ordinary_words_and_amounts():
    clean = Redactor(names=["सुनीता रमेश पवार"], places=["माण", "घर क्र. 123"])
    assert clean("प्रमाणपत्र व उत्पन्न 1,23,000") == "प्रमाणपत्र व उत्पन्न 1,23,000"
    assert clean("पवारांचे गाव माण") == "[name]ांचे गाव [place]"
    assert clean("उत्पन्न 120000 वर्ष 2025-26") == "उत्पन्न 120000 वर्ष 2025-26"
    assert clean("") is None
    clean = Redactor(names=["Amit Dilip Salunke"], places=["House No. 9, Tal. Baramati"])
    text = "Talathi report on the household of Amit's father in Baramati"
    assert clean(text) == "Talathi report on the household of [name]'s father in [place]"


def test_the_key_is_never_shown(client):
    settings = client.app.state.settings.model_copy(update={"groq_api_key": "gsk_secret"})
    assert "gsk_secret" not in repr(settings)


# No power over the application


def test_a_review_changes_nothing_but_its_own_records(officers, groq, settings):
    app = officers.find("final_review")
    tables = ["applications", "documents", "family_members", "application_assignments",
              "application_corrections"]
    before = {t: rows(settings.database_path, t) for t in tables}
    history = officers.history(app["id"])
    review = assist(officers, "officer", app["id"]).json()
    finding = review["findings"][0]["id"]
    url = f"/api/ai-reviews/{review['id']}/findings/{finding}/feedback"
    assert officers["officer"].put(url, json={"decision": "accepted"}).status_code == 200
    assert {t: rows(settings.database_path, t) for t in tables} == before

    new = officers.history(app["id"])[len(history):]
    assert [e["action"] for e in new] == ["ai_review_generated", "ai_feedback_recorded"]
    assert all(e["category"] == "ai" and e["from_status"] == e["to_status"] for e in new)


@pytest.mark.parametrize("status", ["submitted", "clerk_review", "reviewer_review", "final_review",
                                    "returned", "approved"])
@pytest.mark.parametrize("role", ["clerk", "reviewer", "officer"])
def test_only_the_officer_at_the_current_stage_can_ask(officers, role, status):
    app = officers.find(status)
    permitted = (role, status) in STAGES
    assert ("use_ai" in officers.detail(app["id"], role)["allowed_actions"]) == permitted
    response = assist(officers, role, app["id"])
    assert response.status_code == 200 if permitted else response.status_code in (403, 409)
    assert officers[role].get(f"/api/applications/{app['id']}/ai-reviews").status_code == 200


def test_no_lock_is_held_while_waiting(officers, groq, settings):
    """Another officer can work while the provider is answering."""
    waiting, other = (officers.find("clerk_review", i) for i in (0, 1))
    during = {}
    handle = groq._handle

    def slow(request):
        during["status"] = officers.act("clerk", other["id"], "forward").status_code
        return handle(request)

    officers["clerk"]
    officers.app.state.ai_provider = GroqProvider(
        "k", "https://groq.test/v1", "m", httpx.MockTransport(slow)
    )
    assert assist(officers, "clerk", waiting["id"]).status_code == 200
    assert during == {"status": 200}


def test_a_review_is_dropped_if_the_application_moved_on(officers, groq):
    app = officers.find("clerk_review")
    handle = groq._handle

    def forwarded_meanwhile(request):
        officers.act("clerk", app["id"], "forward")
        return handle(request)

    officers.app.state.ai_provider = GroqProvider(
        "k", "https://groq.test/v1", "m", httpx.MockTransport(forwarded_meanwhile)
    )
    assert assist(officers, "clerk", app["id"]).status_code in (403, 409)
    assert officers["clerk"].get(f"/api/applications/{app['id']}/ai-reviews").json() == []


# Later use


def test_reviews_are_marked_outdated_after_a_change(officers):
    app = officers.find("clerk_review")
    assist(officers, "clerk", app["id"])
    officers.act("clerk", app["id"], "forward")
    [review] = officers["reviewer"].get(f"/api/applications/{app['id']}/ai-reviews").json()
    assert review["outdated"] is True and review["officer"]["role"] == "clerk"


def test_feedback_is_replaced_and_every_change_is_recorded(officers, groq):
    app = officers.find("clerk_review")
    review = assist(officers, "clerk", app["id"]).json()
    url = f"/api/ai-reviews/{review['id']}/findings/a1/feedback"
    for decision in ("ignored", "overridden"):
        body = {"decision": decision, "remarks": "Seen on paper"}
        assert officers["clerk"].put(url, json=body).json()["decision"] == decision
    [listed] = officers["clerk"].get(f"/api/applications/{app['id']}/ai-reviews").json()
    assert listed["findings"][-1]["feedback"]["decision"] == "overridden"
    events = [e for e in officers.history(app["id"]) if e["action"] == "ai_feedback_recorded"]
    assert [e["details"]["decision"] for e in events] == ["ignored", "overridden"]

    assert officers["reviewer"].put(url, json={"decision": "accepted"}).status_code == 403
    assert officers["clerk"].put(url, json={"decision": "approved"}).status_code == 422
    missing = url.replace("a1", "a9")
    assert officers["clerk"].put(missing, json={"decision": "accepted"}).status_code == 404


def test_reports_measure_model_findings_only(officers, groq):
    empty = officers["clerk"].get("/api/reports/metrics").json()
    assert empty["ai_findings_confirmed_percent"] == {"value": None, "sample_size": 0}
    for index, decision in enumerate(["accepted", "overridden", "ignored"]):
        app = officers.find("clerk_review", index)
        review = assist(officers, "clerk", app["id"]).json()
        for finding in ("a1", "r1"):
            url = f"/api/ai-reviews/{review['id']}/findings/{finding}/feedback"
            officers["clerk"].put(url, json={"decision": decision})
    report = officers["clerk"].get("/api/reports/metrics").json()
    assert report["ai_findings_confirmed_percent"] == {"value": 50.0, "sample_size": 2}
    assert report["ai_findings_ignored_percent"] == {"value": 33.3, "sample_size": 3}


def test_demo_data_can_be_removed_with_reviews_present(officers, settings):
    app = officers.find("clerk_review")
    assist(officers, "clerk", app["id"])
    database = Database(settings.database_path)
    database.drop_all()
    database.upgrade()
    database.dispose()
