import httpx
import pytest
from app.scanners.base import safe_resolve, is_safe_ip
from app.scanners.headers import HeadersScanner
from app.scanners.cors import CORSScanner
from app.scanners.secrets import SecretsScanner
from app.scanners.subdomain import normalize_subdomain


def test_is_safe_ip():
    # Private IPs should be unsafe
    assert not is_safe_ip("127.0.0.1")
    assert not is_safe_ip("10.0.0.1")
    assert not is_safe_ip("192.168.1.1")
    assert not is_safe_ip("169.254.169.254")
    assert not is_safe_ip("::1")

    # Public IPs should be safe
    assert is_safe_ip("8.8.8.8")
    assert is_safe_ip("104.244.42.1")  # Twitter IP


def test_safe_resolve_blocked():
    # Resolving localhost/loopback targets should raise ValueError
    with pytest.raises(ValueError, match="Target host.*resolved only to blocked/unsafe IPs."):
        safe_resolve("localhost")

    with pytest.raises(ValueError):
        safe_resolve("127.0.0.1")

    with pytest.raises(ValueError):
        safe_resolve("169.254.169.254")


@pytest.mark.asyncio
async def test_headers_scanner_invalid():
    scanner = HeadersScanner()
    # Scanning a blocked host should return success=False
    res = await scanner.run("http://127.0.0.1")
    assert not res["success"]
    assert "unsafe" in res["error"] or "blocked" in res["error"]


@pytest.mark.asyncio
async def test_cors_scanner_invalid():
    scanner = CORSScanner()
    res = await scanner.run("http://10.0.0.1")
    assert not res["success"]
    assert "unsafe" in res["error"] or "blocked" in res["error"]


def test_normalize_subdomain_validation():
    assert normalize_subdomain("example.com", "example.com") == "example.com"
    assert normalize_subdomain("api.example.com", "example.com") == "api.example.com"
    assert normalize_subdomain("*.dev.example.com", "example.com") == "dev.example.com"
    assert normalize_subdomain("API.Example.com.", "example.com") == "api.example.com"

    # Reject partial suffix matches, spaces, emails, and malformed labels
    assert normalize_subdomain("m.testexample.com", "example.com") is None
    assert normalize_subdomain("as207960 test intermediate - example.com", "example.com") is None
    assert normalize_subdomain("user@example.com", "example.com") is None
    assert normalize_subdomain("-bad.example.com", "example.com") is None
    assert normalize_subdomain("sub..example.com", "example.com") is None


@pytest.mark.asyncio
async def test_secrets_scanner_runs_and_masks_to_first_4_chars(monkeypatch):
    fake_html = '<html><head><script src="/app.js"></script></head></html>'
    fake_js = 'const aws = "AKIA1234567890ABCDEF"; const api_key = "supersecret9876";'

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app.js":
            return httpx.Response(200, text=fake_js)
        return httpx.Response(200, text=fake_html)

    scanner = SecretsScanner()
    monkeypatch.setattr(scanner, "validate_target_url", lambda target: "https://example.com/")
    monkeypatch.setattr(
        scanner,
        "get_async_client",
        lambda timeout=10.0: httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=timeout),
    )

    res = await scanner.run("https://example.com")
    assert res["success"] is True
    assert res["scripts_scanned_count"] == 1
    assert res["findings_count"] >= 2

    combined_snippets = " ".join(f["snippet"] for f in res["findings"])
    # First 4 chars retained
    assert "AKIA****" in combined_snippets
    assert "supe****" in combined_snippets
    # Raw secret and suffix must never appear
    assert "1234567890ABCDEF" not in combined_snippets
    assert "CDEF" not in combined_snippets
    assert "supersecret9876" not in combined_snippets
    assert "9876" not in combined_snippets
