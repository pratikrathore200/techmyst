import socket
import ipaddress
import urllib.parse
import asyncio
import httpx
import httpcore
import logging
from typing import Optional, List, Dict, Any

# Configure logger
logger = logging.getLogger("techmyst.scanner")
logging.basicConfig(level=logging.INFO)

# Strict blocklist for private, loopback, and cloud metadata IP ranges
BLOCKED_NETWORKS = [
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.168.0.0/16'),
    ipaddress.ip_network('0.0.0.0/8'),
    ipaddress.ip_network('169.254.169.254/32'), # Cloud metadata endpoint
    ipaddress.ip_network('fe80::/10'),           # IPv6 link-local
    ipaddress.ip_network('::1/128'),             # IPv6 loopback
    ipaddress.ip_network('::/128'),              # IPv6 unspecified
    ipaddress.ip_network('::ffff:0:0/96'),       # IPv4-mapped IPv6
]

def is_safe_ip(ip_str: str) -> bool:
    """Check if an IP address is outside the private/blocked ranges."""
    try:
        ip = ipaddress.ip_address(ip_str)
        # Handle IPv4-mapped IPv6 addresses by extracting the IPv4 portion
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        
        for network in BLOCKED_NETWORKS:
            if ip in network:
                return False
        return True
    except ValueError:
        return False

def safe_resolve(host: str) -> str:
    """
    Resolve host to an IP address, validating that it is safe.
    Returns the resolved IP if safe, otherwise raises ValueError.
    """
    # If host is already an IP, check it directly
    try:
        ipaddress.ip_address(host)
        if is_safe_ip(host):
            return host
        raise ValueError(f"Unsafe target IP: {host}")
    except ValueError:
        pass # Not a direct IP, resolve via DNS
        
    try:
        addr_info = socket.getaddrinfo(host, None)
        for family, socktype, proto, canonname, sockaddr in addr_info:
            ip = sockaddr[0]
            if is_safe_ip(ip):
                return ip
        raise ValueError(f"Target host '{host}' resolved only to blocked/unsafe IPs.")
    except socket.gaierror as e:
        raise ValueError(f"Failed to resolve host '{host}': {e}")
    except Exception as e:
        raise ValueError(f"Error resolving host '{host}': {e}")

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
        # Run the blocking DNS resolution in a thread to avoid blocking the
        # event loop (safe_resolve uses socket.getaddrinfo, which is a
        # blocking syscall and can behave unreliably on Windows if called
        # directly from within an async function).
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

class BaseScanner:
    """Base class for all security and developer tools scanners."""
    
    def __init__(self, name: str, slug: str):
        self.name = name
        self.slug = slug

    def validate_target_url(self, target: str) -> str:
        """
        Validates target URL format and resolves hostname to verify it is safe.
        Returns clean absolute URL.
        """
        parsed = urllib.parse.urlparse(target)
        # If schema is missing, default to https
        if not parsed.scheme:
            parsed = urllib.parse.urlparse(f"https://{target}")
            
        if parsed.scheme not in ('http', 'https'):
            raise ValueError(f"Invalid protocol: {parsed.scheme}. Only HTTP/HTTPS targets are allowed.")
            
        host = parsed.hostname
        if not host:
            raise ValueError("Target must contain a valid hostname or domain.")
            
        # Ensure host is safe (throws ValueError if unsafe/unresolvable)
        safe_resolve(host)
        
        # Return fully formatted URL
        port_part = f":{parsed.port}" if parsed.port else ""
        path_part = parsed.path if parsed.path else "/"
        query_part = f"?{parsed.query}" if parsed.query else ""
        return f"{parsed.scheme}://{host}{port_part}{path_part}{query_part}"

    def validate_target_domain(self, target: str) -> str:
        """
        Validates target is a plain domain/hostname (no paths, schemas).
        Returns clean hostname.
        """
        # Remove common prefixes/suffixes
        cleaned = target.strip().lower()
        if "://" in cleaned:
            cleaned = urllib.parse.urlparse(cleaned).hostname or ""
            
        if "/" in cleaned:
            cleaned = cleaned.split('/')[0]
            
        if ":" in cleaned:
            cleaned = cleaned.split(':')[0]
            
        if not cleaned:
            raise ValueError("Invalid target domain.")
            
        # Ensure resolved IP is safe
        safe_resolve(cleaned)
        return cleaned

    def get_async_client(self, timeout: float = 10.0) -> httpx.AsyncClient:
        """Get an async httpx client equipped with the SSRF-safe backend."""
        transport = httpx.AsyncHTTPTransport()
        # httpx's public constructor no longer accepts network_backend directly,
        # so we replace the internal httpcore pool with one built on our safe backend.
        transport._pool = httpcore.AsyncConnectionPool(
            network_backend=SafeAsyncNetworkBackend()
        )
        return httpx.AsyncClient(
            transport=transport,
            follow_redirects=True,
            timeout=timeout,
            headers={"User-Agent": "TechMystScanner/1.0 (+https://techmyst.com)"}
        )

    def get_sync_client(self, timeout: float = 10.0) -> httpx.Client:
        """Get a sync httpx client equipped with the SSRF-safe backend."""
        transport = httpx.HTTPTransport()
        transport._pool = httpcore.ConnectionPool(
            network_backend=SafeSyncNetworkBackend()
        )
        return httpx.Client(
            transport=transport,
            follow_redirects=True,
            timeout=timeout,
            headers={"User-Agent": "TechMystScanner/1.0 (+https://techmyst.com)"}
        )

    async def run(self, target: str) -> Dict[str, Any]:
        """Runs the scanner logic. Must be overridden by subclasses."""
        raise NotImplementedError("Scanners must implement the 'run' method.")