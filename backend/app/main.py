import os
import time
import uuid
import hmac
import hashlib
import ipaddress
import logging
import smtplib
import urllib.parse
from datetime import datetime, timezone
from email.message import EmailMessage
import httpx
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException, Request, Response, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv

from .core.database import db
from .core.auth import verify_bearer_token, is_auth_configured
from .core.domain_verify import (
    normalize_domain_input,
    verify_dns_txt,
    verify_well_known_file,
)
from .scanners.manager import run_scan_background

load_dotenv()

# Initialize Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("techmyst.api")

app = FastAPI(
    title="TechMyst API",
    description="Backend API for TechMyst developer and security tools platform.",
    version="1.0.0"
)

# CORS Configuration
# Accept credentials for user auth (Supabase JWTs)
_default_origins = [
    "http://localhost:5173",
    "https://techmyst.netlify.app",
    "https://techmyst.com",
]
_extra_origins = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
origins = list(dict.fromkeys(_default_origins + _extra_origins))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom In-Memory Rate Limiting for Scan and API endpoints (to prevent abuse)
# Key format: ip:endpoint -> [timestamps]
RATE_LIMIT_STORE: Dict[str, List[float]] = {}

def check_rate_limit(key: str, limit: int, window_seconds: int = 60):
    """
    Simple sliding window rate limiter.
    """
    now = time.time()
    if key not in RATE_LIMIT_STORE:
        RATE_LIMIT_STORE[key] = []
    
    # Remove expired timestamps
    RATE_LIMIT_STORE[key] = [t for t in RATE_LIMIT_STORE[key] if now - t < window_seconds]
    
    if len(RATE_LIMIT_STORE[key]) >= limit:
        return False
        
    RATE_LIMIT_STORE[key].append(now)
    return True

_INTERNAL_PROXY_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


def _is_internal_proxy_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return any(ip_obj in net for net in _INTERNAL_PROXY_NETS)


def get_real_client_ip(request: Request) -> str:
    """Extract the real client IP behind Railway's reverse proxy.

    Walks X-Forwarded-For from right to left so a client-supplied leftmost
    value cannot spoof the IP and bypass rate limits. Skips internal/private
    proxy hops (e.g. 10.x, 172.16.x, 192.168.x, 127.x, 100.64.x) to find the
    rightmost non-internal client IP, falling back to the rightmost valid IP.
    """
    xff = request.headers.get("x-forwarded-for")
    if xff:
        rightmost_valid = None
        for raw in reversed(xff.split(",")):
            candidate = raw.strip()
            if not candidate:
                continue
            try:
                ip_obj = ipaddress.ip_address(candidate)
            except ValueError:
                continue
            if rightmost_valid is None:
                rightmost_valid = candidate
            if not _is_internal_proxy_ip(ip_obj):
                return candidate
        if rightmost_valid is not None:
            return rightmost_valid

    x_real_ip = request.headers.get("x-real-ip")
    if x_real_ip:
        candidate = x_real_ip.strip()
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            pass

    return request.client.host if request.client else "unknown"


async def verify_turnstile_token(token: Optional[str], client_ip: str) -> None:
    """Verify Cloudflare Turnstile token when TURNSTILE_SECRET_KEY is configured."""
    secret = os.getenv("TURNSTILE_SECRET_KEY", "").strip()
    if not secret:
        return

    if not token or not token.strip():
        raise HTTPException(status_code=400, detail="CAPTCHA verification is required for anonymous scans.")

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": secret, "response": token.strip(), "remoteip": client_ip},
            )
            outcome = res.json() if res.status_code == 200 else {}
    except Exception as e:
        logger.error(f"Turnstile verification error: {e}")
        raise HTTPException(status_code=503, detail="CAPTCHA verification service unavailable.")

    if not outcome.get("success"):
        raise HTTPException(status_code=403, detail="CAPTCHA verification failed. Please try again.")


# --- API Models ---
class ScanRequest(BaseModel):
    target: str
    authorized_consent: bool = False
    turnstile_token: Optional[str] = None

