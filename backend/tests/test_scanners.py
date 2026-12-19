import socket
import httpx
import pytest
from app.scanners.base import (
    MAX_RESPONSE_BYTES,
    SafeAsyncClient,
    is_safe_ip,
    safe_resolve,
    validate_safe_http_url,
)
from app.scanners.headers import HeadersScanner
from app.scanners.cors import CORSScanner
from app.scanners.secrets import SecretsScanner
from app.scanners.subdomain import normalize_subdomain


def test_is_safe_ip():
    # Private, loopback, link-local, CGNAT, reserved, multicast IPv4 & IPv6 must be blocked
    blocked_ips = [
        "127.0.0.1",
        "10.0.0.1",
        "172.16.5.4",
        "192.168.1.1",
        "169.254.169.254",
        "169.254.1.1",
        "100.64.0.1",       # CGNAT
        "100.127.255.254",  # CGNAT upper bound
        "0.0.0.0",
        "224.0.0.1",        # Multicast
        "240.0.0.1",        # Reserved
        "::1",              # IPv6 loopback
        "::",               # IPv6 unspecified
        "fe80::1",          # IPv6 link-local
        "fc00::1",          # IPv6 ULA
        "fd12:3456::1",     # IPv6 ULA
        "ff02::1",          # IPv6 multicast
        "::ffff:127.0.0.1", # IPv4-mapped IPv6
        "::ffff:100.64.0.1",
        "2001:db8::1",      # Documentation IPv6
    ]
    for ip in blocked_ips:
        assert not is_safe_ip(ip), f"Expected {ip} to be blocked"

    # Global unicast IPv4 & IPv6 must be allowed
    assert is_safe_ip("8.8.8.8")
    assert is_safe_ip("104.244.42.1")
    assert is_safe_ip("2606:4700:4700::1111")


def test_safe_resolve_blocked():
    with pytest.raises(ValueError, match="blocked/unsafe"):
        safe_resolve("localhost")

    with pytest.raises(ValueError):
        safe_resolve("127.0.0.1")

    with pytest.raises(ValueError):
        safe_resolve("169.254.169.254")

    with pytest.raises(ValueError):
        safe_resolve("100.64.0.5")


def test_validate_safe_http_url_ports_schemes_and_credentials(monkeypatch):
    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")

    assert validate_safe_http_url("https://example.com") == "https://example.com/"
    assert validate_safe_http_url("http://example.com:80/test") == "http://example.com:80/test"
    assert validate_safe_http_url("https://example.com:443/test") == "https://example.com:443/test"

    with pytest.raises(ValueError, match="HTTP/HTTPS"):
        validate_safe_http_url("file:///etc/passwd")

    with pytest.raises(ValueError, match="ports 80 and 443"):
        validate_safe_http_url("https://example.com:8443/")

    with pytest.raises(ValueError, match="ports 80 and 443"):
        validate_safe_http_url("http://example.com:8080/admin")

    with pytest.raises(ValueError, match="credentials"):
        validate_safe_http_url("https://user:secret@example.com/")


@pytest.mark.asyncio
async def test_safe_async_client_blocks_unsafe_redirect_and_strips_creds(monkeypatch):
    def fake_getaddrinfo(host, *_args, **_kwargs):
        if host == "public.example":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]
        if host == "internal.example":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 0))]
        raise socket.gaierror("unknown host")

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    seen_headers = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers[str(request.url)] = dict(request.headers)
        if request.url.path == "/to-ssrf":
            return httpx.Response(302, headers={"Location": "http://internal.example/latest/meta-data/"})
        if request.url.path == "/to-bad-port":
            return httpx.Response(302, headers={"Location": "https://public.example:8443/secret"})
        if request.url.path.startswith("/hop-"):
            hop = int(request.url.path.split("-")[1])
            return httpx.Response(302, headers={"Location": f"/hop-{hop + 1}"})
        return httpx.Response(200, text="ok")

    async with SafeAsyncClient(transport=httpx.MockTransport(handler)) as client:
        # Strips Authorization & Cookie headers automatically
        res = await client.get(
            "https://public.example/ok",
            headers={"Authorization": "Bearer secret", "Cookie": "sid=abc"},
        )
        assert res.status_code == 200
        sent = seen_headers["https://public.example/ok"]
        assert "authorization" not in sent
        assert "cookie" not in sent

        # Redirect to metadata IP must fail on hop re-validation
        with pytest.raises(ValueError, match="blocked/unsafe"):
            await client.get("https://public.example/to-ssrf")

        # Redirect to disallowed port must fail on hop re-validation
        with pytest.raises(ValueError, match="ports 80 and 443"):
            await client.get("https://public.example/to-bad-port")

        # More than 3 redirects must fail
        with pytest.raises(httpx.TooManyRedirects):
            await client.get("https://public.example/hop-1")


@pytest.mark.asyncio
async def test_safe_async_client_enforces_2mb_response_cap(monkeypatch):
    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/huge-stream":
            # Stream > 2 MB without Content-Length header
            return httpx.Response(200, content=b"A" * (MAX_RESPONSE_BYTES + 1024))
        return httpx.Response(200, text="small")

    async with SafeAsyncClient(transport=httpx.MockTransport(handler)) as client:
        ok = await client.get("https://example.com/small")
        assert ok.text == "small"

        with pytest.raises(ValueError, match="exceed"):
            await client.get("https://example.com/huge-stream")


@pytest.mark.asyncio
async def test_headers_scanner_invalid():
    scanner = HeadersScanner()
    # Scanning a blocked host should return success=False
    res = await scanner.run("http://127.0.0.1")
    assert not res["success"]
    assert "unsafe" in res["error"].lower() or "blocked" in res["error"].lower()


@pytest.mark.asyncio
async def test_cors_scanner_invalid():
    scanner = CORSScanner()
    res = await scanner.run("http://10.0.0.1")
    assert not res["success"]
    assert "unsafe" in res["error"].lower() or "blocked" in res["error"].lower()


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
