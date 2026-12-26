import os
import sqlite3
import logging
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("techmyst.database")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

class TechMystDB:
    def __init__(self):
        self.use_supabase = bool(SUPABASE_URL and SUPABASE_KEY)
        self.supabase_client: Optional[Client] = None
        self.sqlite_conn_str = os.getenv("SQLITE_DB_PATH", "techmyst.db")
        
        if self.use_supabase:
            try:
                self.supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
                logger.info("Database: Connected to Supabase client.")
            except Exception as e:
                logger.error(f"Database: Failed to connect to Supabase: {e}. Falling back to SQLite.")
                self.use_supabase = False
                
        if not self.use_supabase:
            db_dir = os.path.dirname(self.sqlite_conn_str)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
            logger.info(f"Database: Using local SQLite database ({self.sqlite_conn_str}) for development.")
            self._init_sqlite()

    def _init_sqlite(self):
        """Initializes the local SQLite database schema to mirror the Supabase tables."""
        conn = sqlite3.connect(self.sqlite_conn_str)
        cursor = conn.cursor()
        
        # Scans table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            tool_slug TEXT NOT NULL,
            target TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'queued',
            result TEXT, -- Stored as JSON string
            consent_ip TEXT,
            consent_at TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        # Migrate existing local SQLite scans table if consent columns are missing
        cursor.execute("PRAGMA table_info(scans)")
        scan_cols = {row[1] for row in cursor.fetchall()}
        if "consent_ip" not in scan_cols:
            cursor.execute("ALTER TABLE scans ADD COLUMN consent_ip TEXT")
        if "consent_at" not in scan_cols:
            cursor.execute("ALTER TABLE scans ADD COLUMN consent_at TEXT")
        
        # SSRF callbacks table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ssrf_callbacks (
            id TEXT PRIMARY KEY,
            token TEXT NOT NULL,
            user_id TEXT,
            request_ip TEXT,
            request_headers TEXT, -- JSON string
            request_method TEXT,
            request_body TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ssrf_callbacks_token ON ssrf_callbacks(token)")
        
        # Tools table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tools (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            url TEXT NOT NULL,
            is_native BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Contact leads table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS contact_leads (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # Waitlist table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS waitlist (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            plan TEXT DEFAULT 'pro',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # Verified domains table for active scanners
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS verified_domains (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            token TEXT NOT NULL,
            method TEXT,
            verified BOOLEAN DEFAULT 0,
            verified_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, domain)
        )
        """)
        
        # Seed native tools if they don't exist
        cursor.execute("SELECT COUNT(*) FROM tools")
        if cursor.fetchone()[0] == 0:
            native_tools = [
                ("1", "Headers Checker", "headers-checker", "Security", "Analyze HTTP security headers and configurations.", "/tools/headers-checker", 1),
                ("2", "Subdomain Enumerator", "subdomain-enumerator", "Security", "Find passive subdomains associated with a target domain.", "/tools/subdomain-enumerator", 1),
                ("3", "Path Fuzzer", "directory-fuzzer", "Security", "Fuzz common directories and files to locate hidden endpoints.", "/tools/directory-fuzzer", 1),
                ("4", "JS Secrets Scanner", "js-secrets-scanner", "Security", "Scan Javascript source files for exposed API keys and tokens.", "/tools/js-secrets-scanner", 1),
                ("5", "CORS Checker", "cors-checker", "Security", "Evaluate server cross-origin policies for misconfigurations.", "/tools/cors-checker", 1),
                ("6", "SSRF Collaborator", "ssrf-collaborator", "Security", "Receive and analyze server-side request callbacks.", "/tools/ssrf-collaborator", 1)
            ]
            cursor.executemany("INSERT INTO tools (id, name, slug, category, description, url, is_native) VALUES (?, ?, ?, ?, ?, ?, ?)", native_tools)
            conn.commit()

        conn.close()

    def get_sqlite_conn(self):
        return sqlite3.connect(self.sqlite_conn_str)

    # Scans Operations
    def create_scan(
        self,
        scan_id: str,
        tool_slug: str,
        target: str,
        user_id: Optional[str] = None,
        consent_ip: Optional[str] = None,
        consent_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        if self.use_supabase:
            data = {
                "id": scan_id,
                "tool_slug": tool_slug,
                "target": target,
                "status": "queued",
                "consent_ip": consent_ip,
                "consent_at": consent_at,
            }
            if user_id:
                data["user_id"] = user_id
            res = self.supabase_client.table("scans").insert(data).execute()
            return res.data[0] if res.data else data
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO scans (id, user_id, tool_slug, target, status, consent_ip, consent_at) VALUES (?, ?, ?, ?, 'queued', ?, ?)",
                (scan_id, user_id, tool_slug, target, consent_ip, consent_at),
            )
            conn.commit()
            conn.close()
            return {
                "id": scan_id,
                "user_id": user_id,
                "tool_slug": tool_slug,
                "target": target,
                "status": "queued",
                "consent_ip": consent_ip,
                "consent_at": consent_at,
            }

    def update_scan(self, scan_id: str, status: str, result: Optional[Dict[str, Any]] = None) -> None:
        if self.use_supabase:
            data = {"status": status}
            if result is not None:
                data["result"] = result
            self.supabase_client.table("scans").update(data).eq("id", scan_id).execute()
        else:
            import json
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            if result is not None:
                cursor.execute(
                    "UPDATE scans SET status = ?, result = ? WHERE id = ?",
                    (status, json.dumps(result), scan_id)
                )
            else:
                cursor.execute("UPDATE scans SET status = ? WHERE id = ?", (status, scan_id))
            conn.commit()
            conn.close()

    def get_scan(self, scan_id: str) -> Optional[Dict[str, Any]]:
        if self.use_supabase:
            res = self.supabase_client.table("scans").select("*").eq("id", scan_id).execute()
            return res.data[0] if res.data else None
        else:
            import json
            conn = self.get_sqlite_conn()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM scans WHERE id = ?", (scan_id,))
            row = cursor.fetchone()
            conn.close()
            if row:
                res_dict = dict(row)
                if res_dict.get("result"):
                    res_dict["result"] = json.loads(res_dict["result"])
                return res_dict
            return None

    def get_scan_history(self, user_id: str) -> List[Dict[str, Any]]:
        if self.use_supabase:
            res = self.supabase_client.table("scans").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
            return res.data
        else:
            import json
            conn = self.get_sqlite_conn()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM scans WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
            rows = cursor.fetchall()
            conn.close()
            history = []
            for r in rows:
                rd = dict(r)
                if rd.get("result"):
                    rd["result"] = json.loads(rd["result"])
                history.append(rd)
            return history

    # SSRF Callback Operations
    def create_ssrf_token(self, token_id: str, token: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        if self.use_supabase:
            data = {"id": token_id, "token": token}
            if user_id:
                data["user_id"] = user_id
            res = self.supabase_client.table("ssrf_callbacks").insert(data).execute()
            return res.data[0] if res.data else data
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO ssrf_callbacks (id, token, user_id) VALUES (?, ?, ?)",
                (token_id, token, user_id)
            )
            conn.commit()
            conn.close()
            return {"id": token_id, "token": token, "user_id": user_id}

    def get_ssrf_token_status(self, token: str) -> str:
        """Return 'valid', 'expired' (>1h old), or 'not_found' for an SSRF callback token."""
        from datetime import datetime, timedelta, timezone

        created_raw = None
        if self.use_supabase:
            res = (
                self.supabase_client.table("ssrf_callbacks")
                .select("created_at")
                .eq("token", token)
                .is_("request_ip", "null")
                .order("created_at", desc=False)
                .limit(1)
                .execute()
            )
            if not res.data:
                return "not_found"
            created_raw = res.data[0].get("created_at")
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT created_at FROM ssrf_callbacks WHERE token = ? AND request_ip IS NULL ORDER BY created_at ASC LIMIT 1",
                (token,),
            )
            row = cursor.fetchone()
            conn.close()
            if not row:
                return "not_found"
            created_raw = row[0]

        if not created_raw:
            return "not_found"

        if isinstance(created_raw, datetime):
            created_dt = created_raw if created_raw.tzinfo else created_raw.replace(tzinfo=timezone.utc)
        else:
            text = str(created_raw).strip()
            if text.endswith("Z"):
                text = text[:-1] + "+00:00"
            try:
                created_dt = datetime.fromisoformat(text)
            except ValueError:
                created_dt = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
            if created_dt.tzinfo is None:
                created_dt = created_dt.replace(tzinfo=timezone.utc)

        if datetime.now(timezone.utc) - created_dt > timedelta(hours=1):
            return "expired"
        return "valid"

    def count_callbacks_in_last_hour(self, token: str) -> int:
        if self.use_supabase:
            res = (
                self.supabase_client.table("ssrf_callbacks")
                .select("id", count="exact")
                .eq("token", token)
                .not_.is_("request_ip", "null")
                .execute()
            )
            return res.count or 0
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM ssrf_callbacks WHERE token = ? AND request_ip IS NOT NULL AND created_at >= datetime('now', '-1 hour')",
                (token,)
            )
            count = cursor.fetchone()[0]
            conn.close()
            return count

    def log_ssrf_callback(self, token: str, ip: str, method: str, headers: Dict[str, str], body: str) -> None:
        import json
        if self.use_supabase:
            # Find the user_id for this token
            res = self.supabase_client.table("ssrf_callbacks").select("user_id").eq("token", token).execute()
            user_id = res.data[0].get("user_id") if res.data else None
            
            # Write a new record mapping request parameters
            data = {
                "token": token,
                "request_ip": ip,
                "request_method": method,
                "request_headers": headers,
                "request_body": body[:10000] # limit body size
            }
            if user_id:
                data["user_id"] = user_id
            self.supabase_client.table("ssrf_callbacks").insert(data).execute()
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            # Find user_id
            cursor.execute("SELECT user_id FROM ssrf_callbacks WHERE token = ?", (token,))
            row = cursor.fetchone()
            user_id = row[0] if row else None
            
            import uuid
            cursor.execute(
                "INSERT INTO ssrf_callbacks (id, token, user_id, request_ip, request_headers, request_method, request_body) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), token, user_id, ip, json.dumps(headers), method, body[:10000])
            )
            conn.commit()
            conn.close()

    def get_ssrf_callbacks(self, user_id: str) -> List[Dict[str, Any]]:
        if self.use_supabase:
            res = self.supabase_client.table("ssrf_callbacks").select("*").eq("user_id", user_id).not_.is_("request_ip", "null").order("created_at", desc=True).execute()
            return res.data
        else:
            import json
            conn = self.get_sqlite_conn()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM ssrf_callbacks WHERE user_id = ? AND request_ip IS NOT NULL ORDER BY created_at DESC", (user_id,))
            rows = cursor.fetchall()
            conn.close()
            callbacks = []
            for r in rows:
                rd = dict(r)
                if rd.get("request_headers"):
                    rd["request_headers"] = json.loads(rd["request_headers"])
                callbacks.append(rd)
            return callbacks

    def purge_old_callbacks(self) -> int:
        """Purges callbacks older than 30 days."""
        if self.use_supabase:
            # Delete filter in Supabase
            # Since standard Supabase tables support filters:
            # We can delete with raw sql or RPC or via API with a date string
            # Let's write a mock/placeholder or filter delete
            # Since RLS and service keys are needed, we can construct the date filter:
            from datetime import datetime, timedelta
            thirty_days_ago = (datetime.utcnow() - timedelta(days=30)).isoformat()
            res = self.supabase_client.table("ssrf_callbacks").delete().lt("created_at", thirty_days_ago).execute()
            return len(res.data) if res.data else 0
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ssrf_callbacks WHERE created_at < datetime('now', '-30 days')")
            deleted = cursor.rowcount
            conn.commit()
            conn.close()
            return deleted

    # Tools CRUD
    def get_tools(self) -> List[Dict[str, Any]]:
        if self.use_supabase:
            res = self.supabase_client.table("tools").select("*").execute()
            return res.data
        else:
            conn = self.get_sqlite_conn()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tools")
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]

    # Contact Lead Operation
    def create_lead(self, name: str, email: str, subject: Optional[str], message: str) -> None:
        import uuid
        if self.use_supabase:
            self.supabase_client.table("contact_leads").insert({
                "name": name,
                "email": email,
                "subject": subject,
                "message": message
            }).execute()
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO contact_leads (id, name, email, subject, message) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), name, email, subject, message)
            )
            conn.commit()
            conn.close()

    # Waitlist Operation
    def create_waitlist_entry(self, email: str, plan: str = "pro") -> bool:
        """Store a waitlist signup; returns True if newly added, False if already registered."""
        import uuid
        normalized_email = email.strip().lower()
        if self.use_supabase:
            existing = self.supabase_client.table("waitlist").select("id").eq("email", normalized_email).execute()
            if existing.data:
                return False
            self.supabase_client.table("waitlist").insert({
                "email": normalized_email,
                "plan": plan,
            }).execute()
            return True
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM waitlist WHERE email = ?", (normalized_email,))
            if cursor.fetchone():
                conn.close()
                return False
            cursor.execute(
                "INSERT INTO waitlist (id, email, plan) VALUES (?, ?, ?)",
                (str(uuid.uuid4()), normalized_email, plan)
            )
            conn.commit()
            conn.close()
            return True

    # Real Platform Stats
    def get_stats(self) -> Dict[str, int]:
        """Return real counts from database tables."""
        if self.use_supabase:
            scans_res = self.supabase_client.table("scans").select("id", count="exact").execute()
            completed_res = self.supabase_client.table("scans").select("id", count="exact").eq("status", "completed").execute()
            tools_res = self.supabase_client.table("tools").select("id", count="exact").execute()
            native_res = self.supabase_client.table("tools").select("id", count="exact").eq("is_native", True).execute()
            return {
                "total_scans": scans_res.count or 0,
                "completed_scans": completed_res.count or 0,
                "tools_indexed": tools_res.count or 0,
                "native_scanners": native_res.count or 0,
            }
        else:
            conn = self.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM scans")
            total_scans = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM scans WHERE status = 'completed'")
            completed_scans = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tools")
            tools_indexed = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tools WHERE is_native = 1")
            native_scanners = cursor.fetchone()[0]
            conn.close()
            return {
                "total_scans": total_scans,
                "completed_scans": completed_scans,
                "tools_indexed": tools_indexed,
                "native_scanners": native_scanners,
            }

    # Verified Domain Ownership Operations
    def create_or_get_domain_challenge(self, user_id: str, domain: str, token: str) -> Dict[str, Any]:
        import uuid
        normalized = domain.strip().lower().rstrip(".")
        if self.use_supabase:
            existing = (
                self.supabase_client.table("verified_domains")
                .select("*")
                .eq("user_id", user_id)
                .eq("domain", normalized)
                .execute()
            )
            if existing.data:
                return existing.data[0]
            data = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "domain": normalized,
                "token": token,
                "verified": False,
            }
            res = self.supabase_client.table("verified_domains").insert(data).execute()
            return res.data[0] if res.data else data

        conn = self.get_sqlite_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM verified_domains WHERE user_id = ? AND domain = ?",
            (user_id, normalized),
        )
        row = cursor.fetchone()
        if row:
            conn.close()
            res = dict(row)
            res["verified"] = bool(res["verified"])
            return res

        rec_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO verified_domains (id, user_id, domain, token, verified) VALUES (?, ?, ?, ?, 0)",
            (rec_id, user_id, normalized, token),
        )
        conn.commit()
        cursor.execute("SELECT * FROM verified_domains WHERE id = ?", (rec_id,))
        created = dict(cursor.fetchone())
        conn.close()
        created["verified"] = bool(created["verified"])
        return created

    def mark_domain_verified(self, user_id: str, domain: str, method: str) -> Optional[Dict[str, Any]]:
        from datetime import datetime, timezone
        normalized = domain.strip().lower().rstrip(".")
        now_iso = datetime.now(timezone.utc).isoformat()
        if self.use_supabase:
            res = (
                self.supabase_client.table("verified_domains")
                .update({"verified": True, "method": method, "verified_at": now_iso})
                .eq("user_id", user_id)
                .eq("domain", normalized)
                .execute()
            )
            return res.data[0] if res.data else None

        conn = self.get_sqlite_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE verified_domains SET verified = 1, method = ?, verified_at = ? WHERE user_id = ? AND domain = ?",
            (method, now_iso, user_id, normalized),
        )
        conn.commit()
        cursor.execute(
            "SELECT * FROM verified_domains WHERE user_id = ? AND domain = ?",
            (user_id, normalized),
        )
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        res["verified"] = bool(res["verified"])
        return res

    def list_verified_domains(self, user_id: str) -> List[Dict[str, Any]]:
        if self.use_supabase:
            res = (
                self.supabase_client.table("verified_domains")
                .select("*")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            return res.data or []

        conn = self.get_sqlite_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM verified_domains WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        rows = cursor.fetchall()
        conn.close()
        items = []
        for r in rows:
            d = dict(r)
            d["verified"] = bool(d["verified"])
            items.append(d)
        return items

    def is_domain_verified(self, user_id: str, hostname: str) -> bool:
        target_host = hostname.strip().lower().rstrip(".")
        if not target_host:
            return False
        domains = self.list_verified_domains(user_id)
        for entry in domains:
            if not entry.get("verified"):
                continue
            verified_domain = (entry.get("domain") or "").strip().lower().rstrip(".")
            if not verified_domain:
                continue
            if target_host == verified_domain or target_host.endswith(f".{verified_domain}"):
                return True
        return False

    def delete_verified_domain(self, user_id: str, domain: str) -> bool:
        normalized = domain.strip().lower().rstrip(".")
        if self.use_supabase:
            res = (
                self.supabase_client.table("verified_domains")
                .delete()
                .eq("user_id", user_id)
                .eq("domain", normalized)
                .execute()
            )
            return bool(res.data)

        conn = self.get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM verified_domains WHERE user_id = ? AND domain = ?",
            (user_id, normalized),
        )
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

# Export singleton DB
db = TechMystDB()