class ContactRequest(BaseModel):
    name: str
    email: EmailStr
    subject: Optional[str] = None
    message: str

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]


class WaitlistRequest(BaseModel):
    email: EmailStr
    plan: str = "pro"


class DomainChallengeRequest(BaseModel):
    domain: str


class DomainVerifyRequest(BaseModel):
    domain: str
    method: str  # 'dns_txt' or 'http_file'


ACTIVE_TOOLS = {"js-secrets-scanner", "directory-fuzzer"}
PASSIVE_TOOLS = {"headers-checker", "subdomain-enumerator", "cors-checker"}

# --- Global Caches ---
NEWS_CACHE: Dict[str, Any] = {"data": [], "expires_at": 0}
OPENROUTER_MODELS_CACHE: Dict[str, Any] = {"models": [], "expires_at": 0}

# --- Background Task: Periodic Cleanup ---
@app.on_event("startup")
async def startup_event():
    # Run a quick purge of old SSRF callbacks on startup
    try:
        deleted = db.purge_old_callbacks()
        logger.info(f"Database: Cleaned up {deleted} expired SSRF callbacks on startup.")
    except Exception as e:
        logger.error(f"Startup: Error running initial callback cleanup: {e}")

# --- API Routes ---

def is_fuzzer_enabled() -> bool:
    """Feature flag controlling Directory/Path Fuzzer availability (default False)."""
    return os.getenv("ENABLE_FUZZER", "false").strip().lower() in ("1", "true", "yes", "on")


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "database": "supabase" if db.use_supabase else "sqlite",
        "auth_configured": is_auth_configured(),
        "fuzzer_enabled": is_fuzzer_enabled(),
        "turnstile_enabled": bool(os.getenv("TURNSTILE_SECRET_KEY", "").strip()),
    }


@app.get("/api/stats")
def get_platform_stats():
    try:
        stats = db.get_stats()
        return {"success": True, "stats": stats}
    except Exception as e:
        logger.error(f"API Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch platform stats")

