from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from backend.database import Base, get_db
from backend.main import app, rate_limiter
from backend.security import parse_allowed_origins


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by an isolated temporary SQLite database."""
    rate_limiter.reset()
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
        rate_limiter.reset()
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


def test_register_honeypot_silently_rejects(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "secret-key")
    res = client.post(
        "/api/register",
        json=valid_registration_payload(website="https://spam.example.com"),
    )
    assert res.status_code == 201
    assert res.json()["id"] == 0

    admin_res = client.get(
        "/api/admin/registrations",
        headers={"X-API-Key": "secret-key"},
    )
    assert admin_res.status_code == 200
    assert admin_res.json() == []


def test_join_team_honeypot_silently_rejects(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "secret-key")
    res = client.post(
        "/api/join-team",
        json=valid_team_payload(website="http://bot-link.example"),
    )
    assert res.status_code == 201
    assert res.json()["id"] == 0

    admin_res = client.get(
        "/api/admin/team-applications",
        headers={"X-API-Key": "secret-key"},
    )
    assert admin_res.status_code == 200
    assert admin_res.json() == []


def test_rate_limit_register_per_ip(client: TestClient) -> None:
    for i in range(5):
        res = client.post(
            "/api/register",
            json=valid_registration_payload(email=f"user{i}@example.com"),
        )
        assert res.status_code == 201

    limited = client.post(
        "/api/register",
        json=valid_registration_payload(email="user5@example.com"),
    )
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    assert limited.json() == {"detail": "Too many requests. Please try again later."}


def test_rate_limit_join_team_per_ip(client: TestClient) -> None:
    for i in range(5):
        res = client.post(
            "/api/join-team",
            json=valid_team_payload(email=f"team{i}@example.com"),
        )
        assert res.status_code == 201

    limited = client.post(
        "/api/join-team",
        json=valid_team_payload(email="team5@example.com"),
    )
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    assert limited.json() == {"detail": "Too many requests. Please try again later."}


def test_request_body_size_limit(client: TestClient) -> None:
    oversized_reason = "x" * (20 * 1024)
    res = client.post(
        "/api/register",
        json=valid_registration_payload(reason=oversized_reason),
    )
    assert res.status_code == 413
    assert res.json() == {"detail": "Request body too large."}
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"


def test_security_headers_present(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_parse_allowed_origins_filters_empty_and_wildcard() -> None:
    assert parse_allowed_origins("") == []
    assert parse_allowed_origins("*") == []
    assert parse_allowed_origins(" https://gdg.example.com/ , *, http://localhost:8000 ") == [
        "https://gdg.example.com",
        "http://localhost:8000",
    ]


def test_database_error_does_not_leak_details(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_KEY", "secret-key")

    def broken_db():
        raise SQLAlchemyError("sqlite3.OperationalError: secret table path /var/db")
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = broken_db
    with TestClient(app, raise_server_exceptions=False) as err_client:
        res = err_client.get(
            "/api/admin/registrations",
            headers={"X-API-Key": "secret-key"},
        )
    assert res.status_code == 500
    assert res.json() == {"detail": "Internal server error."}
    assert "sqlite3" not in res.text
    assert "OperationalError" not in res.text
