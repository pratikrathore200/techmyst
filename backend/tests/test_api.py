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
