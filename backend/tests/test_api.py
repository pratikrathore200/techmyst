import jwt
import time
import httpx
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
        json={"target": "https://example.com", "authorized_consent": True},
        headers={"Authorization": "Bearer spoofed-user-id-9999999999"},
    )
    assert res.status_code == 200
    scan_id = res.json()["scan_id"]
    scan_row = main_module.db.get_scan(scan_id)
    assert scan_row["user_id"] is None
    assert scan_row["consent_at"] is not None
    assert scan_row["consent_ip"] is not None


def test_active_tools_require_verified_domain_and_passive_stay_open(isolated_client, monkeypatch):
    secret = "super-secret-supabase-jwt-test-key-32bytes"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)

    async def noop_bg(*args, **kwargs):
        return None

    monkeypatch.setattr(main_module, "run_scan_background", noop_bg)

    # Passive tool works anonymously on any public URL
    passive_res = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com", "authorized_consent": True},
    )
    assert passive_res.status_code == 200

    # Active tool without auth must fail 401
    anon_active = isolated_client.post(
        "/api/scan/js-secrets-scanner",
        json={"target": "https://example.com", "authorized_consent": True},
    )
    assert anon_active.status_code == 401

    valid_jwt = jwt.encode(
        {"sub": "user-uuid-verify-1", "aud": "authenticated", "exp": int(time.time()) + 300},
        secret,
        algorithm="HS256",
    )
    auth_headers = {"Authorization": f"Bearer {valid_jwt}"}

    # Active tool on unverified domain must fail 403
    unverified_res = isolated_client.post(
        "/api/scan/js-secrets-scanner",
        json={"target": "https://example.com", "authorized_consent": True},
        headers=auth_headers,
    )
    assert unverified_res.status_code == 403

    # Create challenge & verify via mocked .well-known check
    monkeypatch.setattr("app.main.safe_resolve", lambda host: "93.184.216.34", raising=False)
    monkeypatch.setattr("app.core.domain_verify.safe_resolve", lambda host: "93.184.216.34")
    ch = isolated_client.post("/api/domains/challenge", json={"domain": "example.com"}, headers=auth_headers)
    assert ch.status_code == 200
    token = ch.json()["token"]
    assert token.startswith("techmyst-verify=")

    async def fake_well_known(domain, expected):
        return domain == "example.com" and expected == token

    monkeypatch.setattr(main_module, "verify_well_known_file", fake_well_known)
    ver = isolated_client.post(
        "/api/domains/verify",
        json={"domain": "example.com", "method": "http_file"},
        headers=auth_headers,
    )
    assert ver.status_code == 200
    assert ver.json()["domain"]["verified"] is True

    # Now active tool succeeds for verified apex and its subdomains
    ok_res = isolated_client.post(
        "/api/scan/js-secrets-scanner",
        json={"target": "https://app.example.com/", "authorized_consent": True},
        headers=auth_headers,
    )
    assert ok_res.status_code == 200


def test_verified_domain_matching_exact_rules(tmp_path):
    test_db = TechMystDB.__new__(TechMystDB)
    test_db.use_supabase = False
    test_db.supabase_client = None
    test_db.sqlite_conn_str = str(tmp_path / "domain_match.db")
    test_db._init_sqlite()

    test_db.create_or_get_domain_challenge("u1", "example.com", "techmyst-verify=abc")
    test_db.mark_domain_verified("u1", "example.com", "dns_txt")

    assert test_db.is_domain_verified("u1", "example.com") is True
    assert test_db.is_domain_verified("u1", "api.example.com") is True
    assert test_db.is_domain_verified("u1", "a.b.example.com") is True

    # Must NOT match lookalikes or suffix hijacks
    assert test_db.is_domain_verified("u1", "badexample.com") is False
    assert test_db.is_domain_verified("u1", "example.com.evil.com") is False
    assert test_db.is_domain_verified("u1", "not-example.com") is False
    assert test_db.is_domain_verified("u1", "") is False


