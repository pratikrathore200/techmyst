import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Clock, Terminal, Zap, Flame, Globe, Mail, Loader, CheckCircle } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Pricing() {
  const [waitlistEmail, setWaitlistEmail] = useState('');
  const [waitlistPlan, setWaitlistPlan] = useState('pro');
  const [submitting, setSubmitting] = useState(false);
  const [waitlistResult, setWaitlistResult] = useState(null);
  const [waitlistError, setWaitlistError] = useState('');

  const tiers = [
    {
      name: 'Free Terminal',
      price: '₹0',
      period: 'available now',
      desc: 'Public defensive checks available today with IP-based rate limiting.',
      features: [
        { text: 'Headers Checker, Subdomain Enum, Path Fuzzer, JS Secrets & CORS Checker', available: true },
        { text: '5 scan requests per minute per IP', available: true },
        { text: 'JSON report export', available: true },
        { text: 'Logged-in scan history (when Supabase auth is enabled)', available: true },
      ],
      icon: <Terminal className="h-5 w-5 text-gray-400" />,
      tierSlug: 'free',
      borderClass: 'border-gray-850 bg-cyber-card',
    },
    {
      name: 'Pro Auditor',
      price: '₹349',
      period: 'month (planned)',
      desc: 'Upcoming tier for security researchers and developers.',
      features: [
        { text: 'Higher scan rate limits', available: false },
        { text: 'Verified-domain active scan workflows', available: false },
        { text: 'PDF report export & Hinglish remediation tips', available: false },
        { text: 'Developer API key generation', available: false },
        { text: 'Extended scan history retention', available: false },
      ],
      icon: <Zap className="h-5 w-5 text-cyber-cyan" />,
      tierSlug: 'pro',
      borderClass: 'border-cyber-cyan/35 bg-cyber-cyan/5 shadow-xl glass-panel neon-border-cyan',
    },
    {
      name: 'Team Command',
      price: '₹999',
      period: 'month (planned)',
      desc: 'Upcoming tier for small engineering and security teams.',
      features: [
        { text: 'Shared team workspace', available: false },
        { text: 'Scheduled background audits', available: false },
        { text: 'Team API access & webhooks', available: false },
        { text: 'Priority support', available: false },
      ],
      icon: <Flame className="h-5 w-5 text-cyber-purple" />,
      tierSlug: 'team',
      borderClass: 'border-cyber-purple/20 bg-cyber-purple/5 glass-panel neon-border-purple',
    },
  ];

  const handleJoinWaitlist = async (e) => {
    e.preventDefault();
    if (!waitlistEmail.trim()) return;

    setSubmitting(true);
    setWaitlistError('');
    setWaitlistResult(null);

    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/waitlist`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: waitlistEmail.trim(), plan: waitlistPlan }),
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || 'Could not register waitlist email.');
      }
      setWaitlistResult(data.message);
      if (!data.already_registered) {
        setWaitlistEmail('');
      }
    } catch (err) {
      setWaitlistError(err.message || 'Failed to join waitlist. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-16 space-y-12 font-sans">
      <PageMeta
        title="Pricing"
        description="TechMyst plans and upcoming Pro features waitlist."
        path="/pricing"
      />

      {/* Title */}
      <div className="text-center space-y-3">
        <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">PLATFORM_PLANS</span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white uppercase tracking-tight">Transparent Pricing &amp; Roadmap</h1>
        <p className="mx-auto max-w-lg text-gray-400 text-xs sm:text-sm">
          Public scanners are free to use right now. Paid tiers are in development — join the waitlist below to be notified when Razorpay checkout launches.
        </p>
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {tiers.map((t) => (
          <div
            key={t.tierSlug}
            className={`flex flex-col justify-between rounded p-8 border ${t.borderClass}`}
          >
            <div className="space-y-6">
              <div className="flex justify-between items-center border-b border-gray-900 pb-4">
                <div>
                  <h3 className="font-bold text-white text-lg tracking-wide">{t.name}</h3>
                  <p className="text-[10px] text-gray-500 font-mono mt-0.5">{t.desc}</p>
                </div>
                <span className="flex h-9 w-9 items-center justify-center rounded bg-gray-900 border border-gray-800">
                  {t.icon}
                </span>
              </div>

              <div className="flex items-baseline">
                <span className="text-3xl font-extrabold text-white">{t.price}</span>
                <span className="text-gray-500 text-xs font-mono ml-1">/ {t.period}</span>
              </div>

              <ul className="space-y-3 text-xs text-gray-400 font-mono">
                {t.features.map((feat, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    {feat.available ? (
                      <Check className="h-4 w-4 text-cyber-green shrink-0 mt-0.5" />
                    ) : (
                      <Clock className="h-4 w-4 text-cyber-purple shrink-0 mt-0.5" />
                    )}
                    <span className="flex-1">
                      {feat.text}
                      {!feat.available && (
                        <span className="ml-2 inline-block rounded border border-cyber-purple/30 bg-cyber-purple/10 px-1.5 py-0.5 text-[9px] text-cyber-purple uppercase">
                          Coming soon
                        </span>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            {t.tierSlug === 'free' ? (
              <Link
                to="/tools"
                className="w-full text-center rounded py-2.5 mt-8 font-mono text-xs font-bold border border-cyber-cyan/40 text-cyber-cyan hover:bg-cyber-cyan/10 transition-all"
              >
                Use Free Tools Now
              </Link>
            ) : (
              <a
                href="#waitlist"
                onClick={() => setWaitlistPlan(t.tierSlug)}
                className={`w-full text-center rounded py-2.5 mt-8 font-mono text-xs font-bold transition-all ${
                  t.tierSlug === 'pro'
                    ? 'bg-cyber-cyan text-black shadow-neon-cyan hover:bg-cyber-cyan/90'
                    : 'bg-cyber-purple text-white shadow-neon-purple hover:bg-cyber-purple/85'
                }`}
              >
                Join {t.tierSlug === 'pro' ? 'Pro' : 'Team'} Waitlist
              </a>
            )}
          </div>
        ))}
      </div>

      {/* Waitlist Form */}
      <div id="waitlist" className="mx-auto max-w-2xl rounded border border-cyber-cyan/30 bg-cyber-card p-6 sm:p-8 glass-panel neon-border-cyan space-y-4">
        <div className="space-y-1">
          <span className="font-mono text-[10px] text-cyber-cyan uppercase tracking-widest font-bold">WAITLIST_ACCESS</span>
          <h2 className="text-xl font-bold text-white uppercase">Join the Pro / Team Waitlist</h2>
          <p className="text-xs text-gray-400">
            Billing is not live yet. Leave your email and we will notify you when Pro/Team accounts open.
          </p>
        </div>

        <form onSubmit={handleJoinWaitlist} className="flex flex-col sm:flex-row gap-3 font-mono text-xs">
          <div className="flex-1 flex items-center gap-2 rounded border border-gray-800 bg-black/40 px-3 py-2.5 focus-within:border-cyber-cyan">
            <Mail className="h-4 w-4 text-cyber-cyan shrink-0" />
            <input
              type="email"
              required
              placeholder="you@example.com"
              value={waitlistEmail}
              onChange={(e) => setWaitlistEmail(e.target.value)}
              disabled={submitting}
              className="w-full bg-transparent text-white placeholder-gray-600 focus:outline-none"
            />
          </div>
          <select
            value={waitlistPlan}
            onChange={(e) => setWaitlistPlan(e.target.value)}
            aria-label="Interested plan"
            className="rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-gray-300 focus:border-cyber-cyan focus:outline-none"
          >
            <option value="pro" className="bg-[#070b13]">Pro (₹349/mo planned)</option>
            <option value="team" className="bg-[#070b13]">Team (₹999/mo planned)</option>
          </select>
          <button
            type="submit"
            disabled={submitting}
            className="rounded bg-cyber-cyan px-5 py-2.5 font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/85 disabled:opacity-50 flex items-center justify-center gap-1.5 shrink-0"
          >
            {submitting && <Loader className="h-3.5 w-3.5 animate-spin" />}
            Join Waitlist
          </button>
        </form>

        {waitlistError && <p className="text-xs font-mono text-cyber-red">{waitlistError}</p>}
        {waitlistResult && (
          <p className="text-xs font-mono text-cyber-green flex items-center gap-1.5">
            <CheckCircle className="h-4 w-4 shrink-0" />
            {waitlistResult}
          </p>
        )}
      </div>

      {/* Honest Payment Info Strip */}
      <div className="mx-auto max-w-4xl border border-gray-800 bg-gray-950/40 p-4 rounded flex items-center justify-center gap-3 font-mono text-[10px] text-gray-500">
        <Globe className="h-4 w-4 text-cyber-cyan shrink-0" />
        <span>PLANNED BILLING: RAZORPAY INR CHECKOUT WITH UPI (GPAY, PHONEPE, PAYTM) AND CARDS — NOT YET ACTIVE.</span>
      </div>
    </div>
  );
}
