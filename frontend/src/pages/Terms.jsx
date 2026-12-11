import React from 'react';
import PageMeta from '../components/PageMeta';

export default function Terms() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-8 font-sans">
      <PageMeta
        title="Terms & Acceptable Use"
        description="Terms of service and acceptable use policy for TechMyst security scanners."
        path="/terms"
      />

      <div className="space-y-2 border-b border-gray-800 pb-6">
        <span className="text-[10px] font-mono text-cyber-purple tracking-widest font-bold">LEGAL // TERMS_AND_AUP</span>
        <h1 className="text-3xl font-extrabold text-white uppercase tracking-tight">Terms &amp; Acceptable Use</h1>
        <p className="text-xs font-mono text-gray-500">Effective Date: 2026</p>
      </div>

      <div className="space-y-6 text-xs sm:text-sm text-gray-300 leading-relaxed">
        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">1. Authorized Testing Only</h2>
          <p className="text-gray-400">
            You may use TechMyst scanners only against domains, URLs, and infrastructure that you own or have explicit written authorization from the owner to test. Unauthorized scanning or probing of third-party systems is strictly prohibited.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">2. Prohibited Conduct</h2>
          <ul className="list-disc pl-5 space-y-1 text-gray-400">
            <li>Attempting to bypass rate limits, SSRF protections, or internal network blocks.</li>
            <li>Using TechMyst to conduct denial-of-service traffic, credential stuffing, or automated exploitation.</li>
            <li>Scanning private, loopback, link-local, or cloud metadata addresses.</li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">3. No Warranty</h2>
          <p className="text-gray-400">
            TechMyst is provided on an "as-is" and "as-available" basis without warranties of any kind. Scan results are informational diagnostics and do not constitute a guarantee of security or compliance.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-bold text-white font-mono uppercase">4. Abuse &amp; Support Contact</h2>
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
