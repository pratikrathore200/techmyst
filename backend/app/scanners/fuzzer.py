import httpx
import asyncio
import logging
import random
import string
import urllib.parse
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

class FuzzerScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="Directory/Path Fuzzer", slug="directory-fuzzer")

    async def detect_wildcard_404(self, client: httpx.AsyncClient, base_url: str) -> Dict[str, Any]:
        """
        Sends requests to random paths to detect if the target returns false 200s (custom 404s).
        """
        random_path = "".join(random.choices(string.ascii_lowercase + string.digits, k=16)) + ".html"
        test_url = urllib.parse.urljoin(base_url, random_path)
        
        try:
            response = await client.get(test_url)
            # If the response is a 200, we have a wildcard 404
            if response.status_code == 200:
                return {
                    "is_wildcard": True,
                    "length": len(response.text),
                    "status_code": response.status_code
                }
        except Exception as e:
            logger.error(f"Error during wildcard 404 detection: {e}")
            
        return {
            "is_wildcard": False,
            "length": 0,
            "status_code": 404
        }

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
            try:
                # Use HEAD request first if possible, fallback to GET (or just use GET for safety since some servers block HEAD)
                response = await client.get(url, timeout=5.0)
                
                # Filter out if it matches wildcard 404 properties
                if wildcard_info["is_wildcard"]:
                    if response.status_code == wildcard_info["status_code"] and len(response.text) == wildcard_info["length"]:
                        return {"path": path, "exists": False}
                
                # Treat 200, 201, 204, 301, 302, 401, 403 as interesting/existing
                interesting_codes = (200, 201, 204, 301, 302, 401, 403)
                if response.status_code in interesting_codes:
                    return {
                        "path": path,
                        "url": str(response.url),
                        "status_code": response.status_code,
                        "length": len(response.text),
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

        # Create SSRF-safe httpx client
        async with self.get_async_client() as client:
            # 1. Detect wildcard 404s
            wildcard_info = await self.detect_wildcard_404(client, base_url)
            
            # 2. Setup concurrency control
            semaphore = asyncio.Semaphore(5) # max 5 concurrent requests
            
            tasks = [
                self.check_path(client, base_url, path, semaphore, wildcard_info)
                for path in PATHS_TO_FUZZ
            ]
            
            results = await asyncio.gather(*tasks)
            
            discovered = [r for r in results if r.get("exists", False)]
            
            # Sort by status code (200s first, then redirects, then protected)
            discovered.sort(key=lambda x: (x["status_code"] != 200, x["status_code"]))
            
            return {
                "success": True,
                "target": base_url,
                "wildcard_404_detected": wildcard_info["is_wildcard"],
                "paths_scanned": len(PATHS_TO_FUZZ),
                "paths_found_count": len(discovered),
                "findings": discovered
            }
