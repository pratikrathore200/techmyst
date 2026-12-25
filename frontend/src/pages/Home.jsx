import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Terminal, Shield, Cpu, Activity, ArrowRight, Zap, KeyRound, FileText } from 'lucide-react';
import PageMeta from '../components/PageMeta';

const QUICK_TOOLS = [
  {
    slug: 'headers-checker',
    shortName: 'Headers',
    label: 'Target URL for HTTP Headers Audit',
    placeholder: 'https://example.com',
    buttonText: 'Check Headers',
  },
  {
    slug: 'subdomain-enumerator',
    shortName: 'Subdomains',
    label: 'Root Domain for Passive Subdomain Enumeration',
    placeholder: 'example.com',
    buttonText: 'Enumerate Subdomains',
  },
  {
    slug: 'directory-fuzzer',
    shortName: 'Path Fuzzer',
    label: 'Base URL for Directory / Path Fuzzing',
    placeholder: 'https://example.com',
    buttonText: 'Fuzz Paths',
  },
  {
    slug: 'js-secrets-scanner',
    shortName: 'JS Secrets',
    label: 'Target URL for JavaScript Secrets Scan',
    placeholder: 'https://example.com',
    buttonText: 'Scan JS Secrets',
  },
];

const SAMPLE_REPORT_FINDINGS = [
  { header: 'Content-Security-Policy', status: 'unsafe', note: 'Missing CSP header increases XSS exposure.' },
  { header: 'Strict-Transport-Security', status: 'warning', note: 'HSTS header not set on HTTPS response.' },
  { header: 'X-Frame-Options', status: 'unsafe', note: 'Missing clickjacking protection.' },
  { header: 'X-Content-Type-Options', status: 'secure', note: 'Set to nosniff.' },
];

