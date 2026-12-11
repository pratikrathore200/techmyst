import React from 'react';
import PageMeta from '../components/PageMeta';

export default function Privacy() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-8 font-sans">
      <PageMeta
        title="Privacy Policy"
        description="TechMyst Privacy Policy describing what scan, contact, and waitlist data is stored."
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
            When you submit a scan target, TechMyst stores the target URL or domain, scan status, and masked scan output in our backend database so you can retrieve the result.
          </p>
          <p className="text-gray-400">
            When you submit the contact form or Pro waitlist form, we store the name, email address, subject, and message you provide.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">2. Rate Limiting &amp; Security Logs</h2>
          <p className="text-gray-400">
            Your IP address is processed in memory for rate limiting and abuse prevention on scan, contact, waitlist, and callback endpoints. SSRF callback logs expire and are purged after 30 days.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">3. Secrets Redaction</h2>
          <p className="text-gray-400">
            The JS Secrets Scanner masks detected credential values to at most their first 4 characters before saving or returning snippets. Raw full secrets are never stored.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">4. Third-Party Services</h2>
          <p className="text-gray-400">
            Depending on which features you use, requests may query public certificate/DNS APIs (crt.sh, HackerTarget), Hacker News Firebase API, Supabase for authentication/storage (when configured), and OpenRouter for AI chat (when configured).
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
