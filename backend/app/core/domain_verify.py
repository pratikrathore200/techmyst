import re
import urllib.parse
import httpx

from ..scanners.base import BaseScanner, safe_resolve

_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_domain_input(raw_domain: str) -> str:
    """Parse and validate a public domain name for ownership verification."""
    cleaned = raw_domain.strip().lower()
    if "://" in cleaned:
        cleaned = urllib.parse.urlparse(cleaned).hostname or ""
    else:
        cleaned = cleaned.split("/")[0].split(":")[0]
    cleaned = cleaned.rstrip(".")

    if not cleaned or len(cleaned) > 253 or "." not in cleaned:
        raise ValueError("Please provide a valid domain name (e.g. example.com).")

    labels = cleaned.split(".")
    if any(not _DOMAIN_LABEL_RE.match(lbl) for lbl in labels):
        raise ValueError("Domain contains invalid hostname characters.")

    # Ensure domain resolves to safe public IPs only (prevents internal probing)
    safe_resolve(cleaned)
    return cleaned


async def verify_dns_txt(domain: str, expected_token: str) -> bool:
    """Check DNS TXT records via public DNS-over-HTTPS using the SSRF-safe client."""
    query_names = [domain, f"_techmyst-verify.{domain}"]
    endpoints = [
        ("https://cloudflare-dns.com/dns-query", {"Accept": "application/dns-json"}),
        ("https://dns.google/resolve", {}),
    ]

    scanner = BaseScanner("Domain Verifier", "domain-verify")
    async with scanner.get_async_client(timeout=8.0, allow_cross_host_redirects=False) as client:
        for qname in query_names:
            for endpoint, headers in endpoints:
                try:
                    res = await client.get(endpoint, params={"name": qname, "type": "TXT"}, headers=headers)
                    if res.status_code != 200:
                        continue
                    data = res.json()
                    for ans in data.get("Answer", []) or []:
                        raw_val = str(ans.get("data", "")).strip('"').replace('" "', "")
                        if expected_token in raw_val:
                            return True
                except Exception:
                    continue
    return False


async def verify_well_known_file(domain: str, expected_token: str) -> bool:
    """Check /.well-known/techmyst-verify.txt via SSRF-safe BaseScanner fetch (no cross-host redirects)."""
    scanner = BaseScanner("Domain Verifier", "domain-verify")
    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}/.well-known/techmyst-verify.txt"
        try:
            response = await scanner.safe_fetch(
                url,
                method="GET",
                timeout=8.0,
                allow_cross_host_redirects=False,
            )
            if response.status_code == 200 and expected_token in response.text:
                return True
        except Exception:
            continue
    return False
