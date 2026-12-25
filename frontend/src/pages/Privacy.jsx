import React from 'react';
import PageMeta from '../components/PageMeta';

export default function Privacy() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-8 font-sans">
      <PageMeta
        title="Privacy Policy"
        description="TechMyst Privacy Policy describing what scan, consent, domain verification, contact, and waitlist data is stored."
        path="/privacy"
      />

      <div className="space-y-2 border-b border-gray-800 pb-6">
        <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">LEGAL // PRIVACY_POLICY</span>
        <h1 className="text-3xl font-extrabold text-white uppercase tracking-tight">Privacy Policy</h1>
        <p className="text-xs font-mono text-gray-500">Effective Date: 2026</p>
      </div>

      <div className="space-y-6 text-xs sm:text-sm text-gray-300 leading-relaxed">
        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">1. Information We Collect</h2>
          <p className="text-gray-400">
            When you submit a scan, TechMyst stores the target URL or domain, scan status, masked scan output, and your authorization confirmation timestamp and client IP address for abuse prevention and auditability.
          </p>
          <p className="text-gray-400">
            When logged-in users verify domain ownership for active tools, we store the domain name, verification token, verification method (DNS TXT or well-known file), and verification timestamp.
          </p>
          <p className="text-gray-400">
            When you submit the contact form or Pro waitlist form, we store the name, email address, subject, and message you provide.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">2. Rate Limiting, Proxy IP &amp; CAPTCHA</h2>
          <p className="text-gray-400">
            Your real client IP address (resolved behind our hosting proxy) is used for per-IP and per-account rate limiting and consent logging. Anonymous scans may also use Cloudflare Turnstile to prevent automated abuse. SSRF callback logs expire and are purged after 30 days.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">3. Secrets Redaction &amp; Credentials</h2>
          <p className="text-gray-400">
            The JS Secrets Scanner masks detected credential values to at most their first 4 characters before saving or returning snippets. Raw full secrets are never stored. Outbound scanner requests strip authentication and cookie headers and never forward user credentials.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">4. Third-Party Services</h2>
          <p className="text-gray-400">
            Depending on which features you use, requests may query public certificate/DNS APIs (crt.sh, HackerTarget, Cloudflare/Google DNS-over-HTTPS), Cloudflare Turnstile, Hacker News Firebase API, Supabase for authentication/storage (when configured), and OpenRouter for AI chat (when configured).
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">5. Contact &amp; Deletion Requests</h2>
          <p className="text-gray-400">
            For privacy questions or data deletion requests, email{' '}
            <a href="mailto:pratikrathore200@gmail.com" className="text-cyber-cyan hover:underline">
              pratikrathore200@gmail.com
            </a>.
          </p>
        </section>
      </div>
    </div>
  );
}
