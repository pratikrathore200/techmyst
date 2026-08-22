import logging
import asyncio
from typing import Dict, Any, Optional
from ..core.database import db

from .headers import HeadersScanner
from .subdomain import SubdomainScanner
from .fuzzer import FuzzerScanner
from .secrets import SecretsScanner
from .cors import CORSScanner

logger = logging.getLogger("techmyst.scanner.manager")

# Registry of active native scanners
SCANNERS = {
    "headers-checker": HeadersScanner(),
    "subdomain-enumerator": SubdomainScanner(),
    "directory-fuzzer": FuzzerScanner(),
    "js-secrets-scanner": SecretsScanner(),
    "cors-checker": CORSScanner(),
}

async def run_scan_background(scan_id: str, tool_slug: str, target: str):
    """
    Executes a scan task asynchronously in a background job and updates the DB.
    """
    logger.info(f"Starting background scan {scan_id} for tool '{tool_slug}' on target: {target}")
    db.update_scan(scan_id, status="running")
    
    scanner = SCANNERS.get(tool_slug)
    if not scanner:
        error_msg = f"Scanner for '{tool_slug}' not found in registry."
        logger.error(error_msg)
        db.update_scan(scan_id, status="failed", result={"success": False, "error": error_msg})
        return

    try:
        # Execute the scan with a timeout to prevent hanging forever
        # Subdomain enum or fuzzing might take slightly longer, let's set a 120s timeout limit.
        result = await asyncio.wait_for(scanner.run(target), timeout=120.0)
        
        if result.get("success", False):
            db.update_scan(scan_id, status="completed", result=result)
            logger.info(f"Scan {scan_id} completed successfully.")
        else:
            db.update_scan(scan_id, status="failed", result=result)
            logger.warning(f"Scan {scan_id} finished with scanning failure: {result.get('error')}")
            
    except asyncio.TimeoutError:
        error_result = {"success": False, "error": "Scan execution timed out."}
        db.update_scan(scan_id, status="failed", result=error_result)
        logger.error(f"Scan {scan_id} timed out.")
    except Exception as e:
        error_result = {"success": False, "error": f"Internal scan execution error: {str(e)}"}
        db.update_scan(scan_id, status="failed", result=error_result)
        logger.error(f"Scan {scan_id} encountered exception: {e}", exc_info=True)