# 1. Tools Directory Listing
@app.get("/api/tools")
def get_tools_list():
    try:
        tools = db.get_tools()
        fuzzer_on = is_fuzzer_enabled()
        for tool in tools:
            if tool.get("slug") == "directory-fuzzer":
                tool["enabled"] = fuzzer_on
                tool["coming_soon"] = not fuzzer_on
            else:
                tool["enabled"] = True
                tool["coming_soon"] = False
        return {"success": True, "tools": tools}
    except Exception as e:
        logger.error(f"API Error fetching tools: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# 2. Start Scan Endpoint
@app.post("/api/scan/{tool_slug}")
async def start_scan(
    tool_slug: str,
    request_data: ScanRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(None)
):
    # Check if this tool exists
    valid_slugs = ACTIVE_TOOLS | PASSIVE_TOOLS
    if tool_slug not in valid_slugs:
        raise HTTPException(status_code=400, detail="Invalid scanner slug.")

    if tool_slug == "directory-fuzzer" and not is_fuzzer_enabled():
        raise HTTPException(
            status_code=503,
            detail="Directory/Path Fuzzer is currently disabled (coming soon).",
        )

    if not request_data.authorized_consent:
        raise HTTPException(
            status_code=400,
            detail="You must confirm that you own or are authorized to test this target.",
        )

    client_ip = get_real_client_ip(request)

    if tool_slug in ACTIVE_TOOLS:
        # Active scanners require a verified logged-in user AND verified domain ownership
        user_id = verify_bearer_token(authorization, required=True)
        parsed_target = urllib.parse.urlparse(
            request_data.target.strip()
            if "://" in request_data.target
            else f"https://{request_data.target.strip()}"
        )
        target_host = (parsed_target.hostname or "").strip().lower().rstrip(".")
        if not target_host:
            raise HTTPException(status_code=400, detail="Invalid target URL or domain.")
        if not db.is_domain_verified(user_id, target_host):
            raise HTTPException(
                status_code=403,
                detail=(
                    f"Domain '{target_host}' is not verified for your account. "
                    "Verify ownership via DNS TXT or /.well-known/techmyst-verify.txt in Dashboard before running active scanners."
                ),
            )
    else:
        # Passive tools remain open for any public URL (optional authenticated user)
        user_id = verify_bearer_token(authorization, required=False)

    # Require Turnstile CAPTCHA on anonymous scans when configured
    if user_id is None:
        await verify_turnstile_token(request_data.turnstile_token, client_ip)

    # Enforce BOTH per-IP and per-user rate limits
    ip_limit = 30 if user_id else 5
    if not check_rate_limit(f"ip:{client_ip}:{tool_slug}", limit=ip_limit, window_seconds=60):
        raise HTTPException(status_code=429, detail="IP rate limit exceeded. Please wait a minute before running another scan.")

    if user_id and not check_rate_limit(f"user:{user_id}:{tool_slug}", limit=20, window_seconds=60):
        raise HTTPException(status_code=429, detail="Account rate limit exceeded. Please wait a minute before running another scan.")

    # Generate Scan ID and queue background task with logged authorization consent
    scan_id = str(uuid.uuid4())
    consent_at = datetime.now(timezone.utc).isoformat()
    try:
        # Create scan record in database
        db.create_scan(
            scan_id=scan_id,
            tool_slug=tool_slug,
            target=request_data.target,
            user_id=user_id,
            consent_ip=client_ip,
            consent_at=consent_at,
        )
        # Schedule scanner background execution
        background_tasks.add_task(run_scan_background, scan_id, tool_slug, request_data.target)
        return {
            "success": True,
            "scan_id": scan_id,
            "status": "queued",
            "message": "Scan queued successfully."
        }
    except Exception as e:
        logger.error(f"API Error creating scan: {e}")
        raise HTTPException(status_code=500, detail="Failed to initialize scan.")

# 3. Poll Scan Status
@app.get("/api/scan/{scan_id}/status")
def get_scan_status(scan_id: str):
    scan = db.get_scan(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan job not found.")
    return {
        "success": True,
        "scan_id": scan["id"],
        "status": scan["status"],
        "result": scan.get("result")
    }

# 4. User Scan History
@app.get("/api/scan/history")
def get_user_history(authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    try:
        history = db.get_scan_history(user_id)
        return {"success": True, "history": history}
    except Exception as e:
        logger.error(f"API Error fetching history: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch scan history.")

# 4b. Domain Ownership Verification Endpoints (Required for Active Scanners)
@app.get("/api/domains")
def list_user_domains(authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    return {"success": True, "domains": db.list_verified_domains(user_id)}


@app.post("/api/domains/challenge")
def create_domain_challenge(payload: DomainChallengeRequest, authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    try:
        domain = normalize_domain_input(payload.domain)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    token = f"techmyst-verify={uuid.uuid4().hex}"
    record = db.create_or_get_domain_challenge(user_id=user_id, domain=domain, token=token)
    return {
        "success": True,
        "domain": record["domain"],
        "token": record["token"],
        "verified": bool(record.get("verified")),
        "instructions": {
            "dns_txt": f"Add a TXT record on '{record['domain']}' (or '_techmyst-verify.{record['domain']}') with value: {record['token']}",
            "http_file": f"Host a file at https://{record['domain']}/.well-known/techmyst-verify.txt containing: {record['token']}",
        },
    }


@app.post("/api/domains/verify")
async def verify_domain_ownership(payload: DomainVerifyRequest, authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    try:
        domain = normalize_domain_input(payload.domain)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if payload.method not in ("dns_txt", "http_file"):
        raise HTTPException(status_code=400, detail="Verification method must be 'dns_txt' or 'http_file'.")

    domains = db.list_verified_domains(user_id)
    record = next((d for d in domains if d["domain"] == domain), None)
    if not record:
        raise HTTPException(status_code=404, detail="No verification challenge found for this domain. Generate a token first.")

    if payload.method == "dns_txt":
        ok = await verify_dns_txt(domain, record["token"])
    else:
        ok = await verify_well_known_file(domain, record["token"])

    if not ok:
        raise HTTPException(
            status_code=400,
            detail=f"Verification token not found via {payload.method} for '{domain}'. Please check DNS propagation or file contents and try again.",
        )

    updated = db.mark_domain_verified(user_id=user_id, domain=domain, method=payload.method)
    return {"success": True, "domain": updated}


@app.delete("/api/domains/{domain}")
def remove_verified_domain(domain: str, authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    deleted = db.delete_verified_domain(user_id=user_id, domain=domain)
    if not deleted:
        raise HTTPException(status_code=404, detail="Domain record not found.")
    return {"success": True}


# 5. Cached Hacker News Feed
@app.get("/api/news")
async def get_hacker_news():
    now = time.time()
    if NEWS_CACHE["expires_at"] > now and NEWS_CACHE["data"]:
        return {"success": True, "source": "cache", "stories": NEWS_CACHE["data"]}

    # Cache expired or empty, fetch new data from HN API
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. Fetch top stories list
            top_ids_resp = await client.get("https://hacker-news.firebaseio.com/v0/topstories.json")
            if top_ids_resp.status_code != 200:
                raise Exception("Hacker News API returned error code")
            
            top_ids = top_ids_resp.json()[:15] # Top 15 stories
            stories = []
            
            # 2. Fetch individual stories concurrently
            async def fetch_story(story_id):
                try:
                    res = await client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
                    if res.status_code == 200:
                        s_data = res.json()
                        return {
                            "id": story_id,
                            "title": s_data.get("title"),
                            "url": s_data.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
                            "score": s_data.get("score"),
                            "by": s_data.get("by"),
                            "time": s_data.get("time")
                        }
                except Exception:
                    pass
                return None

            import asyncio
            tasks = [fetch_story(s_id) for s_id in top_ids]
            results = await asyncio.gather(*tasks)
            stories = [r for r in results if r]
            
            # Update cache
            NEWS_CACHE["data"] = stories
            NEWS_CACHE["expires_at"] = now + 900 # 15 minutes cache
            
            return {"success": True, "source": "api", "stories": stories}
    except Exception as e:
        logger.error(f"Hacker News API fetch failed: {e}")
        # Fallback to stale cache if available, or empty list
        if NEWS_CACHE["data"]:
            return {"success": True, "source": "stale_cache", "stories": NEWS_CACHE["data"]}
        raise HTTPException(status_code=502, detail="Failed to fetch tech news feed from Hacker News.")

# 6. SSRF Callback Listener (Public Callback Url)
MAX_CALLBACK_BODY_BYTES = 10000


@app.api_route("/api/callback/{token}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH"])
async def ssrf_callback_handler(token: str, request: Request):
    client_ip = get_real_client_ip(request)

    # 1. Per-IP rate limit to prevent unauthenticated DB flooding
    if not check_rate_limit(f"{client_ip}:callback", limit=60, window_seconds=60):
        raise HTTPException(status_code=429, detail="Too many callback requests.")

    # 2. Enforce token existence and 1-hour expiry
    token_status = db.get_ssrf_token_status(token)
    if token_status == "not_found":
        raise HTTPException(status_code=404, detail="Callback token not found.")
    if token_status == "expired":
        raise HTTPException(status_code=410, detail="Callback token has expired.")

    # 3. Cap stored requests per token (max 100)
    try:
        count = db.count_callbacks_in_last_hour(token)
        if count >= 100:
            logger.warning(f"SSRF callback token '{token}' rate limited. Count: {count}")
            raise HTTPException(status_code=429, detail="Too many callback requests for this token.")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking callback rate limit: {e}")

    # 4. Extract request metadata and read body with strict 10KB cap
    method = request.method
    headers = dict(request.headers)

    body_chunks = bytearray()
    try:
        async for chunk in request.stream():
            remaining = MAX_CALLBACK_BODY_BYTES - len(body_chunks)
            if remaining <= 0:
                break
            body_chunks.extend(chunk[:remaining])
        body = bytes(body_chunks).decode("utf-8", errors="replace")
    except Exception as e:
        body = f"[Error reading body: {e}]"

    # 5. Log callback to database
    try:
        db.log_ssrf_callback(token=token, ip=client_ip, method=method, headers=headers, body=body)
        return {"status": "ok", "logged": True}
    except Exception as e:
        logger.error(f"Error logging SSRF callback for token '{token}': {e}")
        raise HTTPException(status_code=500, detail="Database write failure.")

# 7. Generate SSRF Collaborator URL
@app.post("/api/scan/ssrf/generate")
def generate_ssrf_url(authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    token = uuid.uuid4().hex # Random hex string
    token_id = str(uuid.uuid4())
    
    try:
        db.create_ssrf_token(token_id=token_id, token=token, user_id=user_id)
        # Construct callback URL. In production this would point to the custom domain
        base_api_url = os.getenv("API_BASE_URL", "http://localhost:8000")
        callback_url = f"{base_api_url}/api/callback/{token}"
        return {
            "success": True,
            "token": token,
            "callback_url": callback_url
        }
    except Exception as e:
        logger.error(f"Failed to generate SSRF URL: {e}")
        raise HTTPException(status_code=500, detail="Failed to create collaborator callback.")

# 8. Retrieve SSRF Callbacks
@app.get("/api/scan/ssrf/history")
def get_ssrf_history(authorization: Optional[str] = Header(None)):
    user_id = verify_bearer_token(authorization, required=True)
    try:
        callbacks = db.get_ssrf_callbacks(user_id)
        return {"success": True, "callbacks": callbacks}
    except Exception as e:
        logger.error(f"Failed to retrieve SSRF history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve collaborator logs.")

def _send_lead_email(lead_data: ContactRequest) -> bool:
    """Send contact lead email via SMTP when configured; returns True if sent."""
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    notify_to = os.getenv("CONTACT_NOTIFY_EMAIL", "pratikrathore200@gmail.com")

    if not (smtp_host and smtp_user and smtp_pass):
        logger.info("Contact: SMTP credentials not configured; lead stored in database only.")
        return False

    msg = EmailMessage()
    msg["Subject"] = f"[TechMyst Contact] {lead_data.subject or 'New inquiry'} — {lead_data.name}"
    msg["From"] = smtp_user
    msg["To"] = notify_to
    msg["Reply-To"] = str(lead_data.email)
    msg.set_content(
        f"Name: {lead_data.name}\n"
        f"Email: {lead_data.email}\n"
        f"Subject: {lead_data.subject or '(none)'}\n\n"
        f"Message:\n{lead_data.message}\n"
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True


# 9. Contact Form Leads
@app.post("/api/contact")
async def receive_contact_lead(lead_data: ContactRequest, request: Request):
    client_ip = get_real_client_ip(request)
    if not check_rate_limit(f"{client_ip}:contact", limit=10, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Too many contact submissions. Please wait before trying again.")

    try:
        db.create_lead(
            name=lead_data.name,
            email=lead_data.email,
            subject=lead_data.subject,
            message=lead_data.message
        )
    except Exception as e:
        logger.error(f"Error saving contact lead: {e}")
        raise HTTPException(status_code=500, detail="Failed to record submission.")

    emailed = False
    try:
        import asyncio
        emailed = await asyncio.to_thread(_send_lead_email, lead_data)
    except Exception as e:
        logger.error(f"Error emailing contact lead: {e}")

    return {
        "success": True,
        "emailed": emailed,
        "message": "Your message has been recorded."
    }


@app.post("/api/waitlist")
def join_waitlist(waitlist_data: WaitlistRequest, request: Request):
    client_ip = get_real_client_ip(request)
    if not check_rate_limit(f"{client_ip}:waitlist", limit=10, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Too many waitlist requests. Please try again later.")

    allowed_plans = {"pro", "team"}
    plan = waitlist_data.plan.lower() if waitlist_data.plan.lower() in allowed_plans else "pro"
    try:
        added = db.create_waitlist_entry(email=waitlist_data.email, plan=plan)
        return {
            "success": True,
            "already_registered": not added,
            "message": (
                "You are on the Pro waitlist." if added else "This email is already on the waitlist."
            )
        }
    except Exception as e:
        logger.error(f"Error saving waitlist entry: {e}")
        raise HTTPException(status_code=500, detail="Failed to join waitlist.")

# 10. OpenRouter AI Chatbot Endpoint with dynamic free models & fallbacks
async def get_openrouter_free_models() -> List[str]:
    """Queries OpenRouter API for free models, caching the result for 1 hour."""
    now = time.time()
    if OPENROUTER_MODELS_CACHE["expires_at"] > now and OPENROUTER_MODELS_CACHE["models"]:
        return OPENROUTER_MODELS_CACHE["models"]
        
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get("https://openrouter.ai/api/v1/models")
            if res.status_code == 200:
                data = res.json()
                models_data = data.get("data", [])
                
                # Filter for free models: pricing.prompt == 0 and pricing.completion == 0
                # OpenRouter API pricing is returned as float-like numbers or strings (e.g. 0 or "0")
                free_models = []
                for m in models_data:
                    pricing = m.get("pricing", {})
                    # Read prompt & completion cost, convert to float for safety
                    try:
                        p_cost = float(pricing.get("prompt", 0))
                        c_cost = float(pricing.get("completion", 0))
                        if p_cost == 0.0 and c_cost == 0.0:
                            free_models.append(m.get("id"))
                    except (ValueError, TypeError):
                        pass
                
                # Prioritize faster/smaller models if they exist in the free list
                priorities = ["nemotron-3-8b", "llama-3", "gemma-2", "mistral-7b"]
                sorted_free_models = []
                
                for p in priorities:
                    for fm in free_models:
                        if p in fm.lower() and fm not in sorted_free_models:
                            sorted_free_models.append(fm)
                            
                # Add remaining free models
                for fm in free_models:
                    if fm not in sorted_free_models:
                        sorted_free_models.append(fm)
                        
                if sorted_free_models:
                    OPENROUTER_MODELS_CACHE["models"] = sorted_free_models
                    OPENROUTER_MODELS_CACHE["expires_at"] = now + 3600 # 1 hour cache
                    logger.info(f"OpenRouter: Discovered {len(sorted_free_models)} free models.")
                    return sorted_free_models
    except Exception as e:
        logger.error(f"OpenRouter: Failed to dynamically query models list: {e}")
        
    # Return default fallback models list if API is unreachable
    return ["meta-llama/llama-3-8b-instruct:free", "google/gemma-2-9b-it:free"]

@app.post("/api/chat")
async def chat_interaction(chat_req: ChatRequest, request: Request):
    client_ip = get_real_client_ip(request)
    
    # Rate limit chatbot to 30 interactions per IP per hour
    if not check_rate_limit(f"{client_ip}:chat", limit=30, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Chatbot rate limit exceeded. Please try again in an hour.")

    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    if not openrouter_api_key:
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "offline": True,
                "message": {
                    "role": "assistant",
                    "content": "Assistant offline: AI service is not configured on this server."
                }
            }
        )

    # 1. Fetch current free models
    free_models = await get_openrouter_free_models()
    
    # 2. Append generic free fallback router as absolute last resort
    if "openrouter/free" not in free_models:
        free_models.append("openrouter/free")

    # System prompt to ground the AI in TechMyst's security and developer domain
    system_prompt = (
        "You are the TechMyst AI Assistant, a cyberpunk-themed security and web development expert. "
        "Your goal is to assist developers, security researchers, and hackers in building, securing, and testing their code. "
        "Keep responses technical, concise, clear, and action-oriented. Provide helpful commands, code blocks, or recommendations. "
        "Never offer generic advice or make up answers. Keep responses on-topic (security, coding, hosting, tools)."
    )
    
    formatted_messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_req.messages:
        formatted_messages.append({"role": msg.role, "content": msg.content})

    # 3. Dynamic model fallback loop
    errors = []
    for model_id in free_models:
        logger.info(f"OpenRouter: Attempting chat completion using model '{model_id}'")
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {openrouter_api_key}",
                        "HTTP-Referer": "https://techmyst.com",
                        "X-Title": "TechMyst Security Tools Portal",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model_id,
                        "messages": formatted_messages,
                        "temperature": 0.3
                    }
                )
                
                # Check for rate limit or model-specific errors
                if response.status_code == 200:
                    res_json = response.json()
                    choices = res_json.get("choices", [])
                    if choices:
                        content = choices[0].get("message", {}).get("content", "")
                        return {
                            "success": True,
                            "model_used": model_id,
                            "message": {
                                "role": "assistant",
                                "content": content
                            }
                        }
                    else:
                        raise Exception("Empty choices array in OpenRouter response")
                elif response.status_code == 429:
                    logger.warning(f"OpenRouter: Model '{model_id}' returned 429. Trying fallback...")
                    errors.append(f"Model '{model_id}' rate limited.")
                else:
                    err_body = response.text
                    logger.warning(f"OpenRouter: Model '{model_id}' failed with code {response.status_code}: {err_body}")
                    errors.append(f"Model '{model_id}' failed: {response.status_code}")
        except Exception as e:
            logger.error(f"OpenRouter: Error calling model '{model_id}': {e}")
            errors.append(f"Model '{model_id}' exception: {str(e)}")

    # 4. Graceful failure response if all models in the fallback chain fail
    logger.error(f"OpenRouter: All free models and fallbacks failed. Errors: {errors}")
    return {
        "success": False,
        "message": {
            "role": "assistant",
            "content": "I apologize, but the AI chatbot is temporarily overloaded or unavailable. Please try again shortly."
        }
    }

# 11. Razorpay Webhook Endpoint
@app.post("/api/billing/webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(None)
):
    webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not webhook_secret:
        logger.warning("Billing: Razorpay webhook secret is missing. Skipping verification (dev mode).")
        # In dev mode, return success or execute stub
        return {"status": "skipped_verification"}

    if not x_razorpay_signature:
        raise HTTPException(status_code=400, detail="Missing Razorpay signature header.")

    payload = await request.body()
    
    # Validate Signature
    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(expected_signature, x_razorpay_signature):
        logger.error("Billing: Razorpay signature verification failed.")
        raise HTTPException(status_code=401, detail="Invalid webhook signature.")

    try:
        import json
        event_data = json.loads(payload.decode("utf-8"))
        event = event_data.get("event")
        logger.info(f"Billing: Received Razorpay webhook event: {event}")
        
        # Handle subscription states
        # subscription.charged, order.paid, payment.authorized, etc.
        # sync to profiles table in Supabase
        if event in ("subscription.activated", "subscription.charged"):
            # Update user tier to 'pro'
            payload_entity = event_data.get("payload", {}).get("subscription", {}).get("entity", {})
            customer_id = payload_entity.get("customer_id")
            sub_id = payload_entity.get("id")
            # Usually notes or meta has user_id
            user_id = payload_entity.get("notes", {}).get("user_id")
            if user_id:
                # Update user profile
                db.supabase_client.table("profiles").update({
                    "subscription_tier": "pro",
                    "subscription_id": sub_id,
                    "stripe_or_razorpay_customer_id": customer_id
                }).eq("id", user_id).execute()
                logger.info(f"Billing: Upgraded user '{user_id}' to PRO via subscription.")
                
        elif event in ("subscription.cancelled", "subscription.halted"):
            payload_entity = event_data.get("payload", {}).get("subscription", {}).get("entity", {})
            user_id = payload_entity.get("notes", {}).get("user_id")
            if user_id:
                db.supabase_client.table("profiles").update({
                    "subscription_tier": "free",
                    "subscription_id": None
                }).eq("id", user_id).execute()
                logger.info(f"Billing: Downgraded user '{user_id}' to FREE due to cancellation.")

        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Billing: Webhook execution error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Webhook processing error.")
