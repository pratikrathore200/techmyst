import asyncio
import httpx
import re
import urllib.parse
import logging
from html.parser import HTMLParser
from typing import Dict, Any, List, Set
from .base import BaseScanner

logger = logging.getLogger("techmyst.scanner.secrets")

# Built-in parser for extraction
class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts: List[str] = []

    def handle_starttag(self, tag: str, attrs: list):
        if tag == "script":
            attrs_dict = dict(attrs)
            src = attrs_dict.get("src")
            if src:
                self.scripts.append(src)

SECRET_RULES = {
    "AWS Access Key": r"\b(AKIA[0-9A-Z]{16})\b",
    "Google API Key": r"\b(AIzaSy[A-Za-z0-9_\-]{35})\b",
    "Firebase API Key": r"\b(AIzaSy[A-Za-z0-9_\-]{35})\b",
    "Stripe Secret Key": r"\b(sk_live_[0-9a-zA-Z]{24})\b",
    "Stripe Publishable Key": r"\b(pk_live_[0-9a-zA-Z]{24})\b",
    "Slack Webhook": r"(https://hooks\.slack\.com/services/T[A-Z0-9_]{8}/B[A-Z0-9_]{8}/[A-Za-z0-9_]{24})",
    "GitHub PAT": r"\b(ghp_[a-zA-Z0-9]{36})\b",
    "Mapbox API Key": r"\b(pk\.eyJ1Ijo[a-zA-Z0-9\-\._]+\.[a-zA-Z0-9\-\._]+)\b",
    "JWT Token": r"\b(eyJhbGciOi[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+)\b",
    "Generic Assignment": r"(?i)\b(secret|token|password|api_key|apikey|private_key)\s*[:=]\s*['\"]([A-Za-z0-9_\-\.\!\@\#\$\%\^\&\*\(\)]{8,40})['\"]"
}

class SecretsScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="JS Secrets Scanner", slug="js-secrets-scanner")

    def should_scan_script(self, src: str) -> bool:
        """Filters out external scripts that we don't need to scan."""
        ignored_domains = [
            "google-analytics.com", "googletagmanager.com", "recaptcha.net",
            "cloudflare.com", "facebook.net", "twitter.com", "doubleclick.net",
            "browser-update.org", "sentry.io", "hotjar.com", "stripe.com"
        ]
        parsed = urllib.parse.urlparse(src)
        host = parsed.hostname
        if host:
            for domain in ignored_domains:
                if domain in host:
                    return False
        return True

    @staticmethod
    def _mask_secret(secret_value: str) -> str:
        """Mask a secret keeping at most the first 4 characters."""
        if len(secret_value) > 4:
            return secret_value[:4] + "****"
        return "****"

    @classmethod
    def _build_redacted_content(cls, content: str) -> tuple[str, list[tuple[int, int, str]]]:
        """Find all secret matches and mask every secret span across the full content."""
        raw_matches: list[tuple[int, int, str, int, int]] = []
        for name, pattern in SECRET_RULES.items():
            for m in re.finditer(pattern, content):
                grp = m.lastindex if m.lastindex else 0
                raw_matches.append((m.start(), m.end(), name, m.start(grp), m.end(grp)))

        # Collect non-overlapping secret value spans to mask in the full text
        secret_spans = sorted({(s, e) for _, _, _, s, e in raw_matches})
        merged: list[tuple[int, int]] = []
        for s, e in secret_spans:
            if merged and s <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], e))
            else:
                merged.append((s, e))

        # Rebuild content once with all secrets masked and track index mapping
        parts: list[str] = []
        index_map: list[int] = [0] * (len(content) + 1)
        cursor = 0
        out_len = 0
        for s, e in merged:
            plain = content[cursor:s]
            parts.append(plain)
            for i in range(cursor, s + 1):
                index_map[i] = out_len + (i - cursor)
            out_len += len(plain)

            masked = cls._mask_secret(content[s:e])
            parts.append(masked)
            for i in range(s + 1, e + 1):
                index_map[i] = out_len + min(4, i - s)
            out_len += len(masked)
            cursor = e

        tail = content[cursor:]
        parts.append(tail)
        for i in range(cursor, len(content) + 1):
            index_map[i] = out_len + (i - cursor)

        redacted_content = "".join(parts)
        mapped_findings = [
            (index_map[ms], index_map[me], name)
            for ms, me, name, _, _ in raw_matches
        ]
        return redacted_content, mapped_findings

    async def scan_script_content(self, client: httpx.AsyncClient, script_url: str) -> List[Dict[str, Any]]:
        """Downloads a script and checks it against credential patterns."""
        findings = []
        try:
            response = await client.get(script_url, timeout=8.0)
            if response.status_code != 200:
                return []

            content = response.text
            redacted_content, mapped_findings = self._build_redacted_content(content)

            for r_start, r_end, name in mapped_findings:
                start = max(0, r_start - 30)
                end = min(len(redacted_content), r_end + 30)
                snippet = redacted_content[start:end].replace("\n", " ").strip()

                findings.append({
                    "type": name,
                    "snippet": f"...{snippet}...",
                    "script_source": script_url
                })
        except Exception as e:
            logger.error(f"Error scanning script {script_url}: {e}")
            
        return findings

    async def run(self, target: str) -> Dict[str, Any]:
        """
        Runs the JS Secrets Scanner.
        """
        try:
            validated_url = self.validate_target_url(target)
        except ValueError as e:
            return {
                "success": False,
                "error": str(e)
            }

        try:
            target_host = (urllib.parse.urlparse(validated_url).hostname or "").lower()
            async with self.get_async_client(allow_cross_host_redirects=False) as client:
                # 1. Fetch main page (active scan: never follow cross-host redirects)
                response = await client.get(validated_url)
                if response.status_code != 200:
                    return {
                        "success": False,
                        "error": f"Failed to retrieve target page (Status: {response.status_code})"
                    }
                    
                # 2. Parse script tags
                parser = ScriptParser()
                parser.feed(response.text)
                script_urls = parser.scripts
                
                # 3. Resolve script URLs and restrict active scans to the target host
                resolved_scripts = []
                for src in script_urls:
                    abs_url = urllib.parse.urljoin(validated_url, src)
                    script_host = (urllib.parse.urlparse(abs_url).hostname or "").lower()
                    if script_host == target_host and self.should_scan_script(abs_url):
                        resolved_scripts.append(abs_url)
                        
                # Remove duplicates
                resolved_scripts = list(set(resolved_scripts))
                
                # 4. Scan scripts in parallel
                all_findings = []
                tasks = [
                    self.scan_script_content(client, s_url)
                    for s_url in resolved_scripts[:10] # limit to top 10 scripts to keep it fast
                ]
                
                results = await asyncio.gather(*tasks)
                for r in results:
                    all_findings.extend(r)
                    
                return {
                    "success": True,
                    "target": validated_url,
                    "scripts_found_count": len(script_urls),
                    "scripts_scanned_count": len(resolved_scripts[:10]),
                    "findings_count": len(all_findings),
                    "findings": all_findings
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to complete scan: {str(e)}"
            }
