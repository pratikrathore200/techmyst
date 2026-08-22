from typing import Dict, Any
from .base import BaseScanner
import httpx

class HeadersScanner(BaseScanner):
    def __init__(self):
        super().__init__(name="Headers Checker", slug="headers-checker")

    async def run(self, target: str) -> Dict[str, Any]:
        """
        Runs the Headers Checker scanner against the target URL.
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
                response = await client.get(validated_url)
                headers = response.headers
        except httpx.RequestError as e:
            return {
                "success": False,
                "error": f"Failed to connect to target: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"An unexpected error occurred: {str(e)}"
            }

        # Analyze headers
        findings = {}
        score = 100

        # 1. Content-Security-Policy
        csp = headers.get("Content-Security-Policy")
        if csp:
            findings["Content-Security-Policy"] = {
                "present": True,
                "value": csp,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "Content-Security-Policy header is present."
            }
        else:
            score -= 25
            findings["Content-Security-Policy"] = {
                "present": False,
                "value": None,
                "status": "unsafe",
                "score_impact": -25,
                "recommendation": "Content-Security-Policy (CSP) is missing. CSP helps prevent Cross-Site Scripting (XSS) and code injection attacks."
            }

        # 2. Strict-Transport-Security (HSTS)
        hsts = headers.get("Strict-Transport-Security")
        if hsts:
            findings["Strict-Transport-Security"] = {
                "present": True,
                "value": hsts,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "Strict-Transport-Security header is present."
            }
        else:
            score -= 20
            findings["Strict-Transport-Security"] = {
                "present": False,
                "value": None,
                "status": "warning",
                "score_impact": -20,
                "recommendation": "Strict-Transport-Security (HSTS) is missing. HSTS enforces connections over HTTPS, preventing SSL stripping attacks."
            }

        # 3. X-Frame-Options
        xfo = headers.get("X-Frame-Options")
        if xfo:
            findings["X-Frame-Options"] = {
                "present": True,
                "value": xfo,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "X-Frame-Options header is present."
            }
        elif csp and ("frame-ancestors" in csp.lower()):
            findings["X-Frame-Options"] = {
                "present": False,
                "value": None,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "X-Frame-Options is missing, but CSP 'frame-ancestors' directive is present, which overrides it."
            }
        else:
            score -= 15
            findings["X-Frame-Options"] = {
                "present": False,
                "value": None,
                "status": "unsafe",
                "score_impact": -15,
                "recommendation": "X-Frame-Options header is missing. Without this, your site can be embedded in iFrames, making it vulnerable to Clickjacking."
            }

        # 4. X-Content-Type-Options
        xcto = headers.get("X-Content-Type-Options")
        if xcto and xcto.lower() == "nosniff":
            findings["X-Content-Type-Options"] = {
                "present": True,
                "value": xcto,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "X-Content-Type-Options is set to 'nosniff'."
            }
        else:
            score -= 15
            findings["X-Content-Type-Options"] = {
                "present": False,
                "value": xcto,
                "status": "unsafe",
                "score_impact": -15,
                "recommendation": "X-Content-Type-Options is missing or incorrect. It should be set to 'nosniff' to prevent MIME-type sniffing vulnerabilities."
            }

        # 5. Referrer-Policy
        rp = headers.get("Referrer-Policy")
        if rp:
            findings["Referrer-Policy"] = {
                "present": True,
                "value": rp,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "Referrer-Policy header is present."
            }
        else:
            score -= 10
            findings["Referrer-Policy"] = {
                "present": False,
                "value": None,
                "status": "warning",
                "score_impact": -10,
                "recommendation": "Referrer-Policy header is missing. It controls how much referrer information is sent with requests."
            }

        # 6. Permissions-Policy
        pp = headers.get("Permissions-Policy") or headers.get("Feature-Policy")
        if pp:
            findings["Permissions-Policy"] = {
                "present": True,
                "value": pp,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "Permissions-Policy header is present."
            }
        else:
            score -= 10
            findings["Permissions-Policy"] = {
                "present": False,
                "value": None,
                "status": "warning",
                "score_impact": -10,
                "recommendation": "Permissions-Policy header is missing. It restricts browser features like camera, microphone, or geolocation."
            }

        # Information Disclosure Headers (Server, X-Powered-By, etc.)
        info_headers = []
        for inf_h in ["Server", "X-Powered-By", "X-AspNet-Version", "X-Runtime"]:
            val = headers.get(inf_h)
            if val:
                info_headers.append(f"{inf_h}: {val}")
        
        if info_headers:
            score -= 5
            findings["Information-Disclosure"] = {
                "present": True,
                "value": ", ".join(info_headers),
                "status": "warning",
                "score_impact": -5,
                "recommendation": "Server signature headers (e.g. Server, X-Powered-By) are exposed. Disclosing specific server software and versions helps attackers find targeted exploits."
            }
        else:
            findings["Information-Disclosure"] = {
                "present": False,
                "value": None,
                "status": "secure",
                "score_impact": 0,
                "recommendation": "No server signature or version exposure headers were found."
            }

        # Ensure score is within 0-100
        score = max(0, min(100, score))

        # Calculate Grade
        if score >= 90:
            grade = "A"
            if score >= 95:
                grade = "A+"
        elif score >= 80:
            grade = "B"
        elif score >= 70:
            grade = "C"
        elif score >= 60:
            grade = "D"
        else:
            grade = "F"

        return {
            "success": True,
            "target": validated_url,
            "score": score,
            "grade": grade,
            "findings": findings
        }
