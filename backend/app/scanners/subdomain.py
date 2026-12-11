import httpx
import logging
import asyncio
import re
from typing import Dict, Any, List, Set
from .base import BaseScanner

logger = logging.getLogger("techmyst.scanner.subdomain")

_HOSTNAME_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_subdomain(raw_name: str, root_domain: str) -> str | None:
    """Validate and normalize a candidate subdomain against root_domain.

    Accepts only the exact root_domain or hostnames ending with '.' + root_domain,
    containing valid hostname characters only.
    """
    name = raw_name.strip().lower().rstrip(".")
    if name.startswith("*."):
        name = name[2:]
    if not name or len(name) > 253:
        return None
    if name != root_domain and not name.endswith(f".{root_domain}"):
        return None
    labels = name.split(".")
    if any(not _HOSTNAME_LABEL_RE.match(label) for label in labels):
        return None
    return name


class SubdomainScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="Subdomain Enumerator", slug="subdomain-enumerator")

    async def fetch_crt_sh(self, domain: str) -> List[str]:
        """
        Fetches subdomains from crt.sh with exponential backoff retries.
        """
        url = f"https://crt.sh/?q=%.{domain}&output=json"
        
        # Exponential backoff parameters
        max_retries = 3
        backoff_factor = 2.0
        initial_delay = 1.5
        
        for attempt in range(max_retries):
            try:
                # Use standard client from BaseScanner (SSRF-protected, although crt.sh is an API)
                async with self.get_async_client(timeout=15.0) as client:
                    response = await client.get(url)
                    if response.status_code == 200:
                        data = response.json()
                        subdomains = set()
                        for entry in data:
                            name_value = entry.get("name_value", "")
                            # name_value can contain multiple domains separated by newlines
                            for name in name_value.split("\n"):
                                normalized = normalize_subdomain(name, domain)
                                if normalized:
                                    subdomains.add(normalized)
                        return list(subdomains)
                    else:
                        logger.warning(f"crt.sh returned status {response.status_code} on attempt {attempt+1}")
            except Exception as e:
                logger.error(f"crt.sh error on attempt {attempt+1}: {e}")
            
            if attempt < max_retries - 1:
                delay = initial_delay * (backoff_factor ** attempt)
                logger.info(f"Retrying crt.sh in {delay:.2f} seconds...")
                await asyncio.sleep(delay)
                
        raise Exception("crt.sh request failed or timed out after multiple retries")

    async def fetch_hacker_target(self, domain: str) -> List[str]:
        """
        Fetches subdomains from HackerTarget's free hostsearch API.
        """
        url = f"https://api.hackertarget.com/hostsearch/?q={domain}"
        
        try:
            async with self.get_async_client(timeout=10.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    text = response.text
                    # Check for HackerTarget rate limit or error strings
                    if "error" in text.lower() or "api limit" in text.lower():
                        raise Exception(f"HackerTarget API limit reached or returned error: {text.strip()}")
                        
                    subdomains = set()
                    for line in text.split("\n"):
                        parts = line.split(",")
                        if len(parts) >= 1:
                            normalized = normalize_subdomain(parts[0], domain)
                            if normalized:
                                subdomains.add(normalized)
                    return list(subdomains)
                else:
                    raise Exception(f"HackerTarget API returned status {response.status_code}")
        except Exception as e:
            logger.error(f"HackerTarget error: {e}")
            raise e

    async def run(self, target: str) -> Dict[str, Any]:
        """
        Runs the subdomain enumeration scanner.
        """
        try:
            domain = self.validate_target_domain(target)
        except ValueError as e:
            return {
                "success": False,
                "error": str(e)
            }

        subdomains_set: Set[str] = set()
        errors = []

        # 1. Attempt crt.sh
        crt_sh_success = False
        try:
            crt_sh_subs = await self.fetch_crt_sh(domain)
            subdomains_set.update(crt_sh_subs)
            crt_sh_success = True
            logger.info(f"crt.sh fetched {len(crt_sh_subs)} subdomains for {domain}")
        except Exception as e:
            errors.append(f"crt.sh failed: {str(e)}")
            logger.error(f"crt.sh failed: {e}")

        # 2. Attempt HackerTarget as fallback or supplemental source
        hacker_target_success = False
        try:
            ht_subs = await self.fetch_hacker_target(domain)
            subdomains_set.update(ht_subs)
            hacker_target_success = True
            logger.info(f"HackerTarget fetched {len(ht_subs)} subdomains for {domain}")
        except Exception as e:
            errors.append(f"HackerTarget failed: {str(e)}")
            logger.error(f"HackerTarget failed: {e}")

        # If both sources failed, propagate error
        if not crt_sh_success and not hacker_target_success:
            return {
                "success": False,
                "error": f"Failed to retrieve subdomains from all sources. Errors: {'; '.join(errors)}"
            }

        sorted_subdomains = sorted(list(subdomains_set))
        return {
            "success": True,
            "target": domain,
            "count": len(sorted_subdomains),
            "subdomains": sorted_subdomains,
            "sources_used": {
                "crt_sh": crt_sh_success,
                "hacker_target": hacker_target_success
            }
        }