export default function Home() {
  const [target, setTarget] = useState('');
  const [selectedSlug, setSelectedSlug] = useState('headers-checker');
  const [stats, setStats] = useState(null);
  const [fuzzerEnabled, setFuzzerEnabled] = useState(false);
  const navigate = useNavigate();

  const activeTool = QUICK_TOOLS.find((t) => t.slug === selectedSlug) || QUICK_TOOLS[0];

  useEffect(() => {
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const loadStats = async () => {
      try {
        const res = await fetch(`${baseUrl}/api/stats`);
        if (!res.ok) return;
        const data = await res.json();
        if (data.success && data.stats) {
          setStats(data.stats);
        }
      } catch {
        // Leave stats null when backend is unreachable rather than showing fake counts
      }
    };
    const loadHealth = async () => {
      try {
        const res = await fetch(`${baseUrl}/api/health`);
        if (!res.ok) return;
        const data = await res.json();
        setFuzzerEnabled(Boolean(data.fuzzer_enabled));
      } catch {
        setFuzzerEnabled(false);
      }
    };
    loadStats();
    loadHealth();
  }, []);

  const handleQuickScan = (e) => {
    e.preventDefault();
    if (!target.trim()) return;
    navigate(`/tools/${selectedSlug}?target=${encodeURIComponent(target.trim())}`);
  };

  const features = [
    {
      icon: <Shield className="h-6 w-6 text-cyber-cyan" />,
      title: 'Headers Checker',
      desc: 'Audit HTTP response security headers including CSP, HSTS, X-Frame-Options, and server version headers.',
      slug: 'headers-checker',
    },
    {
      icon: <Zap className="h-6 w-6 text-cyber-purple" />,
      title: 'Subdomain Enumerator',
      desc: 'Passive subdomain lookup using crt.sh certificate transparency logs and HackerTarget hostsearch.',
      slug: 'subdomain-enumerator',
    },
    {
      icon: <Cpu className="h-6 w-6 text-cyber-pink" />,
      title: 'Directory/Path Fuzzer',
      desc: 'Checks common configuration, backup, and admin paths with wildcard 404 baseline filtering.',
      slug: 'directory-fuzzer',
    },
    {
      icon: <KeyRound className="h-6 w-6 text-cyber-green" />,
      title: 'JS Secrets Scanner',
      desc: 'Parses linked JavaScript files from a page and flags credential patterns with masked previews.',
      slug: 'js-secrets-scanner',
    },
  ];

  const formatStat = (value) => (stats && typeof value === 'number' ? value.toLocaleString() : '—');

  return (
    <div className="space-y-16 py-12 sm:py-20 font-sans">
      <PageMeta
        title="Security Scanners & Dev Tools"
        description="Defensive web security scanners, curated developer tools, and diagnostic resources."
        path="/"
      />

      {/* Hero Section */}
      <section className="mx-auto max-w-5xl text-center space-y-6 px-4">
        <div className="inline-flex items-center gap-1.5 rounded-full border border-cyber-cyan/30 bg-cyber-cyan/5 px-3 py-1 font-mono text-xs text-cyber-cyan shadow-neon-cyan">
          <Activity className="h-3.5 w-3.5 animate-pulse" />
          <span>TECH × DESIGN × CODE: DEFENSIVE AUDITING</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white uppercase leading-tight">
          Audit &amp; Secure <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyber-purple via-cyber-pink to-cyber-cyan animate-glow">
            Your Applications
          </span>
        </h1>

        <p className="mx-auto max-w-2xl text-gray-400 text-sm sm:text-base leading-relaxed">
          TechMyst provides defensive web security scanners and curated developer utilities for self-taught builders and security researchers.
        </p>

        {/* Quick Scan Input with Tool Selector */}
        <form onSubmit={handleQuickScan} className="mx-auto max-w-2xl mt-8 space-y-3 text-left">
          <div className="flex flex-wrap justify-center gap-2 font-mono text-[11px]">
            {QUICK_TOOLS.filter((t) => fuzzerEnabled || t.slug !== 'directory-fuzzer').map((tool) => (
              <button
                key={tool.slug}
                type="button"
                onClick={() => setSelectedSlug(tool.slug)}
                className={`rounded px-3 py-1 border transition-colors ${
                  selectedSlug === tool.slug
                    ? 'border-cyber-cyan bg-cyber-cyan/15 text-cyber-cyan font-bold'
                    : 'border-gray-800 bg-gray-950/50 text-gray-400 hover:text-white'
                }`}
              >
                {tool.shortName}
              </button>
            ))}
          </div>

          <div>
            <label htmlFor="quick-scan-target" className="block font-mono text-[11px] text-gray-400 mb-1.5 px-1">
              {activeTool.label}
            </label>
            <div className="flex flex-col sm:flex-row gap-3 rounded p-2 border border-gray-800 bg-cyber-card shadow-lg backdrop-blur">
              <div className="flex-1 flex items-center gap-2 px-3 py-2 bg-black/40 rounded border border-gray-900 focus-within:border-cyber-cyan transition-colors">
                <Terminal className="h-4 w-4 text-cyber-cyan shrink-0" />
                <input
                  id="quick-scan-target"
                  type="text"
                  placeholder={activeTool.placeholder}
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                  className="w-full bg-transparent text-sm text-white placeholder-gray-600 focus:outline-none font-mono"
                />
              </div>
              <button
                type="submit"
                className="rounded bg-cyber-cyan px-6 py-3 font-mono text-xs font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/80 transition-all flex items-center justify-center gap-1.5 shrink-0"
              >
                {activeTool.buttonText}
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
          <p className="text-center text-[10px] text-gray-500 font-mono">
            *No sign-up required for public scans. Rate-limited to 5 scan requests per minute per IP.
          </p>
        </form>
      </section>

      {/* Live Stats Strip (from /api/stats, no fabricated numbers) */}
      <section className="mx-auto max-w-7xl px-4">
        <div className="grid grid-cols-2 gap-4 rounded border border-gray-800/40 bg-gray-950/40 p-6 sm:grid-cols-4 text-center font-mono">
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-cyan">{formatStat(stats?.total_scans)}</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Scans Logged</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-purple">{formatStat(stats?.completed_scans)}</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Completed Audits</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-pink">{formatStat(stats?.native_scanners)}</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Native Scanners</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-green">{formatStat(stats?.tools_indexed)}</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Tools Indexed</div>
          </div>
        </div>
      </section>

      {/* Featured Native Scanners (All 4 Primary Tools) */}
      <section className="mx-auto max-w-7xl px-4 space-y-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4">
          <div>
            <h2 className="text-xl sm:text-2xl font-bold text-white uppercase">Native Scanning Engines</h2>
            <p className="text-xs text-gray-500 font-mono mt-1">PASSIVE &amp; DIAGNOSTIC SCANNERS EXECUTED ON OUR FASTAPI BACKEND</p>
          </div>
          <Link
            to="/tools"
            className="flex items-center gap-1 text-xs font-mono text-cyber-cyan hover:underline"
          >
            Explore Platform Suite
            <ArrowRight className="h-3 w-3" />
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feat) => (
            <div
              key={feat.slug}
              className="flex flex-col justify-between rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-cyan transition-all"
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="flex h-12 w-12 items-center justify-center rounded bg-gray-900 border border-gray-800">
                    {feat.icon}
                  </span>
                  {feat.slug === 'directory-fuzzer' && !fuzzerEnabled && (
                    <span className="rounded border border-cyber-purple/40 bg-cyber-purple/10 px-2 py-0.5 font-mono text-[9px] font-bold uppercase text-cyber-purple">
                      Coming soon
                    </span>
                  )}
                </div>
                <h3 className="text-lg font-bold text-white">{feat.title}</h3>
                <p className="text-xs text-gray-400 leading-relaxed">{feat.desc}</p>
              </div>
              <Link
                to={`/tools/${feat.slug}`}
                className="mt-6 inline-flex items-center gap-1.5 text-xs font-mono font-semibold text-cyber-cyan hover:underline"
              >
                Launch Scanner
                <ArrowRight className="h-3 w-3" />
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* Sample Report Preview */}
      <section className="mx-auto max-w-5xl px-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-cyber-cyan" />
            <h2 className="text-lg sm:text-xl font-bold text-white uppercase">Sample Report Preview</h2>
          </div>
          <span className="rounded border border-cyber-pink/40 bg-cyber-pink/10 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase tracking-wider text-cyber-pink">
            Sample Output (Demo)
          </span>
        </div>

        <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel font-mono text-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-900 pb-3">
            <div>
              <div className="text-[10px] text-gray-500 uppercase">Sample Target</div>
              <div className="text-white font-bold">https://example.com/ (Headers Checker)</div>
            </div>
            <div className="flex items-center gap-3">
              <span className="rounded border border-cyber-cyan/30 bg-cyber-cyan/10 px-2.5 py-1 text-cyber-cyan font-bold">
                Sample Score: 45/100 (Grade: F)
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {SAMPLE_REPORT_FINDINGS.map((item) => {
              const badgeStyle =
                item.status === 'secure'
                  ? 'text-cyber-green border-cyber-green/30 bg-cyber-green/10'
                  : item.status === 'warning'
                    ? 'text-cyber-pink border-cyber-pink/30 bg-cyber-pink/10'
                    : 'text-cyber-red border-cyber-red/30 bg-cyber-red/10';
              return (
                <div key={item.header} className="rounded border border-gray-800/80 bg-black/30 p-3 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-gray-200 font-bold">{item.header}</span>
                    <span className={`rounded border px-1.5 py-0.5 text-[9px] uppercase ${badgeStyle}`}>
                      {item.status}
                    </span>
                  </div>
                  <p className="text-[11px] text-gray-400">{item.note}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* CTA Box */}
      <section className="mx-auto max-w-5xl px-4">
        <div className="relative rounded-lg border border-cyber-purple/20 bg-cyber-purple/5 p-8 sm:p-12 text-center space-y-6 overflow-hidden glass-panel neon-border-purple">
          <div className="absolute top-0 right-0 w-48 h-48 bg-cyber-purple/10 rounded-full blur-3xl -z-10" />

          <h2 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-wide">
            Looking for Pro workflows &amp; PDF reports?
          </h2>
          <p className="mx-auto max-w-xl text-gray-400 text-xs sm:text-sm">
            Verified-domain scanning history, PDF exports, and programmatic API keys are in development. Join the Pro waitlist or explore free scanners today.
          </p>

          <div className="flex flex-wrap justify-center gap-4 pt-2">
            <Link
              to="/pricing"
              className="rounded bg-cyber-purple px-6 py-2.5 font-mono text-xs font-bold text-white shadow-neon-purple hover:bg-cyber-purple/80 transition-all"
            >
              View Plans &amp; Waitlist
            </Link>
            <Link
              to="/tools"
              className="rounded border border-gray-800 bg-gray-950/40 px-6 py-2.5 font-mono text-xs font-bold text-gray-300 hover:text-white transition-all"
            >
              Browse Tools
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
