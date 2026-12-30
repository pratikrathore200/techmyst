import socket
import ipaddress
import urllib.parse
import asyncio
import contextvars
import httpx
import httpcore
import logging
from typing import Optional, Dict, Any

# Per-task pinned DNS map so validation and TCP connect share one DNS lookup
_PINNED_HOST_IPS: contextvars.ContextVar[Optional[Dict[str, str]]] = contextvars.ContextVar(
    "_PINNED_HOST_IPS", default=None
)

# Configure logger
logger = logging.getLogger("techmyst.scanner")
logging.basicConfig(level=logging.INFO)

ALLOWED_SCHEMES = ("http", "https")
ALLOWED_PORTS = (80, 443)
MAX_REDIRECTS = 3
MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB response size cap
DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)
SENSITIVE_REQUEST_HEADERS = ("authorization", "cookie", "proxy-authorization")

# Strict blocklist for private, loopback, link-local, CGNAT, and reserved IP ranges (IPv4 + IPv6)
BLOCKED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),          # IPv4 "this" network
    ipaddress.ip_network("10.0.0.0/8"),         # RFC1918 private
    ipaddress.ip_network("100.64.0.0/10"),      # CGNAT (RFC6598)
    ipaddress.ip_network("127.0.0.0/8"),        # IPv4 loopback
    ipaddress.ip_network("169.254.0.0/16"),     # IPv4 link-local & cloud metadata (169.254.169.254)
    ipaddress.ip_network("172.16.0.0/12"),      # RFC1918 private
    ipaddress.ip_network("192.0.0.0/24"),      # IETF protocol assignments
    ipaddress.ip_network("192.0.2.0/24"),       # TEST-NET-1
    ipaddress.ip_network("192.168.0.0/16"),     # RFC1918 private
    ipaddress.ip_network("198.18.0.0/15"),      # Benchmarking
    ipaddress.ip_network("198.51.100.0/24"),    # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),     # TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),        # Multicast
    ipaddress.ip_network("240.0.0.0/4"),        # Reserved / broadcast
    ipaddress.ip_network("::/128"),             # IPv6 unspecified
    ipaddress.ip_network("::1/128"),            # IPv6 loopback
    ipaddress.ip_network("::ffff:0:0/96"),      # IPv4-mapped IPv6
    ipaddress.ip_network("64:ff9b::/96"),       # NAT64
    ipaddress.ip_network("64:ff9b:1::/48"),     # Local-use NAT64
    ipaddress.ip_network("100::/64"),           # Discard-only
    ipaddress.ip_network("2001::/32"),          # Teredo
    ipaddress.ip_network("2001:2::/48"),        # Benchmarking
    ipaddress.ip_network("2001:db8::/32"),      # Documentation
    ipaddress.ip_network("2002::/16"),          # 6to4
    ipaddress.ip_network("fc00::/7"),           # IPv6 unique local (private)
    ipaddress.ip_network("fe80::/10"),          # IPv6 link-local
    ipaddress.ip_network("ff00::/8"),           # IPv6 multicast
]


def is_safe_ip(ip_str: str) -> bool:
    """Return True iff ip_str is a global public unicast IP (IPv4 or IPv6)."""
    try:
        # Strip IPv6 zone index if present (e.g. fe80::1%eth0)
        cleaned = ip_str.split("%", 1)[0]
        ip = ipaddress.ip_address(cleaned)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped

        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
            or not ip.is_global
        ):
            return False

        for network in BLOCKED_NETWORKS:
            if ip in network:
                return False
        return True
    except ValueError:
        return False


def safe_resolve(host: str) -> str:
    """Resolve host to an IP address, ensuring ALL returned records are safe public IPs."""
    cleaned = host.strip().strip("[]")
    try:
        ipaddress.ip_address(cleaned.split("%", 1)[0])
        if is_safe_ip(cleaned):
            return cleaned
        raise ValueError(f"Unsafe target IP: {host}")
    except ValueError as direct_err:
        # If it parsed as an IP and failed is_safe_ip, propagate immediately
        if str(direct_err).startswith("Unsafe target IP:"):
            raise

    try:
        addr_info = socket.getaddrinfo(cleaned, None)
        resolved_ips = []
        for _family, _socktype, _proto, _canonname, sockaddr in addr_info:
            ip = sockaddr[0]
            if not is_safe_ip(ip):
                raise ValueError(f"Target host '{host}' resolved to blocked/unsafe IP '{ip}'.")
            resolved_ips.append(ip)
        if not resolved_ips:
            raise ValueError(f"Target host '{host}' resolved only to blocked/unsafe IPs.")
        return resolved_ips[0]
    except ValueError:
        raise
    except socket.gaierror as e:
        raise ValueError(f"Failed to resolve host '{host}': {e}")
    except Exception as e:
        raise ValueError(f"Error resolving host '{host}': {e}")


