import os
import shutil

# Importing app.main builds an app from the environment; keep the developer's .env out of tests.
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["ENVIRONMENT"] = "development"
os.environ["GROQ_API_KEY"] = ""  # tests never call the real provider

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.database import Database
from app.main import create_app
from app.services import bootstrap
from app.services.seed import DEMO_PASSWORD

ORIGIN = "http://localhost:5173"


def make_settings(data_dir, **overrides) -> Settings:
    values = {"jwt_secret": "s" * 40, "allowed_origins": ORIGIN, "seed_demo_data": True}
    return Settings(_env_file=None, data_dir=data_dir, **(values | overrides))


def make_client(app, **kwargs) -> TestClient:
    return TestClient(app, headers={"Origin": ORIGIN}, **kwargs)


@pytest.fixture(scope="session")
def seeded_data_dir(tmp_path_factory):
    """Migrate and seed once; each test then works on its own copy."""
    settings = make_settings(tmp_path_factory.mktemp("template") / "data")
    db = Database(settings.database_path)
    bootstrap.initialize(db, settings)
    db.dispose()
    return settings.data_dir


@pytest.fixture
def settings(tmp_path, seeded_data_dir) -> Settings:
    shutil.copytree(seeded_data_dir, tmp_path / "data")
    return make_settings(tmp_path / "data")


@pytest.fixture
def database(settings):
    """A migrated and seeded database, without the web application."""
    db = Database(settings.database_path)
    bootstrap.initialize(db, settings)
    yield db
    db.dispose()


@pytest.fixture
def client(settings):
    with make_client(create_app(settings)) as c:
        yield c


@pytest.fixture
def login(client):
    def _login(role: str):
        response = client.post(
            "/api/auth/login", json={"email": f"{role}@sevasetu.demo", "password": DEMO_PASSWORD}
        )
        assert response.status_code == 200, response.text
        return response

    return _login


class Officers:
    """One logged-in browser per role, sharing the same running application."""

    def __init__(self, app):
        self.app = app
        self._clients: dict[str, TestClient] = {}

    def __getitem__(self, role: str) -> TestClient:
        if role not in self._clients:
            client = make_client(self.app)
            response = client.post(
                "/api/auth/login",
                json={"email": f"{role}@sevasetu.demo", "password": DEMO_PASSWORD},
            )
            assert response.status_code == 200, response.text
            self._clients[role] = client
        return self._clients[role]

    def find(self, status: str, index: int = 0) -> dict:
        page = self["clerk"].get("/api/applications", params={"status": status}).json()
        return self.detail(page["items"][index]["id"])

    def detail(self, application_id: int, role: str = "clerk") -> dict:
        response = self[role].get(f"/api/applications/{application_id}")
        assert response.status_code == 200, response.text
        return response.json()

    def history(self, application_id: int) -> list[dict]:
        return self["clerk"].get(f"/api/applications/{application_id}/history").json()

    def act(self, role: str, application_id: int, action: str, **body):
        """Perform an action on the latest version; body values override the defaults."""
        text = "Checked all details and evidence"
        defaults = {"version": self.detail(application_id)["version"]}
        if action in ("forward", "approve"):
            defaults |= {"remarks": text, "acknowledge_unresolved": True}
        elif action in ("return", "reject"):
            defaults |= {"reason": text}
        elif action == "resubmit":
            defaults |= {"remarks": text}
        return self[role].post(f"/api/applications/{application_id}/{action}", json=defaults | body)


@pytest.fixture
def officers(client):
    return Officers(client.app)