@pytest.mark.asyncio
async def test_domain_verify_uses_safe_client(monkeypatch):
    from app.core import domain_verify
    from app.scanners.base import BaseScanner, SafeAsyncClient

    used_clients = []
    orig_get_async_client = BaseScanner.get_async_client

    def spy_get_async_client(self, timeout=10.0, allow_cross_host_redirects=True):
        def handler(request: httpx.Request) -> httpx.Response:
            if "cloudflare-dns" in request.url.host:
                return httpx.Response(200, json={"Answer": [{"data": '"techmyst-verify=tok123"'}]})
            if request.url.path == "/.well-known/techmyst-verify.txt":
                return httpx.Response(200, text="techmyst-verify=tok123")
            return httpx.Response(404)

        client = SafeAsyncClient(
            transport=httpx.MockTransport(handler),
            allow_cross_host_redirects=allow_cross_host_redirects,
            timeout=timeout,
        )
        used_clients.append(type(client))
        return client

    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")
    monkeypatch.setattr(BaseScanner, "get_async_client", spy_get_async_client)

    assert await domain_verify.verify_dns_txt("example.com", "techmyst-verify=tok123") is True
    assert await domain_verify.verify_well_known_file("example.com", "techmyst-verify=tok123") is True
    assert len(used_clients) == 2
    assert all(c is SafeAsyncClient for c in used_clients)


def test_fuzzer_feature_flag_default_off_and_verified_when_on(isolated_client, monkeypatch):
    secret = "super-secret-supabase-jwt-test-key-32bytes"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.delenv("ENABLE_FUZZER", raising=False)

    async def noop_bg(*args, **kwargs):
        return None

    monkeypatch.setattr(main_module, "run_scan_background", noop_bg)

    assert isolated_client.get("/api/health").json()["fuzzer_enabled"] is False

    valid_jwt = jwt.encode(
        {"sub": "user-fuzz-1", "aud": "authenticated", "exp": int(time.time()) + 300},
        secret,
        algorithm="HS256",
    )
    auth_headers = {"Authorization": f"Bearer {valid_jwt}"}
    main_module.db.create_or_get_domain_challenge("user-fuzz-1", "example.com", "techmyst-verify=x")
    main_module.db.mark_domain_verified("user-fuzz-1", "example.com", "dns_txt")

    # Disabled by default -> 503 even with verified domain
    disabled_res = isolated_client.post(
        "/api/scan/directory-fuzzer",
        json={"target": "https://example.com", "authorized_consent": True},
        headers=auth_headers,
    )
    assert disabled_res.status_code == 503

    # Enabled via env -> works for verified domain
    monkeypatch.setenv("ENABLE_FUZZER", "true")
    assert isolated_client.get("/api/health").json()["fuzzer_enabled"] is True
    enabled_res = isolated_client.post(
        "/api/scan/directory-fuzzer",
        json={"target": "https://example.com", "authorized_consent": True},
        headers=auth_headers,
    )
    assert enabled_res.status_code == 200


def test_consent_required_and_proxy_ip_rate_limit_and_turnstile(isolated_client, monkeypatch):
    async def noop_bg(*args, **kwargs):
        return None

    monkeypatch.setattr(main_module, "run_scan_background", noop_bg)

    # 1. Missing authorization consent -> 400
    no_consent = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com"},
    )
    assert no_consent.status_code == 400

    # 2. Turnstile required on anonymous scans when TURNSTILE_SECRET_KEY is configured
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "turnstile-test-secret")
    missing_captcha = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com", "authorized_consent": True},
        headers={"X-Forwarded-For": "203.0.113.10, 10.0.0.1"},
    )
    assert missing_captcha.status_code == 400

    async def fake_turnstile_ok(token, ip):
        if token != "valid-cf-token":
            raise main_module.HTTPException(status_code=403, detail="CAPTCHA verification failed.")

    monkeypatch.setattr(main_module, "verify_turnstile_token", fake_turnstile_ok)

    # 3. Proxy X-Forwarded-For real client IP used for consent_ip and rate limit (5/min anon)
    for _ in range(5):
        ok = isolated_client.post(
            "/api/scan/headers-checker",
            json={"target": "https://example.com", "authorized_consent": True, "turnstile_token": "valid-cf-token"},
            headers={"X-Forwarded-For": "203.0.113.10, 10.0.0.1"},
        )
        assert ok.status_code == 200
        row = main_module.db.get_scan(ok.json()["scan_id"])
        assert row["consent_ip"] == "203.0.113.10"
        assert row["consent_at"] is not None

    # 6th request from same X-Forwarded-For IP -> 429
    limited = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com", "authorized_consent": True, "turnstile_token": "valid-cf-token"},
        headers={"X-Forwarded-For": "203.0.113.10, 10.0.0.1"},
    )
    assert limited.status_code == 429

    # Different X-Forwarded-For IP is not blocked by the first IP's quota
    other_ip = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com", "authorized_consent": True, "turnstile_token": "valid-cf-token"},
        headers={"X-Forwarded-For": "198.51.100.25, 10.0.0.1"},
    )
    assert other_ip.status_code == 200


