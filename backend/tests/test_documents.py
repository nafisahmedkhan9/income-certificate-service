import pytest

from app.services.documents import MAX_FILE_BYTES, clean_file_name

PDF = b"%PDF-1.4 synthetic"
PNG = b"\x89PNG\r\n\x1a\n synthetic"


def upload(client, application_id, *, name="proof.pdf", content=PDF, mime="application/pdf",
           category="income_proof", document_type="form_16", **extra):
    return client.post(
        f"/api/applications/{application_id}/documents",
        files={"file": (name, content, mime)},
        data={"category": category, "document_type": document_type} | extra,
    )


def item(app, category):
    return next(c for c in app["checklist"] if c["category"] == category)


@pytest.fixture
def app(officers):
    return next(
        a for a in (officers.find("clerk_review", i) for i in range(3))
        if a["purpose"] != "medical"
    )


def test_upload_view_and_verify(officers, app):
    clerk = officers["clerk"]
    response = upload(clerk, app["id"], name="माझा पुरावा.png", content=PNG, mime="image/png")
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["file_name"] == "माझा पुरावा.png"
    assert document["verification_status"] == "pending"
    assert "stored" not in response.text and "uploads" not in response.text

    file = officers["reviewer"].get(f"/api/documents/{document['id']}/file")
    assert file.content == PNG and file.headers["content-type"] == "image/png"
    assert file.headers["x-content-type-options"] == "nosniff"

    verified = clerk.put(f"/api/documents/{document['id']}/verify", json={"status": "verified"})
    assert verified.json()["verified_by"]["role"] == "clerk"
    latest = officers.detail(app["id"])
    assert item(latest, "income_proof")["state"] == "resolved"
    assert latest["version"] == app["version"] + 2
    assert [e["action"] for e in officers.history(app["id"])[-2:]] == [
        "document_uploaded", "document_status_changed"
    ]


def test_upload_fills_the_empty_slot(officers):
    created = officers.find("returned", 0)
    if item(created, "income_proof")["state"] != "missing":
        created = officers.find("returned", 1)
    slot = item(created, "income_proof")["documents"][0]
    response = upload(officers["clerk"], created["id"])
    assert response.json()["id"] == slot["id"]
    after = item(officers.detail(created["id"]), "income_proof")
    assert after["state"] == "unresolved" and len(after["documents"]) == 1


def test_replacing_keeps_the_old_file(officers, app):
    clerk = officers["clerk"]
    old = item(app, "income_proof")["documents"][0]
    new = upload(clerk, app["id"], replaces_document_id=old["id"]).json()
    assert [d["id"] for d in item(officers.detail(app["id"]), "income_proof")["documents"]] == [
        new["id"]
    ]
    full = clerk.get(
        f"/api/applications/{app['id']}/documents", params={"include_replaced": True}
    ).json()
    assert len(next(c for c in full if c["category"] == "income_proof")["documents"]) == 2
    assert clerk.get(f"/api/documents/{old['id']}/file").status_code == 200
    verify = clerk.put(f"/api/documents/{old['id']}/verify", json={"status": "verified"})
    assert verify.json()["code"] == "DOCUMENT_REPLACED"
    again = upload(clerk, app["id"], replaces_document_id=old["id"])
    assert again.status_code == 422


@pytest.mark.parametrize(
    ("changes", "status", "code"),
    [
        ({"name": "x.exe"}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"name": "x.html", "mime": "text/html", "content": b"<script>"}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"content": b"MZ not a pdf"}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"content": PNG}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"mime": "image/png"}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"content": b""}, 415, "FILE_TYPE_NOT_ALLOWED"),
        ({"content": PDF + b"0" * MAX_FILE_BYTES}, 413, "FILE_TOO_LARGE"),
        ({"content": PDF + b"0" * (MAX_FILE_BYTES * 2)}, 413, "FILE_TOO_LARGE"),
        ({"document_type": "electricity_bill"}, 422, "VALIDATION_ERROR"),
        ({"category": "nonsense"}, 422, "VALIDATION_ERROR"),
    ],
)
def test_unacceptable_uploads_leave_nothing_behind(officers, settings, app, changes, status, code):
    before = set(settings.uploads_dir.iterdir())
    response = upload(officers["clerk"], app["id"], **changes)
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert set(settings.uploads_dir.iterdir()) == before
    assert officers.detail(app["id"])["version"] == app["version"]


