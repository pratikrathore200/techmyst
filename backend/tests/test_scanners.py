import pytest
from app.scanners.base import safe_resolve, is_safe_ip
from app.scanners.headers import HeadersScanner
from app.scanners.cors import CORSScanner

def test_is_safe_ip():
    # Private IPs should be unsafe
    assert not is_safe_ip("127.0.0.1")
    assert not is_safe_ip("10.0.0.1")
    assert not is_safe_ip("192.168.1.1")
    assert not is_safe_ip("169.254.169.254")
    assert not is_safe_ip("::1")
    
    # Public IPs should be safe
    assert is_safe_ip("8.8.8.8")
    assert is_safe_ip("104.244.42.1") # Twitter IP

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
