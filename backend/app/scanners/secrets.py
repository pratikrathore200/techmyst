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

    async def scan_script_content(self, client: httpx.AsyncClient, script_url: str) -> List[Dict[str, Any]]:
        """Downloads a script and checks it against credential patterns."""
        findings = []
        try:
            response = await client.get(script_url, timeout=8.0)
            if response.status_code != 200:
                return []
                
            content = response.text
            
            # Scan for secret patterns
            for name, pattern in SECRET_RULES.items():
                matches = re.finditer(pattern, content)
                for match in matches:
                    # Find snippet around the match
                    start = max(0, match.start() - 30)
                    end = min(len(content), match.end() + 30)
                    snippet = content[start:end].replace("\n", " ").strip()
                    
                    # Redact part of the secret in the output for security
                    matched_value = match.group(0)
                    if len(matched_value) > 8:
                        redacted = matched_value[:4] + "..." + matched_value[-4:]
                    else:
                        redacted = "..."
                        
                    # Reconstruct redacted snippet
                    snippet = snippet.replace(matched_value, redacted)
                    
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
            async with self.get_async_client() as client:
                # 1. Fetch main page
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
                
                # 3. Resolve script URLs and filter them
                resolved_scripts = []
                for src in script_urls:
                    abs_url = urllib.parse.urljoin(validated_url, src)
                    if self.should_scan_script(abs_url):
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
