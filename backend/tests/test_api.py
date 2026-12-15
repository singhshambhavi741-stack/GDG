from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.database import Base, get_db
from backend.main import app


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_gdg.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def valid_registration_payload(**overrides) -> dict:
    payload = {
        "fullname": "  Aarav Sharma  ",
        "email": "  Aarav.Sharma@Example.com  ",
        "phone": " 9876543210 ",
        "department": "Computer Science & Engineering",
        "year": "Second Year",
        "interests": ["Web Development", "AI & ML", "Web Development"],
        "reason": "  I want to build projects and learn with peers at GDG.  ",
    }
    payload.update(overrides)
    return payload


def valid_team_payload(**overrides) -> dict:
    payload = {
        "name": "  Priya Patil  ",
        "email": "  Priya.Patil@Example.com  ",
        "year": "Third Year",
        "domain": "Content & Social Media",
        "reason": "  I enjoy organizing workshops and writing technical articles.  ",
    }
    payload.update(overrides)
    return payload


def test_register_success_and_admin_listing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-test-key")

    res = client.post("/api/register", json=valid_registration_payload())
    assert res.status_code == 201
    data = res.json()
    assert data["fullname"] == "Aarav Sharma"
    assert data["email"] == "aarav.sharma@example.com"
    assert data["department"] == "Computer Science & Engineering"
    assert data["year"] == "Second Year"
    assert data["interests"] == ["Web Development", "AI & ML"]

    admin_res = client.get(
        "/api/admin/registrations",
        headers={"X-API-Key": "super-secret-test-key"},
    )
    assert admin_res.status_code == 200
    rows = admin_res.json()
    assert len(rows) == 1
    assert rows[0]["id"] == data["id"]
    assert rows[0]["phone"] == "9876543210"
    assert rows[0]["reason"] == "I want to build projects and learn with peers at GDG."


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    first = client.post("/api/register", json=valid_registration_payload())
    assert first.status_code == 201

    duplicate = client.post(
        "/api/register",
        json=valid_registration_payload(email="aarav.sharma@example.com"),
    )
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"phone": "123456789"},
        {"phone": "12345678901"},
        {"phone": "98765abc10"},
        {"interests": []},
        {"interests": ["Blockchain"]},
        {"department": "Aerospace Engineering"},
        {"year": "Fifth Year"},
        {"reason": "   short   "},
        {"fullname": " A "},
    ],
)
def test_register_invalid_input_returns_422(
    client: TestClient, overrides: dict
) -> None:
    res = client.post("/api/register", json=valid_registration_payload(**overrides))
    assert res.status_code == 422


def test_join_team_success_and_admin_listing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "super-secret-test-key")

    res = client.post("/api/join-team", json=valid_team_payload())
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "Priya Patil"
    assert data["email"] == "priya.patil@example.com"
    assert data["year"] == "Third Year"
    assert data["domain"] == "Content & Social Media"

    admin_res = client.get(
        "/api/admin/team-applications",
        headers={"X-API-Key": "super-secret-test-key"},
    )
    assert admin_res.status_code == 200
    rows = admin_res.json()
    assert len(rows) == 1
    assert rows[0]["id"] == data["id"]
    assert rows[0]["reason"] == "I enjoy organizing workshops and writing technical articles."


def test_join_team_duplicate_email_returns_409(client: TestClient) -> None:
    first = client.post("/api/join-team", json=valid_team_payload())
    assert first.status_code == 201

    duplicate = client.post(
        "/api/join-team",
        json=valid_team_payload(email="PRIYA.PATIL@EXAMPLE.COM"),
    )
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "bad-email"},
        {"year": "Alumni"},
        {"domain": "Finance"},
        {"reason": "   too short   "},
        {"name": " X "},
    ],
)
def test_join_team_invalid_input_returns_422(
    client: TestClient, overrides: dict
) -> None:
    res = client.post("/api/join-team", json=valid_team_payload(**overrides))
    assert res.status_code == 422


@pytest.mark.parametrize(
    "endpoint",
    ["/api/admin/registrations", "/api/admin/team-applications"],
)
def test_admin_endpoints_deny_when_env_unset_or_empty(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, endpoint: str
) -> None:
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    assert client.get(endpoint).status_code == 401
    assert client.get(endpoint, headers={"X-API-Key": "anything"}).status_code == 401

    monkeypatch.setenv("ADMIN_API_KEY", "")
    assert client.get(endpoint, headers={"X-API-Key": ""}).status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    ["/api/admin/registrations", "/api/admin/team-applications"],
)
def test_admin_endpoints_deny_missing_or_wrong_api_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, endpoint: str
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "correct-secret-key")

    assert client.get(endpoint).status_code == 401
    assert client.get(endpoint, headers={"X-API-Key": "wrong-key"}).status_code == 401
