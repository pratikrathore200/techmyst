import jwt
import time
import pytest
from fastapi.testclient import TestClient
from app.core.database import TechMystDB
import app.main as main_module


@pytest.fixture
def isolated_client(tmp_path, monkeypatch):
    test_db = TechMystDB.__new__(TechMystDB)
    test_db.use_supabase = False
    test_db.supabase_client = None
    test_db.sqlite_conn_str = str(tmp_path / "test_techmyst.db")
    test_db._init_sqlite()
    monkeypatch.setattr(main_module, "db", test_db)
    main_module.RATE_LIMIT_STORE.clear()
    return TestClient(main_module.app)


def test_stats_endpoint_returns_real_counts(isolated_client):
    res = isolated_client.get("/api/stats")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["stats"]["total_scans"] == 0
    assert data["stats"]["completed_scans"] == 0
    assert data["stats"]["native_scanners"] == 6
    assert data["stats"]["tools_indexed"] == 6


def test_waitlist_saves_and_deduplicates(isolated_client):
    r1 = isolated_client.post("/api/waitlist", json={"email": "dev@example.com", "plan": "pro"})
    assert r1.status_code == 200
    assert r1.json()["already_registered"] is False

    r2 = isolated_client.post("/api/waitlist", json={"email": "DEV@example.com", "plan": "pro"})
    assert r2.status_code == 200
    assert r2.json()["already_registered"] is True


def test_chat_reports_offline_when_unconfigured(isolated_client, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    res = isolated_client.post("/api/chat", json={"messages": [{"role": "user", "content": "hi"}]})
    assert res.status_code == 503
    data = res.json()
    assert data["success"] is False
    assert data["offline"] is True
    assert "offline" in data["message"]["content"].lower()


def test_contact_saves_lead_without_smtp(isolated_client, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    res = isolated_client.post(
        "/api/contact",
        json={"name": "Alice", "email": "alice@example.com", "subject": "Audit", "message": "Hello"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["emailed"] is False


def test_user_bound_endpoints_disabled_when_supabase_unconfigured(isolated_client, monkeypatch):
    monkeypatch.delenv("SUPABASE_JWT_SECRET", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)

    # Even with a spoofed Bearer token, user-bound endpoints must be disabled (503)
    headers = {"Authorization": "Bearer spoofed-user-id-12345"}
    assert isolated_client.get("/api/scan/history", headers=headers).status_code == 503
    assert isolated_client.post("/api/scan/ssrf/generate", headers=headers).status_code == 503
    assert isolated_client.get("/api/scan/ssrf/history", headers=headers).status_code == 503


def test_jwt_verification_enforced_when_configured(isolated_client, monkeypatch):
    secret = "super-secret-supabase-jwt-test-key-32bytes"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)

    # Forged / non-JWT token must be rejected with 401
    bad_headers = {"Authorization": "Bearer fake-token-prefix-12345"}
    assert isolated_client.get("/api/scan/history", headers=bad_headers).status_code == 401
    assert isolated_client.post("/api/scan/ssrf/generate", headers=bad_headers).status_code == 401

    # Valid signed Supabase-style JWT must succeed and scope to 'sub'
    valid_jwt = jwt.encode(
        {
            "sub": "user-uuid-abc-123",
            "aud": "authenticated",
            "exp": int(time.time()) + 300,
        },
        secret,
        algorithm="HS256",
    )
    good_headers = {"Authorization": f"Bearer {valid_jwt}"}
    res = isolated_client.get("/api/scan/history", headers=good_headers)
    assert res.status_code == 200
    assert res.json() == {"success": True, "history": []}


def test_scan_ignores_spoofed_bearer_when_auth_unconfigured(isolated_client, monkeypatch):
    monkeypatch.delenv("SUPABASE_JWT_SECRET", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)

    async def noop_bg(*args, **kwargs):
        return None

    monkeypatch.setattr(main_module, "run_scan_background", noop_bg)
    res = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com"},
        headers={"Authorization": "Bearer spoofed-user-id-9999999999"},
    )
    assert res.status_code == 200
    scan_id = res.json()["scan_id"]
    scan_row = main_module.db.get_scan(scan_id)
    assert scan_row["user_id"] is None