def test_file_names_are_never_paths(officers, settings, app):
    response = upload(officers["clerk"], app["id"], name="../../evil.pdf")
    assert response.json()["file_name"] == "evil.pdf"
    assert not (settings.data_dir.parent / "evil.pdf").exists()
    assert clean_file_name("C:\\temp\\a\x00b.pdf") == "ab.pdf"
    assert clean_file_name(None) == "document"


def test_file_is_removed_if_saving_fails(officers, settings, app, monkeypatch):
    from app.repositories import events

    def fail(*_, **__):
        raise RuntimeError("database failed")

    monkeypatch.setattr(events, "record", fail)
    before = set(settings.uploads_dir.iterdir())
    with pytest.raises(RuntimeError):
        upload(officers["clerk"], app["id"])
    assert set(settings.uploads_dir.iterdir()) == before


@pytest.mark.parametrize("status", ["invalid", "requires_clarification", "not_applicable"])
def test_negative_verdicts_need_an_explanation(officers, app, status):
    document = item(app, "identity_proof")["documents"][0]
    url = f"/api/documents/{document['id']}/verify"
    for remarks in (None, "short", "          "):
        response = officers["clerk"].put(url, json={"status": status, "remarks": remarks})
        assert response.status_code == 422
        assert response.json()["errors"][0]["field"] == "remarks"
    accepted = officers["clerk"].put(url, json={"status": status, "remarks": "प्रत अस्पष्ट आहे, तपासा"})
    assert accepted.status_code == 200


def test_empty_slot_can_be_not_applicable_but_not_verified(officers):
    app = officers.find("reviewer_review")
    for i in range(3):
        app = officers.find("reviewer_review", i)
        if item(app, "additional")["state"] == "missing" and item(app, "additional")["required"]:
            break
    url = f"/api/documents/{item(app, 'additional')['documents'][0]['id']}/verify"
    reviewer = officers["reviewer"]
    assert reviewer.put(url, json={"status": "verified"}).json()["errors"][0]["field"] == "status"
    ok = reviewer.put(url, json={"status": "not_applicable", "remarks": "Not needed for this case"})
    assert ok.status_code == 200
    assert item(officers.detail(app["id"]), "additional")["state"] == "resolved"


def test_who_can_change_documents(officers, app):
    clerk_doc = item(app, "identity_proof")["documents"][0]["id"]
    final = officers.find("final_review")
    final_doc = item(final, "identity_proof")["documents"][0]["id"]
    body = {"status": "verified"}
    cases = [
        ("reviewer", clerk_doc, "NOT_ASSIGNED"),
        ("officer", clerk_doc, "ROLE_NOT_PERMITTED"),
        ("officer", final_doc, "ROLE_NOT_PERMITTED"),
        ("clerk", final_doc, "INVALID_TRANSITION"),
    ]
    for role, document_id, code in cases:
        response = officers[role].put(f"/api/documents/{document_id}/verify", json=body)
        assert response.json()["code"] == code, (role, code)
    assert upload(officers["reviewer"], app["id"]).json()["code"] == "ROLE_NOT_PERMITTED"
    assert upload(officers["clerk"], final["id"]).json()["code"] == "INVALID_TRANSITION"


def test_files_require_login(client, officers, app):
    document = item(app, "identity_proof")["documents"][0]["id"]
    assert client.get(f"/api/documents/{document}/file").status_code == 401
