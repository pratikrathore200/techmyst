# TECHMYST — Developer & Security Tools Suite

TechMyst is a production-grade developer and security scanning tool suite built using React (Vite), FastAPI, and Supabase. It features high-fidelity native security scanners with robust SSRF filtering, a dynamic AI support chatbot, and a curated dev tools listing.

---

## Repository Structure

```
/
├── backend/                  # FastAPI Application
│   ├── app/
│   │   ├── core/             # DB & Configs
│   │   ├── scanners/         # Scanner engines (SSRF filter, Headers, Subdomain, Fuzzer, CORS, JS Secrets)
│   │   └── main.py           # API routes & rate limit middleware
│   ├── requirements.txt      # Python dependencies
│   └── .env.example          # Environment variables for Backend
├── frontend/                 # React Frontend (Vite + TailwindCSS)
│   ├── src/
│   │   ├── components/       # Layout, Buttons, Terminal loaders
│   │   └── pages/            # App routes & interfaces
│   ├── package.json          # Node dependencies
│   └── .env.example          # Environment variables for Frontend
└── README.md                 # This file
```

---

## Local Setup

### 1. Database Setup (Supabase / SQLite Fallback)
By default, the application runs a local **SQLite database (`techmyst.db`)** out-of-the-box if no Supabase environment variables are provided. This allows you to immediately run and test the scanners locally.
For production deployments or matching history isolation, create a project on [Supabase](https://supabase.com) and execute the SQL schema provided in `backend/app/core/database.py` inside the Supabase SQL editor.

### 2. Backend Setup (FastAPI)
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   Copy `.env.example` to `.env` and fill in any API keys:
   ```bash
   copy .env.example .env
   ```
5. Start the backend development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   The backend API will be running at `http://127.0.0.1:8000`. You can inspect the interactive swagger docs at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (React)
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Configure environment variables:
   Copy `.env.example` to `.env.local`:
   ```bash
   copy .env.example .env.local
   ```
   Make sure `VITE_API_URL` points to your FastAPI backend (`http://localhost:8000` locally).
4. Start the frontend Vite development server:
   ```bash
   npm run dev
   ```
   The frontend will be running at `http://localhost:5173`.

---

## Deployment (Netlify + Railway)

- **Backend (Railway):** Point a Railway service at `/backend` (uses `backend/railway.json`). Set `API_BASE_URL`, `SUPABASE_URL`, `SUPABASE_JWT_SECRET` / `SUPABASE_KEY`, `OPENROUTER_API_KEY`, and SMTP/contact variables in Railway environment settings.
- **Frontend (Netlify):**
  - Base directory: `frontend`
  - Build command: `npm run build`
  - Publish directory: `dist` (includes `public/_redirects`, `robots.txt`, and `sitemap.xml`)
  - Environment variables in Netlify Site Settings:
    - `VITE_API_URL`: Your deployed Railway FastAPI URL (e.g. `https://your-backend.up.railway.app`)
    - `VITE_SUPABASE_URL` & `VITE_SUPABASE_ANON_KEY`: Optional Supabase auth credentials

---

## Features & Scanners

- **SSRF Connection Pinning:** The base scanner intercepts HTTP requests to ensure they resolve to public, non-private IPs, preventing Server-Side Request Forgery and DNS-rebinding attacks on internal networks.
- **Headers Checker:** Scores security headers (HSTS, CSP, X-Frame-Options, etc.).
- **Subdomain Enumerator:** Passive subdomain finder using crt.sh (with retry backoff) and HackerTarget hostsearch fallback.
- **Directory/Path Fuzzer:** Concurrently checks 50+ paths with false-positive wildcard 404 detection.
- **JS Secrets Scanner:** Downloads target script files and parses them for exposed tokens (AWS, Google, GitHub, etc.).
- **CORS Misconfiguration Checker:** Evaluates CORS responses for credentials leakage and origin reflections.
- **SSRF Collaborator:** Log-capped request catcher supporting HTTP method tracking.
- **OpenRouter AI Chatbot:** Dynamic free model resolution and fallback chain to protect from delisting.
