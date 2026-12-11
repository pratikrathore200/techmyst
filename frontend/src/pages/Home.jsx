import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Terminal, Shield, Cpu, Activity, ArrowRight, Zap, Code, HelpCircle } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Home() {
  const [target, setTarget] = useState('');
  const navigate = useNavigate();

  const handleQuickScan = (e) => {
    e.preventDefault();
    if (!target.trim()) return;
    // Route to headers checker with target as a query parameter
    navigate(`/tools/headers-checker?target=${encodeURIComponent(target)}`);
  };

  const features = [
    {
      icon: <Shield className="h-6 w-6 text-cyber-cyan" />,
      title: "Headers Checker",
      desc: "Instant HTTP response header auditing. Grades CSP, HSTS, X-Frame-Options, and identifies version disclosure leaks.",
      slug: "headers-checker"
    },
    {
      icon: <Zap className="h-6 w-6 text-cyber-purple" />,
      title: "Subdomain Enumerator",
      desc: "Passive DNS and certificate log scraper to find exposed environments and subdomains without active noise.",
      slug: "subdomain-enumerator"
    },
    {
      icon: <Cpu className="h-6 w-6 text-cyber-pink" />,
      title: "Directory/Path Fuzzer",
      desc: "High-speed directory scanner testing configuration backups, admin paths, and git endpoints with smart 404 filters.",
      slug: "directory-fuzzer"
    }
  ];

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
          <span>TECH × DESIGN × CODE: SECURE AUDITING</span>
        </div>
        
        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white uppercase leading-tight">
          Audit & Secure <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyber-purple via-cyber-pink to-cyber-cyan animate-glow">
            Your Applications
          </span>
        </h1>
        
        <p className="mx-auto max-w-2xl text-gray-400 text-sm sm:text-base leading-relaxed">
          TechMyst provides professional-grade security scanners, network utility tools, and diagnostic resources for self-taught developers, hunters, and teams.
        </p>

        {/* Quick Scan Input */}
        <form onSubmit={handleQuickScan} className="mx-auto max-w-2xl mt-8">
          <div className="flex flex-col sm:flex-row gap-3 rounded p-2 border border-gray-800 bg-cyber-card shadow-lg backdrop-blur">
            <div className="flex-1 flex items-center gap-2 px-3 py-2 bg-black/40 rounded border border-gray-900 focus-within:border-cyber-cyan transition-colors">
              <Terminal className="h-4 w-4 text-cyber-cyan" />
              <input
                type="text"
                placeholder="Enter domain or URL (e.g. example.com) for a free Headers Check"
                value={target}
                onChange={(e) => setTarget(e.target.value)}
                className="w-full bg-transparent text-sm text-white placeholder-gray-600 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="rounded bg-cyber-cyan px-6 py-3 font-mono text-xs font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/80 transition-all flex items-center justify-center gap-1.5"
            >
              Analyze Target
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          <p className="mt-2.5 text-[10px] text-gray-500 font-mono">
            *No sign-up required for your first audit scan.
          </p>
        </form>
      </section>

      {/* Stats Strip */}
      <section className="mx-auto max-w-7xl px-4">
        <div className="grid grid-cols-2 gap-4 rounded border border-gray-800/40 bg-gray-950/40 p-6 sm:grid-cols-4 text-center font-mono">
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-cyan">142,501+</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Audit Scans Run</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-purple">8,412</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Tools Curated</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-pink">94.8%</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Detection Rate</div>
          </div>
          <div>
            <div className="text-xl sm:text-2xl font-bold text-cyber-green">100%</div>
            <div className="text-[10px] text-gray-500 uppercase tracking-widest mt-1">Safe Execution</div>
          </div>
        </div>
      </section>

      {/* Featured Native Scanners */}
      <section className="mx-auto max-w-7xl px-4 space-y-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4">
          <div>
            <h2 className="text-xl sm:text-2xl font-bold text-white uppercase">Native Scanning Engines</h2>
            <p className="text-xs text-gray-500 font-mono mt-1">REAL-TIME DIAGNOSTIC APPLICATIONS INJECTED DIRECTLY INTO YOUR WORKFLOW</p>
          </div>
          <Link
            to="/tools"
            className="flex items-center gap-1 text-xs font-mono text-cyber-cyan hover:underline"
          >
            Explore Platform Suite
            <ArrowRight className="h-3 w-3" />
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          {features.map((feat) => (
            <div
              key={feat.slug}
              className="flex flex-col justify-between rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-cyan transition-all"
            >
              <div className="space-y-4">
                <span className="flex h-12 w-12 items-center justify-center rounded bg-gray-900 border border-gray-800">
                  {feat.icon}
                </span>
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

      {/* CTA Box */}
      <section className="mx-auto max-w-5xl px-4">
        <div className="relative rounded-lg border border-cyber-purple/20 bg-cyber-purple/5 p-8 sm:p-12 text-center space-y-6 overflow-hidden glass-panel neon-border-purple">
          <div className="absolute top-0 right-0 w-48 h-48 bg-cyber-purple/10 rounded-full blur-3xl -z-10" />
          
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-wide">
            Want programatic access to TechMyst scanners?
          </h2>
          <p className="mx-auto max-w-xl text-gray-400 text-xs sm:text-sm">
            Upgrade to a Pro membership to unlock API Key generation, scheduled cron scans, and export detailed PDF/JSON reports for your logs.
          </p>
          
          <div className="flex flex-wrap justify-center gap-4 pt-2">
            <Link
              to="/pricing"
              className="rounded bg-cyber-purple px-6 py-2.5 font-mono text-xs font-bold text-white shadow-neon-purple hover:bg-cyber-purple/80 transition-all"
            >
              View Pricing Tiers
            </Link>
            <Link
              to="/signup"
              className="rounded border border-gray-800 bg-gray-950/40 px-6 py-2.5 font-mono text-xs font-bold text-gray-300 hover:text-white transition-all"
            >
              Create Account
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