def validate_safe_http_url(raw_url: str, resolve_dns: bool = True) -> str:
    """Validate an http/https URL (ports 80/443 only, no embedded credentials, safe public host)."""
    clean_url, _ = validate_and_resolve_http_url(raw_url, resolve_dns=resolve_dns)
    return clean_url


def validate_and_resolve_http_url(raw_url: str, resolve_dns: bool = True) -> tuple[str, Optional[str]]:
    """Validate an http/https URL and optionally resolve its host once to a safe IP."""
    parsed = urllib.parse.urlparse(raw_url.strip())
    if not parsed.scheme:
        parsed = urllib.parse.urlparse(f"https://{raw_url.strip()}")

    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise ValueError(f"Invalid protocol: {parsed.scheme}. Only HTTP/HTTPS targets are allowed.")

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URLs containing embedded credentials are not allowed.")

    host = parsed.hostname
    if not host:
        raise ValueError("Target must contain a valid hostname or domain.")

    try:
        port = parsed.port
    except ValueError as e:
        raise ValueError(f"Invalid port in URL: {e}")

    if port is not None and port not in ALLOWED_PORTS:
        raise ValueError(f"Port {port} is blocked. Only ports 80 and 443 are allowed.")

    resolved_ip: Optional[str] = None
    if resolve_dns:
        resolved_ip = safe_resolve(host)

    # Preserve IPv6 brackets in reconstructed URL if needed
    formatted_host = f"[{host}]" if ":" in host else host
    port_part = f":{port}" if port else ""
    path_part = parsed.path if parsed.path else "/"
    query_part = f"?{parsed.query}" if parsed.query else ""
    return f"{scheme}://{formatted_host}{port_part}{path_part}{query_part}", resolved_ip


class SafeAsyncNetworkBackend(httpcore.AsyncNetworkBackend):
    """Custom Async Network Backend for httpcore that pins TCP connections to safe IPs."""

    def __init__(self, backend: Optional[httpcore.AsyncNetworkBackend] = None):
        self._backend = backend or httpcore.AnyIOBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: Optional[float] = None,
        local_address: Optional[str] = None,
        **kwargs,
    ) -> httpcore.AsyncNetworkStream:
        if port not in ALLOWED_PORTS:
            raise ValueError(f"Port {port} is blocked. Only ports 80 and 443 are allowed.")
        pinned = _PINNED_HOST_IPS.get()
        if pinned and host.lower() in pinned:
            safe_ip = pinned[host.lower()]
        else:
            safe_ip = await asyncio.to_thread(safe_resolve, host)
        return await self._backend.connect_tcp(
            host=safe_ip,
            port=port,
            timeout=timeout,
            local_address=local_address,
            **kwargs,
        )

    async def connect_unix(
        self,
        path: str,
        timeout: Optional[float] = None,
    ) -> httpcore.AsyncNetworkStream:
        raise ValueError("Unix socket connections are blocked for safety.")


class SafeSyncNetworkBackend(httpcore.NetworkBackend):
    """Custom Sync Network Backend for httpcore that pins TCP connections to safe IPs."""

    def __init__(self, backend: Optional[httpcore.NetworkBackend] = None):
        self._backend = backend or httpcore.SyncBackend()

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: Optional[float] = None,
        local_address: Optional[str] = None,
        **kwargs,
    ) -> httpcore.NetworkStream:
        if port not in ALLOWED_PORTS:
            raise ValueError(f"Port {port} is blocked. Only ports 80 and 443 are allowed.")
        safe_ip = safe_resolve(host)
        return self._backend.connect_tcp(
            host=safe_ip,
            port=port,
            timeout=timeout,
            local_address=local_address,
            **kwargs,
        )

    def connect_unix(
        self,
        path: str,
        timeout: Optional[float] = None,
    ) -> httpcore.NetworkStream:
        raise ValueError("Unix socket connections are blocked for safety.")


