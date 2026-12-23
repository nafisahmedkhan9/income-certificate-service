from sqlalchemy.exc import OperationalError

from app.api.deps import get_read_db
from app.main import create_app
from tests.conftest import make_client


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_reports_database_failure(client):
    class BrokenSession:
        def execute(self, *_):
            raise OperationalError("SELECT 1", {}, Exception("secret detail"))

    client.app.dependency_overrides[get_read_db] = lambda: BrokenSession()
    response = client.get("/api/health")
    assert response.status_code == 503
    assert "secret" not in response.text


def test_validation_errors_name_the_field_but_not_the_value(client):
    long_password = "hunter2" * 50
    response = client.post(
        "/api/auth/login", json={"email": "clerk@sevasetu.demo", "password": long_password}
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["field"] == "password"
    assert "hunter2" not in response.text


def test_unknown_paths_and_methods_use_the_error_format(client):
    missing = client.get("/api/nothing")
    assert (missing.status_code, missing.json()["code"]) == (404, "NOT_FOUND")
    wrong = client.get("/api/auth/login")
    assert (wrong.status_code, wrong.json()["code"]) == (405, "METHOD_NOT_ALLOWED")


def test_unexpected_errors_hide_details(settings):
    app = create_app(settings)

    @app.get("/api/boom")
    def boom():
        raise RuntimeError("secret detail")

    with make_client(app, raise_server_exceptions=False) as client:
        response = client.get("/api/boom")
    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text


def test_api_documentation_is_available(client):
    assert client.get("/docs").status_code == 200
    assert "/api/auth/login" in client.get("/openapi.json").json()["paths"]
