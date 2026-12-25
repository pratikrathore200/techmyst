import React, { useState, useEffect, useRef } from 'react';
import { useParams, useSearchParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import ScannerTerminal from '../components/ScannerTerminal';
import PageMeta from '../components/PageMeta';
import { Terminal, Shield, Play, Copy, RefreshCw, Check, AlertTriangle, Eye, ArrowLeft, Download, ShieldAlert, Cpu } from 'lucide-react';
import confetti from 'canvas-confetti';

const SCANNER_DETAILS = {
  "headers-checker": {
    name: "Headers Checker",
    desc: "Audit HTTP response security headers for missing security controls (CSP, HSTS, XFO, etc.).",
    placeholder: "https://example.com"
  },
  "subdomain-enumerator": {
    name: "Subdomain Enumerator",
    desc: "Retrieve passive subdomains matching a target domain from crt.sh certificate logs and HackerTarget.",
    placeholder: "example.com"
  },
  "directory-fuzzer": {
    name: "Path Fuzzer",
    desc: "Check for active configuration files, admin endpoints, and sensitive directories.",
    placeholder: "https://example.com"
  },
  "js-secrets-scanner": {
    name: "JS Secrets Scanner",
    desc: "Scan Javascript source files for exposed keys, credentials, and configuration values.",
    placeholder: "https://example.com"
  },
  "cors-checker": {
    name: "CORS Checker",
    desc: "Evaluate Cross-Origin Resource Sharing header policies for origin reflections and credential leaks.",
    placeholder: "https://example.com"
  },
  "ssrf-collaborator": {
    name: "SSRF Collaborator",
    desc: "Identify Server-Side Request Forgeries and outbound connections by listening on a private URL.",
    placeholder: ""
  }
};

export default function ScannerPage() {
  const { slug } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { token, user, isAuthConfigured } = useAuth();
  
  const details = SCANNER_DETAILS[slug];
  const isActiveTool = slug === 'js-secrets-scanner' || slug === 'directory-fuzzer';
  const turnstileSiteKey = import.meta.env.VITE_TURNSTILE_SITE_KEY || '';
  const [fuzzerEnabled, setFuzzerEnabled] = useState(false);

  // State for normal scanners
  const [target, setTarget] = useState('');
  const [authorizedConsent, setAuthorizedConsent] = useState(false);
  const [turnstileToken, setTurnstileToken] = useState('');
  const turnstileRef = useRef(null);
  const turnstileWidgetId = useRef(null);
  const [status, setStatus] = useState('idle'); // 'idle', 'queued', 'running', 'completed', 'failed'
  const [logs, setLogs] = useState([]);
  const [result, setResult] = useState(null);
  
  // State for SSRF Collaborator
  const [ssrfUrl, setSsrfUrl] = useState('');
  const [ssrfToken, setSsrfToken] = useState('');
  const [ssrfCallbacks, setSsrfCallbacks] = useState([]);
  const [generatingSsrf, setGeneratingSsrf] = useState(false);
  const [copied, setCopied] = useState(false);
  const [loadingCallbacks, setLoadingCallbacks] = useState(false);

  const pollScanStatus = (scanId) => {
    let lastStatus = 'queued';
    const interval = setInterval(async () => {
      try {
        const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/${scanId}/status`);
        const data = await response.json();

        if (!response.ok) {
          clearInterval(interval);
          setStatus('failed');
          setLogs(prev => [...prev, `[ERROR] ${data.detail || 'Failed to read scan status.'}`]);
          return;
        }

        if (data.status !== lastStatus) {
          lastStatus = data.status;
          if (data.status === 'running') {
            setStatus('running');
            setLogs(prev => [...prev, `[STATUS] Backend worker status: running`]);
          } else if (data.status === 'completed') {
            clearInterval(interval);
            setStatus('completed');
            setResult(data.result);
            setLogs(prev => [...prev, `[STATUS] Backend worker status: completed`]);
            confetti({ particleCount: 80, spread: 60, colors: ['#a855f7', '#06b6d4', '#ec4899'] });
          } else if (data.status === 'failed') {
            clearInterval(interval);
            setStatus('failed');
            setResult(data.result);
            setLogs(prev => [...prev, `[ERROR] Backend worker status: failed — ${data.result?.error || 'Unknown error'}`]);
          }
        }
      } catch (err) {
        clearInterval(interval);
        setStatus('failed');
        setLogs(prev => [...prev, `[ERROR] Polling failed: ${err.message || 'Connection to API server lost.'}`]);
      }
    }, 1500);
  };

  const triggerScan = async (scanTarget) => {
    const targetToScan = (scanTarget || target).trim();
    if (!targetToScan || !authorizedConsent) return;

    setStatus('queued');
    setResult(null);
    setLogs([`[QUEUED] Submitting target ${targetToScan} to /api/scan/${slug}...`]);

    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/${slug}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({
          target: targetToScan,
          authorized_consent: authorizedConsent,
          ...(turnstileToken ? { turnstile_token: turnstileToken } : {})
        })
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "API server rejected the scan job.");
      }

      const scanId = data.scan_id;
      setLogs(prev => [...prev, `[STATUS] Scan job ${scanId} queued (${data.status || 'queued'}).`]);
      pollScanStatus(scanId);
    } catch (err) {
      setStatus('failed');
      setLogs(prev => [...prev, `[ERROR] Failed to schedule scan: ${err.message}`]);
    } finally {
      if (window.turnstile && turnstileWidgetId.current !== null) {
        window.turnstile.reset(turnstileWidgetId.current);
        setTurnstileToken('');
      }
    }
  };

  const fetchSSRFHistory = async () => {
    if (!token) return;
    setLoadingCallbacks(true);
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/ssrf/history`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      const data = await response.json();
      if (data.success) {
        setSsrfCallbacks(data.callbacks);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingCallbacks(false);
    }
  };

  // Pre-fill target from ?target= query param (do not auto-submit without explicit consent)
  useEffect(() => {
    const qTarget = searchParams.get('target');
    if (qTarget && details && slug !== "ssrf-collaborator") {
      setTarget(qTarget);
    }
  }, [searchParams, slug, details]);

  // Render Cloudflare Turnstile widget for anonymous scans when VITE_TURNSTILE_SITE_KEY is set
  useEffect(() => {
    if (user || !turnstileSiteKey || slug === 'ssrf-collaborator') return;
    const renderWidget = () => {
      if (!window.turnstile || !turnstileRef.current) return;
      if (turnstileWidgetId.current !== null) {
        window.turnstile.remove(turnstileWidgetId.current);
      }
      turnstileWidgetId.current = window.turnstile.render(turnstileRef.current, {
        sitekey: turnstileSiteKey,
        theme: 'dark',
        callback: (t) => setTurnstileToken(t),
        'expired-callback': () => setTurnstileToken(''),
      });
    };

    if (window.turnstile) {
      renderWidget();
      return;
    }

    const scriptId = 'cf-turnstile-script';
    let script = document.getElementById(scriptId);
    if (!script) {
      script = document.createElement('script');
      script.id = scriptId;
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
    script.addEventListener('load', renderWidget);
    return () => {
      script.removeEventListener('load', renderWidget);
    };
  }, [user, turnstileSiteKey, slug]);

  // Load fuzzer feature flag when viewing directory-fuzzer
  useEffect(() => {
    if (slug !== 'directory-fuzzer') return;
    fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/health`)
      .then((res) => res.json())
      .then((data) => setFuzzerEnabled(Boolean(data.fuzzer_enabled)))
      .catch(() => setFuzzerEnabled(false));
  }, [slug]);

  // Load SSRF callbacks if collaborator is selected
  useEffect(() => {
    if (slug === 'ssrf-collaborator' && user) {
      fetchSSRFHistory();
    }
  }, [slug, user]);

  if (!details) {
    return (
      <div className="mx-auto max-w-xl py-20 text-center font-mono text-xs text-cyber-red">
        <PageMeta title="Scanner Not Found" path={`/tools/${slug || ''}`} />
        <ShieldAlert className="h-10 w-10 mx-auto mb-2" />
        AUDIT TERMINAL OR REGISTRY NOT RECOGNIZED.
      </div>
    );
  }

  // SSRF Collaborator Functions
  const generateSSRFUrl = async () => {
    if (!user) {
      navigate('/login');
      return;
    }
    setGeneratingSsrf(true);
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/ssrf/generate`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      const data = await response.json();
      if (data.success) {
        setSsrfUrl(data.callback_url);
        setSsrfToken(data.token);
        fetchSSRFHistory();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setGeneratingSsrf(false);
    }
  };

  const copyToClipboard = () => {
    navigator.clipboard.writeText(ssrfUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const exportReport = () => {
    if (!result) return;
    const jsonString = `data:text/json;charset=utf-8,${encodeURIComponent(JSON.stringify(result, null, 2))}`;
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", jsonString);
    downloadAnchor.setAttribute("download", `techmyst_${slug}_report.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 space-y-8 font-sans">
      <PageMeta
        title={details.name}
        description={details.desc}
        path={`/tools/${slug}`}
      />
      {/* Back button & Page info */}
      <div className="flex items-center gap-3">
        <Link to="/tools" className="rounded-full border border-gray-800 bg-gray-950 p-2 hover:bg-gray-900 transition-colors">
          <ArrowLeft className="h-4 w-4 text-gray-400" />
        </Link>
        <div>
          <span className="text-[10px] font-mono text-cyber-cyan tracking-wider font-semibold">⚡ NATIVE SHELL SERVICE</span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase">{details.name}</h1>
        </div>
      </div>

      <p className="text-gray-400 text-xs sm:text-sm max-w-2xl leading-relaxed">{details.desc}</p>

      {/* --- SSRF Collaborator Panel --- */}
      {slug === "ssrf-collaborator" ? (
        <div className="space-y-6">
          {!isAuthConfigured ? (
            <div className="rounded border border-cyber-red/20 bg-cyber-red/5 p-6 text-center font-mono text-xs text-gray-400 max-w-md mx-auto space-y-3">
              <Shield className="h-8 w-8 text-cyber-red mx-auto" />
              <p>SSRF Collaborator is disabled because user authentication (Supabase) is not configured on this deployment.</p>
            </div>
          ) : !user ? (
            <div className="rounded border border-cyber-purple/20 bg-cyber-purple/5 p-6 text-center font-mono text-xs text-gray-400 max-w-md mx-auto space-y-3">
              <Shield className="h-8 w-8 text-cyber-purple mx-auto animate-pulse" />
              <p>SSRF Collaborator logs are private. Log in to generate a callback listener URL.</p>
              <Link to="/login" className="inline-block rounded bg-cyber-purple px-4 py-2 font-bold text-white shadow-neon-purple">
                Authenticate Terminal
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-6">
              {/* Copy URL card */}
              <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple space-y-4">
                <h3 className="font-mono text-sm font-bold text-white uppercase">SSRF Callback Generator</h3>
                <p className="text-xs text-gray-400">
                  Click below to generate a unique HTTP endpoint. Insert it as URL fields in target apps. Any outbound HTTP requests will log here.
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={generateSSRFUrl}
                    disabled={generatingSsrf}
                    className="rounded bg-cyber-purple px-4 py-2.5 font-mono text-xs font-bold text-white shadow-neon-purple hover:bg-cyber-purple/85 disabled:opacity-50 transition-all flex items-center gap-1.5"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${generatingSsrf ? 'animate-spin' : ''}`} />
                    {ssrfUrl ? 'Regenerate Listener' : 'Generate Listener URL'}
                  </button>
                </div>
                {ssrfUrl && (
                  <div className="flex items-center justify-between gap-2 border border-gray-800 bg-black/40 p-2.5 rounded font-mono text-xs text-cyber-cyan">
                    <span className="truncate">{ssrfUrl}</span>
                    <button
                      onClick={copyToClipboard}
                      className="rounded border border-gray-800 bg-gray-900 p-1.5 text-gray-400 hover:text-white transition-colors flex items-center justify-center shrink-0"
                    >
                      {copied ? <Check className="h-3.5 w-3.5 text-cyber-green" /> : <Copy className="h-3.5 w-3.5" />}
                    </button>
                  </div>
                )}
              </div>

              {/* Callbacks table */}
              <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="font-mono text-sm font-bold text-white uppercase">Outbound Log Callbacks</h3>
                  <button
                    onClick={fetchSSRFHistory}
                    disabled={loadingCallbacks}
                    className="text-xs font-mono text-cyber-cyan hover:underline flex items-center gap-1"
                  >
                    <RefreshCw className={`h-3 w-3 ${loadingCallbacks ? 'animate-spin' : ''}`} />
                    Refresh Logs
                  </button>
                </div>
                
                {ssrfCallbacks.length === 0 ? (
                  <div className="py-12 border border-dashed border-gray-800 rounded text-center text-xs text-gray-500 font-mono">
                    NO CALL-BACKS DETECTED YET. LISTENING FOR CONNECTIONS...
                  </div>
                ) : (
                  <div className="overflow-x-auto border border-gray-800 rounded">
                    <table className="w-full text-left font-mono text-xs text-gray-400">
                      <thead className="bg-gray-900/60 text-gray-300 border-b border-gray-800">
                        <tr>
                          <th className="p-3">Source IP</th>
                          <th className="p-3">Method</th>
                          <th className="p-3">Logged At</th>
                          <th className="p-3 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800/40">
                        {ssrfCallbacks.map((cb, idx) => (
                          <tr key={idx} className="hover:bg-gray-900/10">
                            <td className="p-3 text-cyber-cyan">{cb.request_ip}</td>
                            <td className="p-3"><span className="rounded bg-gray-900 px-2 py-0.5 border border-gray-800">{cb.request_method}</span></td>
                            <td className="p-3">{new Date(cb.created_at).toLocaleString()}</td>
                            <td className="p-3 text-right">
                              <button
                                onClick={() => alert(`Headers:\n${JSON.stringify(cb.request_headers, null, 2)}\n\nBody:\n${cb.request_body || '[No Body]'}`)}
                                className="text-cyber-purple hover:underline text-[10px]"
                              >
                                View Payload
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ) : slug === 'directory-fuzzer' && !fuzzerEnabled ? (
        <div className="rounded border border-cyber-purple/30 bg-cyber-purple/5 p-8 text-center font-mono space-y-3">
          <span className="inline-block rounded border border-cyber-purple/40 bg-cyber-purple/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-cyber-purple">
            COMING SOON
          </span>
          <h2 className="text-lg font-bold text-white uppercase">Directory / Path Fuzzer</h2>
          <p className="text-xs text-gray-400 max-w-lg mx-auto leading-relaxed">
            This scanner is currently disabled by default while safety controls are rolled out. When enabled, it runs only on verified domains with a bounded built-in wordlist.
          </p>
        </div>
      ) : (
        /* --- Active Scanners Panel --- */
        <div className="space-y-8">
          {isActiveTool && (
            <div className="rounded border border-cyber-purple/30 bg-cyber-purple/5 p-4 font-mono text-xs text-gray-300 space-y-1.5">
              <div className="font-bold text-cyber-purple uppercase">Verified Domain Required</div>
              {!isAuthConfigured ? (
                <p className="text-gray-400">
                  Active scanners are currently disabled because Supabase authentication is not configured on this deployment.
                </p>
              ) : !user ? (
                <p className="text-gray-400">
                  Log in and verify domain ownership (DNS TXT or <code>/.well-known/techmyst-verify.txt</code>) in your{' '}
                  <Link to="/login" className="text-cyber-cyan hover:underline font-bold">
                    account
                  </Link>{' '}
                  to run this active scanner.
                </p>
              ) : (
                <p className="text-gray-400">
                  This active scanner runs only on domains verified for your account. Manage verified domains in your{' '}
                  <Link to="/dashboard" className="text-cyber-cyan hover:underline font-bold">
                    Dashboard
                  </Link>.
                </p>
              )}
            </div>
          )}

          {/* Target Input form */}
          <form
            onSubmit={(e) => { e.preventDefault(); triggerScan(); }}
            className="space-y-3 border border-gray-800 bg-cyber-card p-3 rounded glass-panel"
          >
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="flex-1 flex items-center gap-2 border border-gray-900 bg-black/40 rounded px-3 py-2.5 focus-within:border-cyber-cyan transition-colors">
                <Terminal className="h-4 w-4 text-cyber-cyan" />
                <input
                  type="text"
                  placeholder={`Target Domain/URL (e.g. ${details.placeholder})`}
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                  disabled={status === 'queued' || status === 'running'}
                  className="w-full bg-transparent focus:outline-none text-sm text-white font-mono placeholder-gray-600"
                />
              </div>
              <button
                type="submit"
                disabled={
                  status === 'queued' ||
                  status === 'running' ||
                  !target.trim() ||
                  !authorizedConsent ||
                  (!user && Boolean(turnstileSiteKey) && !turnstileToken)
                }
                className="rounded bg-cyber-cyan px-6 py-2.5 font-mono text-xs font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/80 disabled:opacity-50 transition-all flex items-center justify-center gap-1.5 shrink-0"
              >
                <Play className="h-3.5 w-3.5 fill-black" />
                RUN DIAGNOSTIC
              </button>
            </div>

            <label className="flex items-center gap-2 px-1 text-xs font-mono text-gray-300 cursor-pointer select-none">
              <input
                type="checkbox"
                required
                checked={authorizedConsent}
                onChange={(e) => setAuthorizedConsent(e.target.checked)}
                className="h-4 w-4 rounded border-gray-700 bg-black/60 accent-cyber-cyan"
              />
              <span>I own or am authorized to test this target</span>
            </label>

            {!user && turnstileSiteKey && (
              <div className="pt-1">
                <div ref={turnstileRef} />
              </div>
            )}
          </form>

          {/* Terminal Console */}
          {status !== 'idle' && (
            <ScannerTerminal status={status} target={target} logs={logs} result={result} />
          )}

          {/* --- Report Results (Render once complete) --- */}
          {status === 'completed' && result && (
            <div className="space-y-6 pt-6 border-t border-gray-800/80">
              <div className="flex justify-between items-center">
                <h2 className="text-xl font-bold text-white uppercase tracking-wider">Audit Diagnostic Report</h2>
                <div className="flex gap-2">
                  <button
                    onClick={exportReport}
                    className="flex items-center gap-1 rounded border border-gray-800 bg-gray-950 px-3.5 py-1.5 font-mono text-[10px] text-gray-400 hover:text-white hover:bg-gray-900 transition-colors"
                  >
                    <Download className="h-3 w-3" />
                    EXPORT JSON
                  </button>
                </div>
              </div>

              {/* A. Headers Checker Report */}
              {slug === "headers-checker" && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 font-mono text-xs">
                  {/* Score circle */}
                  <div className="rounded border border-gray-850 bg-cyber-card p-6 flex flex-col items-center justify-center text-center glass-panel">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px] mb-4">Overall Score</span>
                    <div className="relative flex items-center justify-center h-28 w-28 rounded-full border-4 border-cyber-cyan/20">
                      <div className="absolute inset-0 rounded-full border-4 border-cyber-cyan border-t-transparent shadow-neon-cyan animate-pulse-slow" />
                      <div className="text-center">
                        <span className="text-3xl font-extrabold text-white">{result.score}</span>
                        <span className="text-gray-500 text-[10px]">/100</span>
                      </div>
                    </div>
                    <div className="mt-4 text-sm font-bold text-cyber-cyan">Grade: {result.grade}</div>
                  </div>

                  {/* Headers List */}
                  <div className="md:col-span-2 rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px]">Header Audit Breakdown</span>
                    <div className="space-y-3.5">
                      {Object.entries(result.findings || {}).map(([hName, info]) => {
                        let statusColor = 'text-cyber-green border-cyber-green/20 bg-cyber-green/5';
                        if (info.status === 'unsafe') statusColor = 'text-cyber-red border-cyber-red/20 bg-cyber-red/5';
                        else if (info.status === 'warning') statusColor = 'text-cyber-pink border-cyber-pink/20 bg-cyber-pink/5';
                        
                        return (
                          <div key={hName} className="border-b border-gray-900 pb-3 last:border-0 last:pb-0 space-y-1">
                            <div className="flex justify-between items-center">
                              <span className="font-bold text-gray-300">{hName}</span>
                              <span className={`text-[9px] border rounded px-1.5 py-0.5 capitalize ${statusColor}`}>
                                {info.status}
                              </span>
                            </div>
                            {info.value && <p className="text-[10px] text-gray-500 truncate mt-0.5">Value: {info.value}</p>}
                            <p className="text-gray-400 text-[10px] leading-relaxed pt-0.5">{info.recommendation}</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}

              {/* B. Subdomain Enumerator Report */}
              {slug === "subdomain-enumerator" && (
                <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel font-mono text-xs space-y-4">
                  <div className="flex justify-between items-center border-b border-gray-900 pb-3">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px]">Discovered Subdomains ({result.count})</span>
                    <span className="text-[10px] text-cyber-cyan">Target: {result.target}</span>
                  </div>
                  {result.subdomains && result.subdomains.length > 0 ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                      {result.subdomains.map((sub, index) => (
                        <a
                          key={index}
                          href={`https://${sub}`}
                          target="_blank"
                          rel="noreferrer"
                          className="flex items-center justify-between border border-gray-800 bg-black/30 p-2 rounded hover:border-cyber-cyan transition-colors"
                        >
                          <span className="truncate text-gray-300">{sub}</span>
                        </a>
                      ))}
                    </div>
                  ) : (
                    <p className="py-6 text-center text-gray-500">No subdomains were found for this domain.</p>
                  )}
                </div>
              )}

              {/* C. Path Fuzzer Report */}
              {slug === "directory-fuzzer" && (
                <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel font-mono text-xs space-y-4">
                  <div className="flex justify-between items-center border-b border-gray-900 pb-3">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px]">Discovered Endpoints ({result.paths_found_count})</span>
                    <span className="text-[10px] text-gray-500">Scanned: {result.paths_scanned} paths</span>
                  </div>
                  {result.findings && result.findings.length > 0 ? (
                    <div className="overflow-x-auto border border-gray-800 rounded">
                      <table className="w-full text-left">
                        <thead className="bg-gray-900/60 text-gray-300 border-b border-gray-800">
                          <tr>
                            <th className="p-3">Discovered Path</th>
                            <th className="p-3">Status Code</th>
                            <th className="p-3">Content Size</th>
                            <th className="p-3">Content Type</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-800/40 text-gray-400">
                          {result.findings.map((f, idx) => {
                            let codeColor = 'text-cyber-green bg-cyber-green/5 border-cyber-green/20';
                            if (f.status_code >= 400) codeColor = 'text-cyber-pink bg-cyber-pink/5 border-cyber-pink/20';
                            else if (f.status_code >= 300) codeColor = 'text-cyber-cyan bg-cyber-cyan/5 border-cyber-cyan/20';

                            return (
                              <tr key={idx} className="hover:bg-gray-900/10">
                                <td className="p-3 text-white truncate max-w-xs">{f.path}</td>
                                <td className="p-3">
                                  <span className={`border rounded px-1.5 py-0.5 text-[10px] font-bold ${codeColor}`}>
                                    {f.status_code}
                                  </span>
                                </td>
                                <td className="p-3">{f.length} B</td>
                                <td className="p-3 text-gray-500 truncate max-w-[120px]">{f.content_type}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <p className="py-6 text-center text-gray-500">Fuzzing complete. No sensitive paths or configuration backups found.</p>
                  )}
                </div>
              )}

              {/* D. JS Secrets Scanner Report */}
              {slug === "js-secrets-scanner" && (
                <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel font-mono text-xs space-y-4">
                  <div className="flex justify-between items-center border-b border-gray-900 pb-3">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px]">Secrets Discovered ({result.findings_count})</span>
                    <span className="text-[10px] text-gray-500">Scanned {result.scripts_scanned_count} JS files</span>
                  </div>
                  {result.findings && result.findings.length > 0 ? (
                    <div className="space-y-4">
                      {result.findings.map((f, idx) => (
                        <div key={idx} className="border border-cyber-pink/20 bg-cyber-pink/5 p-4 rounded space-y-2.5">
                          <div className="flex justify-between items-center">
                            <span className="font-bold text-cyber-pink uppercase text-[10px] border border-cyber-pink/30 rounded px-1.5 py-0.5">
                              {f.type}
                            </span>
                            <span className="text-[10px] text-gray-500 truncate max-w-xs">Source: {f.script_source.split('/').pop()}</span>
                          </div>
                          <div className="bg-black/50 p-2.5 rounded border border-gray-900 overflow-x-auto text-[11px] text-gray-300">
                            <code>{f.snippet}</code>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="py-6 text-center text-gray-500">Secrets scanning finished. No public credentials or high-entropy tokens detected in script bundles.</p>
                  )}
                </div>
              )}

              {/* E. CORS Checker Report */}
              {slug === "cors-checker" && (
                <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel font-mono text-xs space-y-4">
                  <div className="flex justify-between items-center border-b border-gray-900 pb-3">
                    <span className="text-gray-500 uppercase tracking-widest text-[9px]">CORS Audit Log</span>
                    <div className="flex items-center gap-1">
                      <span className="text-gray-500">State:</span>
                      <span className={`font-bold ${result.vulnerable ? 'text-cyber-red' : 'text-cyber-green'}`}>
                        {result.vulnerable ? 'VULNERABLE' : 'SECURE'}
                      </span>
                    </div>
                  </div>
                  <div className="space-y-4">
                    {result.findings && result.findings.map((f, idx) => {
                      let sevColor = 'text-cyber-green border-cyber-green/20 bg-cyber-green/5';
                      if (f.severity === 'high') sevColor = 'text-cyber-red border-cyber-red/20 bg-cyber-red/5';
                      else if (f.severity === 'medium') sevColor = 'text-cyber-pink border-cyber-pink/20 bg-cyber-pink/5';
                      else if (f.severity === 'low') sevColor = 'text-cyber-cyan border-cyber-cyan/20 bg-cyber-cyan/5';

                      return (
                        <div key={idx} className="border border-gray-800 bg-black/10 p-4 rounded space-y-2">
                          <div className="flex justify-between items-center">
                            <span className="font-bold text-white">{f.check}</span>
                            <span className={`text-[9px] border rounded px-1.5 py-0.5 uppercase tracking-wider ${sevColor}`}>
                              {f.severity}
                            </span>
                          </div>
                          <p className="text-gray-400 leading-relaxed text-[10px]">{f.description}</p>
                          <p className="text-gray-500 text-[10px] mt-1 pt-1.5 border-t border-gray-900/60 truncate">
                            Details: {f.technical_details}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