class SafeAsyncClient(httpx.AsyncClient):
    """httpx AsyncClient enforcing SSRF checks on every redirect hop, max 3 redirects,
    2 MB response cap, strict timeouts, and no credential forwarding."""

    def __init__(
        self,
        *args,
        max_redirects: int = MAX_REDIRECTS,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
        allow_cross_host_redirects: bool = True,
        **kwargs,
    ):
        kwargs.setdefault("follow_redirects", False)
        super().__init__(*args, **kwargs)
        self._safe_max_redirects = max_redirects
        self._safe_max_bytes = max_response_bytes
        self._allow_cross_host_redirects = allow_cross_host_redirects

    @staticmethod
    def _strip_sensitive_headers(headers: httpx.Headers) -> httpx.Headers:
        cleaned = httpx.Headers(headers)
        for h in SENSITIVE_REQUEST_HEADERS:
            if h in cleaned:
                del cleaned[h]
        return cleaned

    async def _send_with_size_cap(self, request: httpx.Request) -> httpx.Response:
        response = await super().send(request, stream=True, follow_redirects=False)
        chunks = []
        total_bytes = 0
        try:
            content_length = response.headers.get("content-length")
            if content_length is not None:
                try:
                    if int(content_length) > self._safe_max_bytes:
                        raise ValueError(
                            f"Response Content-Length ({content_length} bytes) exceeds {self._safe_max_bytes} byte limit."
                        )
                except ValueError as exc:
                    if "exceeds" in str(exc):
                        raise

            async for chunk in response.aiter_bytes():
                total_bytes += len(chunk)
                if total_bytes > self._safe_max_bytes:
                    raise ValueError(
                        f"Response size exceeded maximum allowed {self._safe_max_bytes} bytes."
                    )
                chunks.append(chunk)

            body = b"".join(chunks)
            # aiter_bytes() already decompressed the body; strip content-encoding so
            # constructing httpx.Response doesn't attempt to decompress it a second time.
            rebuilt_headers = httpx.Headers(response.headers)
            while "content-encoding" in rebuilt_headers:
                del rebuilt_headers["content-encoding"]
            return httpx.Response(
                status_code=response.status_code,
                headers=rebuilt_headers,
                content=body,
                request=request,
                extensions=response.extensions,
            )
        finally:
            await response.aclose()

    async def send(
        self,
        request: httpx.Request,
        *,
        follow_redirects: Any = True,
        **kwargs,
    ) -> httpx.Response:
        # Never forward authorization/cookie credentials on outbound scanner requests
        current_headers = self._strip_sensitive_headers(request.headers)
        validated_url, pinned_ip = validate_and_resolve_http_url(str(request.url), resolve_dns=True)
        initial_host = (urllib.parse.urlparse(validated_url).hostname or "").lower()
        current_request = self.build_request(
            method=request.method,
            url=validated_url,
            headers=current_headers,
            content=request.content,
        )
        # Preserve explicit timeout extension if passed on the original request
        if "timeout" in request.extensions:
            current_request.extensions["timeout"] = request.extensions["timeout"]

        should_follow = True if isinstance(follow_redirects, type(httpx.USE_CLIENT_DEFAULT)) else bool(follow_redirects)

        redirects_followed = 0
        history = []
        while True:
            req_host = (current_request.url.host or "").lower()
            token = _PINNED_HOST_IPS.set({req_host: pinned_ip} if pinned_ip else None)
            try:
                response = await self._send_with_size_cap(current_request)
            finally:
                _PINNED_HOST_IPS.reset(token)

            response.history = list(history)

            if not (should_follow and response.is_redirect):
                return response

            location = response.headers.get("location")
            if not location:
                return response

            redirects_followed += 1
            if redirects_followed > self._safe_max_redirects:
                raise httpx.TooManyRedirects(
                    f"Exceeded maximum allowed redirects ({self._safe_max_redirects}).",
                    request=current_request,
                )

            next_url = str(current_request.url.join(location))
            validated_next_url, next_pinned_ip = validate_and_resolve_http_url(next_url, resolve_dns=True)
            next_host = (urllib.parse.urlparse(validated_next_url).hostname or "").lower()
            if not self._allow_cross_host_redirects and next_host != initial_host:
                raise ValueError(
                    f"Cross-host redirect from '{initial_host}' to '{next_host}' is blocked."
                )
            pinned_ip = next_pinned_ip

            history.append(response)
            next_method = (
                "GET"
                if response.status_code == 303
                or (response.status_code in (301, 302) and current_request.method == "POST")
                else current_request.method
            )
            # Re-strip sensitive headers and never forward credentials on redirect hops
            next_headers = self._strip_sensitive_headers(current_request.headers)
            if "host" in next_headers:
                del next_headers["host"]
            current_request = self.build_request(
                method=next_method,
                url=validated_next_url,
                headers=next_headers,
            )
            if "timeout" in request.extensions:
                current_request.extensions["timeout"] = request.extensions["timeout"]


