-- TechMyst Supabase (PostgreSQL) Schema
-- Run this in the Supabase SQL Editor to provision all tables used by the backend.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Scans
CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    tool_slug TEXT NOT NULL,
    target TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    result JSONB,
    consent_ip TEXT,
    consent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scans_user_created ON scans (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scans_status ON scans (status);

-- 2. SSRF Callbacks
CREATE TABLE IF NOT EXISTS ssrf_callbacks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token TEXT NOT NULL,
    user_id TEXT,
    request_ip TEXT,
    request_headers JSONB,
    request_method TEXT,
    request_body TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ssrf_callbacks_token ON ssrf_callbacks (token, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ssrf_callbacks_user ON ssrf_callbacks (user_id, created_at DESC);

-- 3. Tools Directory
CREATE TABLE IF NOT EXISTS tools (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    url TEXT NOT NULL,
    is_native BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO tools (id, name, slug, category, description, url, is_native) VALUES
    ('1', 'Headers Checker', 'headers-checker', 'Security', 'Analyze HTTP security headers and configurations.', '/tools/headers-checker', true),
    ('2', 'Subdomain Enumerator', 'subdomain-enumerator', 'Security', 'Find passive subdomains associated with a target domain.', '/tools/subdomain-enumerator', true),
    ('3', 'Path Fuzzer', 'directory-fuzzer', 'Security', 'Fuzz common directories and files to locate hidden endpoints.', '/tools/directory-fuzzer', true),
    ('4', 'JS Secrets Scanner', 'js-secrets-scanner', 'Security', 'Scan Javascript source files for exposed API keys and tokens.', '/tools/js-secrets-scanner', true),
    ('5', 'CORS Checker', 'cors-checker', 'Security', 'Evaluate server cross-origin policies for misconfigurations.', '/tools/cors-checker', true),
    ('6', 'SSRF Collaborator', 'ssrf-collaborator', 'Security', 'Receive and analyze server-side request callbacks.', '/tools/ssrf-collaborator', true)
ON CONFLICT (slug) DO NOTHING;

-- 4. Contact Leads
CREATE TABLE IF NOT EXISTS contact_leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    subject TEXT,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. Waitlist
CREATE TABLE IF NOT EXISTS waitlist (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    plan TEXT NOT NULL DEFAULT 'pro',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 6. Verified Domains (required for active scanners)
CREATE TABLE IF NOT EXISTS verified_domains (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    token TEXT NOT NULL,
    method TEXT,
    verified BOOLEAN NOT NULL DEFAULT false,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, domain)
);

CREATE INDEX IF NOT EXISTS idx_verified_domains_user ON verified_domains (user_id, created_at DESC);

-- 7. User Profiles (synced by Razorpay billing webhook)
CREATE TABLE IF NOT EXISTS profiles (
    id UUID PRIMARY KEY,
    subscription_tier TEXT NOT NULL DEFAULT 'free',
    subscription_id TEXT,
    stripe_or_razorpay_customer_id TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Enable Row Level Security on all tables (no public policies; backend uses service role key)
ALTER TABLE scans ENABLE ROW LEVEL SECURITY;
ALTER TABLE ssrf_callbacks ENABLE ROW LEVEL SECURITY;
ALTER TABLE tools ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE waitlist ENABLE ROW LEVEL SECURITY;
ALTER TABLE verified_domains ENABLE ROW LEVEL SECURITY;
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
