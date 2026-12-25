import React from 'react';
import PageMeta from '../components/PageMeta';

export default function Terms() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-8 font-sans">
      <PageMeta
        title="Terms & Acceptable Use"
        description="Terms of service, domain verification rules, and acceptable use policy for TechMyst security scanners."
        path="/terms"
      />

      <div className="space-y-2 border-b border-gray-800 pb-6">
        <span className="text-[10px] font-mono text-cyber-purple tracking-widest font-bold">LEGAL // TERMS_AND_AUP</span>
        <h1 className="text-3xl font-extrabold text-white uppercase tracking-tight">Terms &amp; Acceptable Use</h1>
        <p className="text-xs font-mono text-gray-500">Effective Date: 2026</p>
      </div>

      <div className="space-y-6 text-xs sm:text-sm text-gray-300 leading-relaxed">
        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">1. Authorized Testing &amp; Logged Consent</h2>
          <p className="text-gray-400">
            You may use TechMyst scanners only against domains, URLs, and infrastructure that you own or have explicit written authorization from the owner to test. Every scan requires checking the authorization confirmation box; your confirmation timestamp and IP address are logged.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">2. Passive vs. Active Scanners</h2>
          <ul className="list-disc pl-5 space-y-1 text-gray-400">
            <li>
              <strong>Passive tools</strong> (Headers Checker, Subdomain Enumerator, CORS Checker) may be run against public HTTP/HTTPS targets on ports 80 and 443. Subdomain enumeration uses passive public sources only (no brute-forcing).
            </li>
            <li>
              <strong>Active tools</strong> (JS Secrets Scanner, and Directory/Path Fuzzer when enabled) require a logged-in account and verified domain ownership via a DNS TXT record or <code>/.well-known/techmyst-verify.txt</code> file. Active scanners do not follow redirects to different hosts.
            </li>
            <li>
              When enabled, Directory/Path Fuzzer is capped at 200 total requests per scan (including wildcard probes), max 3 concurrent requests, and a 250 ms inter-request delay.
            </li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">3. Technical Safety Limits &amp; Prohibited Conduct</h2>
          <ul className="list-disc pl-5 space-y-1 text-gray-400">
            <li>All outbound fetches enforce SSRF protections (ports 80/443 only, private/loopback/link-local/CGNAT/reserved IPv4 &amp; IPv6 blocking, IP-pinned connections, max 3 redirects, 2 MB response cap, and strict timeouts).</li>
            <li>Attempting to bypass rate limits, CAPTCHA checks, domain verification, or SSRF protections is prohibited.</li>
            <li>Using TechMyst for denial-of-service traffic, credential stuffing, or unauthorized probing is strictly prohibited.</li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">4. No Warranty</h2>
          <p className="text-gray-400">
            TechMyst is provided on an "as-is" and "as-available" basis without warranties of any kind. Scan results are informational diagnostics and do not constitute a guarantee of security or compliance.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">5. Abuse &amp; Support Contact</h2>
          <p className="text-gray-400">
            To report abuse or ask questions about these terms, contact{' '}
            <a href="mailto:pratikrathore200@gmail.com" className="text-cyber-cyan hover:underline">
              pratikrathore200@gmail.com
            </a>.
          </p>
        </section>
      </div>
    </div>
  );
}