class BaseScanner:
    """Base class for all security and developer tools scanners."""

    def __init__(self, name: str, slug: str):
        self.name = name
        self.slug = slug

    def validate_target_url(self, target: str) -> str:
        """Validate target URL format, allowed ports (80/443), and safe public DNS resolution."""
        return validate_safe_http_url(target, resolve_dns=True)

    def validate_target_domain(self, target: str) -> str:
        """Validate target is a plain domain/hostname resolving to safe public IPs."""
        cleaned = target.strip().lower()
        if "://" in cleaned:
            cleaned = urllib.parse.urlparse(cleaned).hostname or ""

        if "/" in cleaned:
            cleaned = cleaned.split("/")[0]

        if ":" in cleaned:
            cleaned = cleaned.split(":")[0]

        if not cleaned:
            raise ValueError("Invalid target domain.")

        safe_resolve(cleaned)
        return cleaned

    def get_async_client(
        self,
        timeout: float = 10.0,
        allow_cross_host_redirects: bool = True,
    ) -> SafeAsyncClient:
        """Get an async httpx client with SSRF pinning, 3-redirect cap, 2MB cap, and strict timeouts."""
        clamped_timeout = httpx.Timeout(
            connect=min(5.0, timeout),
            read=min(10.0, timeout),
            write=min(5.0, timeout),
            pool=min(5.0, timeout),
        )
        transport = httpx.AsyncHTTPTransport()
        transport._pool = httpcore.AsyncConnectionPool(
            network_backend=SafeAsyncNetworkBackend()
        )
        return SafeAsyncClient(
            transport=transport,
            follow_redirects=False,
            allow_cross_host_redirects=allow_cross_host_redirects,
            timeout=clamped_timeout,
            headers={
                "User-Agent": "TechMystScanner/1.0 (+https://techmyst.netlify.app/terms; abuse: pratikrathore200@gmail.com)"
            },
        )

    def get_sync_client(self, timeout: float = 10.0) -> httpx.Client:
        """Get a sync httpx client equipped with the SSRF-safe backend."""
        clamped_timeout = httpx.Timeout(
            connect=min(5.0, timeout),
            read=min(10.0, timeout),
            write=min(5.0, timeout),
            pool=min(5.0, timeout),
        )
        transport = httpx.HTTPTransport()
        transport._pool = httpcore.ConnectionPool(
            network_backend=SafeSyncNetworkBackend()
        )
        return httpx.Client(
            transport=transport,
            follow_redirects=False,
            max_redirects=MAX_REDIRECTS,
            timeout=clamped_timeout,
            headers={"User-Agent": "TechMystScanner/1.0 (+https://techmyst.netlify.app/terms)"},
        )

    async def safe_fetch(
        self,
        url: str,
        method: str = "GET",
        timeout: float = 10.0,
        headers: Optional[Dict[str, str]] = None,
        allow_cross_host_redirects: bool = True,
    ) -> httpx.Response:
        """Execute a single SSRF-safe HTTP request using SafeAsyncClient."""
        validated_url = self.validate_target_url(url)
        async with self.get_async_client(
            timeout=timeout,
            allow_cross_host_redirects=allow_cross_host_redirects,
        ) as client:
            return await client.request(method=method, url=validated_url, headers=headers)

    async def run(self, target: str) -> Dict[str, Any]:
        """Runs the scanner logic. Must be overridden by subclasses."""
        raise NotImplementedError("Scanners must implement the 'run' method.")
