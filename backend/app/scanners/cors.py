import httpx
from typing import Dict, Any, List
from .base import BaseScanner

class CORSScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="CORS Checker", slug="cors-checker")

    async def run(self, target: str) -> Dict[str, Any]:
        """
        Runs the CORS Checker scanner against the target URL.
        """
        try:
            validated_url = self.validate_target_url(target)
        except ValueError as e:
            return {
                "success": False,
                "error": str(e)
            }

        findings = []
        severity = "info"
        vulnerable = False

        # Custom helper to perform CORS requests
        async def test_cors_request(method: str, extra_headers: dict) -> Dict[str, str]:
            try:
                async with self.get_async_client(timeout=5.0) as client:
                    if method == "GET":
                        response = await client.get(validated_url, headers=extra_headers)
                    else: # OPTIONS preflight
                        response = await client.options(validated_url, headers=extra_headers)
                    
                    return {
                        "status_code": response.status_code,
                        "allow_origin": response.headers.get("Access-Control-Allow-Origin"),
                        "allow_credentials": response.headers.get("Access-Control-Allow-Credentials"),
                        "allow_methods": response.headers.get("Access-Control-Allow-Methods")
                    }
            except Exception as e:
                # Return empty response if connection fails
                return {}

        # 1. Test standard HTTP GET with arbitrary origin
        evil_origin = "http://evil-attacker.com"
        r1 = await test_cors_request("GET", {"Origin": evil_origin})
        
        if r1.get("allow_origin") == evil_origin:
            cred = r1.get("allow_credentials", "").lower() == "true"
            if cred:
                vulnerable = True
                severity = "high"
                findings.append({
                    "check": "Reflected Origin with Credentials",
                    "description": "The server reflects the Origin header back in Access-Control-Allow-Origin and has Access-Control-Allow-Credentials set to true. This allows any arbitrary site to read sensitive user session data via client-side scripts.",
                    "severity": "high",
                    "technical_details": f"Origin sent: {evil_origin} | Access-Control-Allow-Origin: {r1.get('allow_origin')} | Access-Control-Allow-Credentials: true"
                })
            else:
                findings.append({
                    "check": "Reflected Origin without Credentials",
                    "description": "The server reflects the Origin header, but does not enable credentials. While less severe, this still allows public exposure of resources that should be restricted.",
                    "severity": "low",
                    "technical_details": f"Origin sent: {evil_origin} | Access-Control-Allow-Origin: {r1.get('allow_origin')}"
                })

        # 2. Test Null Origin
        r2 = await test_cors_request("GET", {"Origin": "null"})
        if r2.get("allow_origin") == "null":
            cred = r2.get("allow_credentials", "").lower() == "true"
            if cred:
                vulnerable = True
                severity = "high" if severity != "high" else severity
                findings.append({
                    "check": "Null Origin with Credentials",
                    "description": "The server allows the 'null' origin with credentials enabled. This is insecure as local HTML files, sandboxed frames, or PDF document rendering engines can send requests with 'null' origin.",
                    "severity": "high",
                    "technical_details": "Origin sent: null | Access-Control-Allow-Origin: null | Access-Control-Allow-Credentials: true"
                })
            else:
                findings.append({
                    "check": "Null Origin allowed",
                    "description": "The server allows the 'null' origin, but without credentials. This is a minor configuration issue.",
                    "severity": "info",
                    "technical_details": "Origin sent: null | Access-Control-Allow-Origin: null"
                })

        # 3. Test Preflight CORS (OPTIONS)
        r3 = await test_cors_request("OPTIONS", {
            "Origin": evil_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-Custom-Header"
        })
        if r3.get("allow_origin") == evil_origin:
            findings.append({
                "check": "Preflight Origin Reflection",
                "description": "The server reflects the Origin header in response to preflight OPTIONS requests.",
                "severity": "info",
                "technical_details": f"Origin sent: {evil_origin} | Access-Control-Allow-Origin: {r3.get('allow_origin')}"
            })

        # 4. Check for Wildcard with Credentials
        # Note: If Access-Control-Allow-Origin is '*', the browser will refuse the connection if Credentials is true,
        # but the server is still misconfigured.
        r4 = await test_cors_request("GET", {}) # Standard request
        if r4.get("allow_origin") == "*":
            cred = r4.get("allow_credentials", "").lower() == "true"
            if cred:
                vulnerable = True
                severity = "medium" if severity == "info" or severity == "low" else severity
                findings.append({
                    "check": "Wildcard Origin with Credentials",
                    "description": "The server returns Access-Control-Allow-Origin: * and enables credentials. Modern browsers block requests with this configuration, but it indicates a server-side misconfiguration.",
                    "severity": "medium",
                    "technical_details": "Access-Control-Allow-Origin: * | Access-Control-Allow-Credentials: true"
                })

        if not findings:
            findings.append({
                "check": "CORS Check Pass",
                "description": "No insecure CORS headers or reflections were found. The target is properly configured or does not use CORS.",
                "severity": "secure",
                "technical_details": "Checked for origin reflection, null origin, and wildcard credentials."
            })

        return {
            "success": True,
            "target": validated_url,
            "vulnerable": vulnerable,
            "severity": severity,
            "findings": findings
        }
