import httpx
import asyncio
import logging
import random
import string
import urllib.parse
from collections import Counter
from typing import Dict, Any, List
from .base import BaseScanner

logger = logging.getLogger("techmyst.scanner.fuzzer")

PATHS_TO_FUZZ = [
    # Configs and sensitive files
    ".git/config", ".env", "wp-config.php", "config.json", "config.php",
    "docker-compose.yml", "Dockerfile", "package.json", "composer.json",
    # Backups
    "backup.sql", "db.sql", "database.sql", "db.sqlite", "backup.zip", "backup.tar.gz",
    # Administration
    "wp-admin/", "admin/", "administrator/", "dashboard/", "controlpanel/",
    "cpanel/", "webmin/", "plesk/",
    # Endpoints & APIs
    "api/", "api/v1/", "api/v2/", "v1/", "v2/", "graphql", "swagger/", 
    "swagger-ui.html", "api-docs", "api/docs", "actuator/health", "health", "metrics",
    # Authentication
    "login/", "signin/", "register/", "signup/", "auth/",
    # Info disclosure
    "phpinfo.php", "info.php", "server-status", ".htaccess", "web.config",
    # General files
    "robots.txt", "sitemap.xml", "test/", "temp/", "tmp/", "dev/", "old/"
]

# How close a response length has to be to a wildcard baseline (as a
# fraction of the baseline length) to be considered "the same generic page".
# Dynamic sites embed timestamps/CSRF tokens/session data, so an exact
# byte-for-byte match is unreliable -- a tolerance band is required.
WILDCARD_LENGTH_TOLERANCE = 0.15

# How many random probe paths to send before deciding whether (and how)
# this target serves wildcard responses. Some sites respond inconsistently
# to different single-segment random paths (e.g. treating some as valid
# routes and others as real 404s), so a single sample is not reliable.
WILDCARD_PROBE_COUNT = 4

# Strict safety limits for directory fuzzing
MAX_WORDLIST_PATHS = 200
MAX_TOTAL_REQUESTS = 200
MAX_CONCURRENCY = 3
REQUEST_DELAY_SECONDS = 0.25


class FuzzerScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="Directory/Path Fuzzer", slug="directory-fuzzer")

    async def detect_wildcard_404(self, client: httpx.AsyncClient, base_url: str) -> Dict[str, Any]:
        """
        Sends several requests to random directory-style paths (matching the
        shape of real entries in PATHS_TO_FUZZ, i.e. a trailing slash and no
        file extension) to detect whether the target returns generic "not
        found" responses that aren't real 404s.
        """
        samples = []
        probes_sent = 0
        for idx in range(WILDCARD_PROBE_COUNT):
            if idx > 0:
                await asyncio.sleep(REQUEST_DELAY_SECONDS)
            random_path = "".join(random.choices(string.ascii_lowercase + string.digits, k=16)) + "/"
            test_url = urllib.parse.urljoin(base_url, random_path)
            probes_sent += 1
            try:
                response = await client.get(test_url, timeout=5.0)
                samples.append((response.status_code, len(response.text)))
            except Exception as e:
                logger.error(f"Error during wildcard 404 detection: {e}")

        if not samples:
            return {"is_wildcard": False, "length": 0, "status_code": 404, "probes_sent": probes_sent}

        status_counts = Counter(s for s, _ in samples)
        dominant_status, dominant_count = status_counts.most_common(1)[0]

        if dominant_status == 404 or dominant_count < (len(samples) / 2):
            return {"is_wildcard": False, "length": 0, "status_code": 404, "probes_sent": probes_sent}

        lengths = [length for status, length in samples if status == dominant_status]
        baseline_length = sum(lengths) // len(lengths)

        return {
            "is_wildcard": True,
            "length": baseline_length,
            "status_code": dominant_status,
            "probes_sent": probes_sent,
        }

    def _matches_wildcard(self, status_code: int, length: int, wildcard_info: Dict[str, Any]) -> bool:
        """
        Returns True if a response looks like the generic "not found" page
        detected during wildcard probing, using a length tolerance instead
        of an exact match (dynamic pages rarely return byte-identical
        responses across requests).
        """
        if not wildcard_info["is_wildcard"]:
            return False
        if status_code != wildcard_info["status_code"]:
            return False

        baseline = wildcard_info["length"]
        if baseline == 0:
            return length == 0

        diff_ratio = abs(length - baseline) / baseline
        return diff_ratio <= WILDCARD_LENGTH_TOLERANCE

    async def check_path(
        self, 
        client: httpx.AsyncClient, 
        base_url: str, 
        path: str, 
        semaphore: asyncio.Semaphore,
        wildcard_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Checks a single path using the rate-limiting semaphore.
        """
        url = urllib.parse.urljoin(base_url, path)
        async with semaphore:
            await asyncio.sleep(REQUEST_DELAY_SECONDS)
            try:
                response = await client.get(url, timeout=5.0)
                response_length = len(response.text)

                # Filter out anything that looks like the generic wildcard
                # response for this target (soft-404 served with a 200/etc).
                if self._matches_wildcard(response.status_code, response_length, wildcard_info):
                    return {"path": path, "exists": False}

                # Treat 200, 201, 204, 301, 302, 401, 403 as interesting/existing
                interesting_codes = (200, 201, 204, 301, 302, 401, 403)
                if response.status_code in interesting_codes:
                    return {
                        "path": path,
                        "url": str(response.url),
                        "status_code": response.status_code,
                        "length": response_length,
                        "content_type": response.headers.get("Content-Type", "unknown"),
                        "exists": True
                    }
            except Exception as e:
                # Silently ignore connection issues for single paths
                pass
            return {"path": path, "exists": False}

    async def run(self, target: str) -> Dict[str, Any]:
        """
        Runs the path fuzzer.
        """
        try:
            base_url = self.validate_target_url(target)
        except ValueError as e:
            return {
                "success": False,
                "error": str(e)
            }

        # Clean base_url to ensure it ends with a slash for proper relative joining
        if not base_url.endswith("/"):
            base_url += "/"

        # Create SSRF-safe httpx client (active tool: never follow cross-host redirects)
        async with self.get_async_client(allow_cross_host_redirects=False) as client:
            # 1. Detect wildcard 404s via random-path probing (counts toward 200-request cap)
            wildcard_info = await self.detect_wildcard_404(client, base_url)
            probes_sent = wildcard_info.get("probes_sent", WILDCARD_PROBE_COUNT)

            # 2. Enforce 200-path wordlist cap & 200 total request cap (including wildcard probes)
            wordlist = PATHS_TO_FUZZ[:MAX_WORDLIST_PATHS]
            remaining_budget = max(0, MAX_TOTAL_REQUESTS - probes_sent)
            paths_to_scan = wordlist[:remaining_budget]

            # 3. Setup concurrency control (max 3 concurrent requests, 250ms delay per request)
            semaphore = asyncio.Semaphore(MAX_CONCURRENCY)

            tasks = [
                self.check_path(client, base_url, path, semaphore, wildcard_info)
                for path in paths_to_scan
            ]

            results = await asyncio.gather(*tasks)
            
            discovered = [r for r in results if r.get("exists", False)]

            # 3. Cluster-based fallback filter: even when random-path probing
            #    didn't detect a clear wildcard signature, targets that serve
            #    the same generic page for most unknown paths will show up
            #    here as a large group of "found" results whose lengths are
            #    all within a small range of each other. Treat any length
            #    that a majority of 200-status findings share (within
            #    tolerance) as noise and drop it, since a real distinct page
            #    is unlikely to coincidentally match many other findings.
            status_200 = [r for r in discovered if r.get("status_code") == 200]
            if len(status_200) >= 4:
                lengths = sorted(r["length"] for r in status_200)
                median_length = lengths[len(lengths) // 2]
                if median_length > 0:
                    close_to_median = [
                        r for r in status_200
                        if abs(r["length"] - median_length) / median_length <= WILDCARD_LENGTH_TOLERANCE
                    ]
                    if len(close_to_median) >= max(4, len(status_200) * 0.6):
                        cluster_paths = {r["path"] for r in close_to_median}
                        discovered = [r for r in discovered if r["path"] not in cluster_paths]
                        wildcard_info = {
                            "is_wildcard": True,
                            "length": median_length,
                            "status_code": 200,
                        }

            # 4. Confidence flag for remaining 200-status findings: some
            #    targets (heavily client-side-routed SPAs like GitHub) serve
            #    several different generic-page templates for unknown paths,
            #    not just one, so steps 1-3 can't catch every false positive
            #    by content length alone. Rather than silently presenting
            #    these as confirmed findings, flag any 200-status result
            #    whose path isn't a specific filename (has no '.' and isn't
            #    a known-sensitive path) as lower confidence, so the report
            #    doesn't overstate certainty on targets like this.
            SPECIFIC_FILE_MARKERS = (".", "robots.txt", "sitemap.xml", ".git", ".env")
            for r in discovered:
                if r.get("status_code") == 200:
                    is_specific_file = any(marker in r["path"] for marker in SPECIFIC_FILE_MARKERS)
                    r["confidence"] = "high" if is_specific_file else "low"
                else:
                    # Non-200 codes (401, 403, redirects) are inherently
                    # more meaningful signals and don't need this caveat.
                    r["confidence"] = "high"

            # Sort by confidence first, then status code (200s first, then
            # redirects, then protected)
            discovered.sort(key=lambda x: (x["confidence"] != "high", x["status_code"] != 200, x["status_code"]))
            
            return {
                "success": True,
                "target": base_url,
                "wildcard_404_detected": wildcard_info["is_wildcard"],
                "note": (
                    "This target returns inconsistent responses for random/unknown "
                    "paths (common on client-side-routed SPAs), so some 200-status "
                    "findings below are marked confidence=low and may be false "
                    "positives from the site's generic app shell rather than real "
                    "endpoints. Findings with confidence=high (specific filenames, "
                    "or non-200 status codes like 401/403/redirects) are reliable."
                ) if any(r.get("confidence") == "low" for r in discovered) else None,
                "paths_scanned": len(paths_to_scan),
                "requests_sent": probes_sent + len(paths_to_scan),
                "paths_found_count": len(discovered),
                "findings": discovered
            }