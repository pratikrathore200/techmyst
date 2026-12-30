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
        lambda timeout=10.0, allow_cross_host_redirects=True: httpx.AsyncClient(
            transport=httpx.MockTransport(handler), timeout=timeout
        ),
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


@pytest.mark.asyncio
async def test_safe_fetch_pins_validated_ip_against_dns_rebinding_and_preserves_host(monkeypatch):
    import httpcore
    from app.scanners.base import BaseScanner

    dns_calls = []

    def rebinding_getaddrinfo(host, *_args, **_kwargs):
        dns_calls.append(host)
        # First lookup returns safe public IP; any subsequent lookup flips to 127.0.0.1!
        ip = "93.184.216.34" if len(dns_calls) == 1 else "127.0.0.1"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0))]

    monkeypatch.setattr(socket, "getaddrinfo", rebinding_getaddrinfo)

    captured_tcp = {}
    captured_tls = {}
    captured_http_headers = {}

    class FakeStream(httpcore.AsyncNetworkStream):
        async def read(self, max_bytes, timeout=None):
            return b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"

        async def write(self, buffer, timeout=None):
            captured_http_headers["raw"] = captured_http_headers.get("raw", b"") + bytes(buffer)

        async def aclose(self):
            return None

        async def start_tls(self, ssl_context, server_hostname=None, timeout=None):
            captured_tls["server_hostname"] = server_hostname
            return self

        def get_extra_info(self, info):
            return None

    class FakeBackend(httpcore.AsyncNetworkBackend):
        async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
            captured_tcp["host"] = host
            captured_tcp["port"] = port
            return FakeStream()

        async def connect_unix_socket(self, path, timeout=None, socket_options=None):
            raise AssertionError("unix socket should not be called")

        async def sleep(self, seconds):
            return None

    scanner = BaseScanner("Test", "test")
    async with scanner.get_async_client() as client:
        client._transport._pool = httpcore.AsyncConnectionPool(
            network_backend=httpcore.AsyncNetworkBackend()  # replaced below
        )
        from app.scanners.base import SafeAsyncNetworkBackend
        client._transport._pool = httpcore.AsyncConnectionPool(
            network_backend=SafeAsyncNetworkBackend(backend=FakeBackend())
        )
        res = await client.get("https://rebind.example/ping")
        assert res.status_code == 200
        assert res.text == "ok"

    # Only ONE DNS lookup occurred; TCP connected to the pinned IP; SNI & Host kept hostname
    assert len(dns_calls) == 1
    assert captured_tcp["host"] == "93.184.216.34"
    assert captured_tcp["port"] == 443
    assert captured_tls["server_hostname"] == "rebind.example"
    assert b"Host: rebind.example\r\n" in captured_http_headers["raw"]


@pytest.mark.asyncio
async def test_active_secrets_scanner_blocks_cross_host_redirects(monkeypatch):
    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")
    requested_hosts = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_hosts.append(request.url.host)
        if request.url.host == "verified.example":
            return httpx.Response(302, headers={"Location": "https://unverified-victim.example/secret.js"})
        return httpx.Response(200, text="should never be fetched")

    scanner = SecretsScanner()
    base_get_client = scanner.get_async_client
    monkeypatch.setattr(
        scanner,
        "get_async_client",
        lambda timeout=10.0, allow_cross_host_redirects=True: type(base_get_client())(
            transport=httpx.MockTransport(handler),
            allow_cross_host_redirects=allow_cross_host_redirects,
            timeout=timeout,
        ),
    )

    res = await scanner.run("https://verified.example")
    assert res["success"] is False
    assert "Cross-host redirect" in res["error"]
    assert requested_hosts == ["verified.example"]


@pytest.mark.asyncio
async def test_fuzzer_enforces_200_request_cap_concurrency_3_and_delay(monkeypatch):
    import asyncio
    from app.scanners import fuzzer as fuzzer_mod

    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")
    # Force an oversized wordlist > 200 to prove 4 wildcard probes + 196 paths = 200 total cap
    monkeypatch.setattr(fuzzer_mod, "PATHS_TO_FUZZ", [f"path_{i}" for i in range(250)])

    sleep_calls = []

    async def fake_sleep(delay):
        sleep_calls.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    in_flight = 0
    max_in_flight = 0
    total_requests = 0
    client_flags = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal total_requests
        total_requests += 1
        return httpx.Response(404, text="not found")

    scanner = fuzzer_mod.FuzzerScanner()
    monkeypatch.setattr(scanner, "validate_target_url", lambda target: "https://verified.example/")

    class CountingTransport(httpx.MockTransport):
        async def handle_async_request(self, request):
            nonlocal in_flight, max_in_flight
            in_flight += 1
            max_in_flight = max(max_in_flight, in_flight)
            try:
                return await super().handle_async_request(request)
            finally:
                in_flight -= 1

    from app.scanners.base import SafeAsyncClient

    def fake_get_client(timeout=10.0, allow_cross_host_redirects=True):
        client_flags.append(allow_cross_host_redirects)
        return SafeAsyncClient(
            transport=CountingTransport(handler),
            allow_cross_host_redirects=allow_cross_host_redirects,
            timeout=timeout,
        )

    monkeypatch.setattr(scanner, "get_async_client", fake_get_client)

    res = await scanner.run("https://verified.example")
    assert res["success"] is True
    assert client_flags == [False]
    assert max_in_flight <= 3
    # 4 wildcard probes + 196 path checks = 200 total requests
    assert total_requests == 200
    assert res["requests_sent"] == 200
    assert res["paths_scanned"] == 196
    assert all(d == 0.25 for d in sleep_calls)
    assert len(sleep_calls) >= 196


@pytest.mark.asyncio
async def test_safe_async_client_handles_gzip_without_double_decompression(monkeypatch):
    import gzip
    from app.scanners.base import SafeAsyncClient

    monkeypatch.setattr("app.scanners.base.safe_resolve", lambda host: "93.184.216.34")
    plain_html = b"<html><body><h1>Example Domain</h1></body></html>"
    compressed = gzip.compress(plain_html)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Encoding": "gzip",
                "Content-Type": "text/html; charset=utf-8",
                "Content-Length": str(len(compressed)),
            },
            content=compressed,
        )

    async with SafeAsyncClient(transport=httpx.MockTransport(handler)) as client:
        res = await client.get("https://example.com/")
        assert res.status_code == 200
        assert res.content == plain_html
        assert "Example Domain" in res.text