def test_ssrf_callback_expiry_caps_and_rate_limit(isolated_client, monkeypatch):
    secret = "super-secret-supabase-jwt-test-key-32bytes"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)

    # Unknown token -> 404
    assert isolated_client.get("/api/callback/nonexistent-token").status_code == 404

    valid_jwt = jwt.encode(
        {"sub": "user-ssrf-1", "aud": "authenticated", "exp": int(time.time()) + 300},
        secret,
        algorithm="HS256",
    )
    auth_headers = {"Authorization": f"Bearer {valid_jwt}"}

    gen = isolated_client.post("/api/scan/ssrf/generate", headers=auth_headers)
    assert gen.status_code == 200
    token = gen.json()["token"]

    # Body > 10KB is capped at 10KB and multiple callbacks per token are allowed
    large_body = "A" * 20000
    r1 = isolated_client.post(f"/api/callback/{token}", content=large_body)
    assert r1.status_code == 200
    r2 = isolated_client.post(f"/api/callback/{token}", content="second")
    assert r2.status_code == 200

    history = isolated_client.get("/api/scan/ssrf/history", headers=auth_headers).json()["callbacks"]
    assert len(history) == 2
    assert all(len(c["request_body"]) <= 10000 for c in history)

    # Per-token cap (100 stored callbacks)
    with monkeypatch.context() as mp:
        mp.setattr(main_module.db, "count_callbacks_in_last_hour", lambda t: 100)
        assert isolated_client.get(f"/api/callback/{token}").status_code == 429

    # Expired token (>1h old) -> 410
    conn = main_module.db.get_sqlite_conn()
    conn.execute(
        "UPDATE ssrf_callbacks SET created_at = datetime('now', '-2 hours') WHERE token = ? AND request_ip IS NULL",
        (token,),
    )
    conn.commit()
    conn.close()
    assert isolated_client.get(f"/api/callback/{token}").status_code == 410

    # Per-IP rate limit (60/min)
    main_module.RATE_LIMIT_STORE.clear()
    for _ in range(60):
        res = isolated_client.get("/api/callback/unknown-tok", headers={"X-Forwarded-For": "203.0.113.55"})
        assert res.status_code == 404
    assert isolated_client.get("/api/callback/unknown-tok", headers={"X-Forwarded-For": "203.0.113.55"}).status_code == 429


def test_spoofed_x_forwarded_for_cannot_bypass_rate_limit(isolated_client, monkeypatch):
    async def noop_bg(*args, **kwargs):
        return None

    monkeypatch.setattr(main_module, "run_scan_background", noop_bg)
    monkeypatch.delenv("TURNSTILE_SECRET_KEY", raising=False)

    # Behind Railway's proxy, the real client IP is appended on the right.
    # Rotating a spoofed leftmost X-Forwarded-For IP must still hit the 5/min limit.
    for i in range(5):
        res = isolated_client.post(
            "/api/scan/headers-checker",
            json={"target": "https://example.com", "authorized_consent": True},
            headers={"X-Forwarded-For": f"192.0.2.{i + 1}, 198.51.100.77, 10.0.0.2"},
        )
        assert res.status_code == 200
        row = main_module.db.get_scan(res.json()["scan_id"])
        assert row["consent_ip"] == "198.51.100.77"

    blocked = isolated_client.post(
        "/api/scan/headers-checker",
        json={"target": "https://example.com", "authorized_consent": True},
        headers={"X-Forwarded-For": "192.0.2.250, 198.51.100.77, 10.0.0.2"},
    )
    assert blocked.status_code == 429
