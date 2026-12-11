import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import { Terminal, Shield, RefreshCw, Key, LogOut, Check, Copy, History, User, Settings, Database, ArrowRight } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Dashboard() {
  const { user, token, logout, isMock } = useAuth();
  const navigate = useNavigate();

  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [keys, setKeys] = useState([]);
  const [apiKeyName, setApiKeyName] = useState('');
  const [generatedKey, setGeneratedKey] = useState('');
  const [copiedKey, setCopiedKey] = useState(false);

  useEffect(() => {
    if (!user) {
      navigate('/login');
      return;
    }
    fetchScanHistory();
    // Pre-populate mock api keys
    const savedKeys = localStorage.getItem(`techmyst_keys_${user.id}`);
    if (savedKeys) {
      setKeys(JSON.parse(savedKeys));
    }
  }, [user]);

  const fetchScanHistory = async () => {
    setLoadingHistory(true);
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/history`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      const data = await response.json();
      if (data.success && data.history) {
        setHistory(data.history);
      } else {
        // Fallback mock history if DB is empty or mock auth is active
        const mockHist = [
          { id: "s1", tool_slug: "headers-checker", target: "https://example.com", status: "completed", created_at: new Date().toISOString() },
          { id: "s2", tool_slug: "directory-fuzzer", target: "https://test.com", status: "failed", created_at: new Date(Date.now() - 3600000).toISOString() }
        ];
        setHistory(mockHist);
      }
    } catch (err) {
      setHistory([
        { id: "s1", tool_slug: "headers-checker", target: "https://example.com", status: "completed", created_at: new Date().toISOString() }
      ]);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleCreateKey = (e) => {
    e.preventDefault();
    if (!apiKeyName.trim()) return;

    const mockKeyValue = `tm_key_${Math.random().toString(36).substring(2, 15)}${Math.random().toString(36).substring(2, 15)}`;
    const newKey = {
      id: Math.random().toString(36).substring(2, 9),
      name: apiKeyName,
      prefix: mockKeyValue.substring(0, 7),
      created_at: new Date().toISOString()
    };

    const updated = [newKey, ...keys];
    setKeys(updated);
    localStorage.setItem(`techmyst_keys_${user.id}`, JSON.stringify(updated));
    setGeneratedKey(mockKeyValue);
    setApiKeyName('');
  };

  const handleDeleteKey = (keyId) => {
    const updated = keys.filter(k => k.id !== keyId);
    setKeys(updated);
    localStorage.setItem(`techmyst_keys_${user.id}`, JSON.stringify(updated));
  };

  const copyKeyToClipboard = () => {
    navigator.clipboard.writeText(generatedKey);
    setCopiedKey(true);
    setTimeout(() => setCopiedKey(false), 2000);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 space-y-10 font-sans">
      <PageMeta
        title="Dashboard"
        description="Manage your TechMyst scan history and account settings."
        path="/dashboard"
      />
      {/* Welcome header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-gray-800 pb-6">
        <div>
          <span className="text-[10px] font-mono text-cyber-purple tracking-widest font-bold">USER_TERMINAL_SESSION</span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-tight">Dashboard</h1>
          <p className="text-xs text-gray-500 font-mono mt-1">LOGGED IN AS: {user?.email} ({isMock ? 'OFFLINE_MOCK_MODE' : 'CLOUD_SYNC'})</p>
        </div>
        
        <button
          onClick={logout}
          className="rounded border border-gray-850 px-4 py-2 font-mono text-xs font-bold text-gray-400 hover:text-cyber-red hover:border-cyber-red/30 transition-all flex items-center gap-1.5 shrink-0"
        >
          <LogOut className="h-3.5 w-3.5" />
          Terminate Session
        </button>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Col - Scan History */}
        <div className="lg:col-span-2 space-y-6">
          <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
            <div className="flex justify-between items-center border-b border-gray-900 pb-3">
              <div className="flex items-center gap-1.5 font-bold text-white uppercase tracking-wider text-sm font-mono">
                <History className="h-4.5 w-4.5 text-cyber-cyan" />
                Audit Logs History
              </div>
              <button onClick={fetchScanHistory} className="text-xs font-mono text-cyber-cyan hover:underline flex items-center gap-1">
                <RefreshCw className="h-3 w-3" />
                Refresh
              </button>
            </div>

            {loadingHistory ? (
              <div className="space-y-3">
                <div className="h-10 bg-gray-900/60 rounded animate-pulse" />
                <div className="h-10 bg-gray-900/60 rounded animate-pulse" />
              </div>
            ) : history.length === 0 ? (
              <div className="py-12 border border-dashed border-gray-800 rounded text-center text-xs text-gray-500 font-mono">
                NO AUDITS EXECUTED YET. GET STARTED BY RUNNING A SCAN.
              </div>
            ) : (
              <div className="overflow-x-auto border border-gray-800 rounded">
                <table className="w-full text-left font-mono text-xs text-gray-400">
                  <thead className="bg-gray-900/60 text-gray-300 border-b border-gray-800">
                    <tr>
                      <th className="p-3">Scanner Name</th>
                      <th className="p-3">Target</th>
                      <th className="p-3">Status</th>
                      <th className="p-3 text-right">Link</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800/40">
                    {history.map((h, idx) => {
                      let badgeColor = 'text-cyber-cyan border-cyber-cyan/20 bg-cyber-cyan/5';
                      if (h.status === 'completed') badgeColor = 'text-cyber-green border-cyber-green/20 bg-cyber-green/5';
                      else if (h.status === 'failed') badgeColor = 'text-cyber-red border-cyber-red/20 bg-cyber-red/5';

                      return (
                        <tr key={idx} className="hover:bg-gray-900/10">
                          <td className="p-3 font-bold text-gray-300 capitalize">{h.tool_slug.replace('-', ' ')}</td>
                          <td className="p-3 truncate max-w-xs">{h.target}</td>
                          <td className="p-3">
                            <span className={`border rounded px-1.5 py-0.5 text-[9px] font-bold capitalize ${badgeColor}`}>
                              {h.status}
                            </span>
                          </td>
                          <td className="p-3 text-right">
                            <Link to={`/tools/${h.tool_slug}`} className="text-cyber-purple hover:underline flex items-center justify-end gap-1">
                              Console
                              <ArrowRight className="h-3 w-3" />
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        {/* Right Col - API Keys & Quota info */}
        <div className="space-y-6">
          {/* Quota card */}
          <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
            <h3 className="font-mono text-sm font-bold text-white uppercase border-b border-gray-900 pb-3 flex items-center gap-1.5">
              <Database className="h-4.5 w-4.5 text-cyber-purple" />
              Usage limits
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-gray-400">
                <span>Monthly Scans</span>
                <span className="font-mono text-white">4 / 100</span>
              </div>
              <div className="w-full bg-gray-900 h-1.5 rounded overflow-hidden">
                <div className="bg-cyber-purple h-full shadow-neon-purple w-[4%]" />
              </div>
              <div className="flex justify-between text-[10px] text-gray-500 font-mono">
                <span>Plan: FREE TIER</span>
                <span>Resets in 9 days</span>
              </div>
            </div>
          </div>

          {/* API Keys card */}
          <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple space-y-4">
            <h3 className="font-mono text-sm font-bold text-white uppercase border-b border-gray-900 pb-3 flex items-center gap-1.5">
              <Key className="h-4.5 w-4.5 text-cyber-purple" />
              API Key Credentials
            </h3>
            <p className="text-xs text-gray-400">
              Generate credentials to run security audits programmatically via the TechMyst command-line shell.
            </p>

            {/* Create form */}
            <form onSubmit={handleCreateKey} className="flex gap-2">
              <input
                type="text"
                placeholder="Key label (e.g. CI/CD)"
                value={apiKeyName}
                onChange={(e) => setApiKeyName(e.target.value)}
                className="flex-1 rounded border border-gray-800 bg-black/40 px-3 py-2 text-xs text-white focus:border-cyber-purple focus:outline-none"
              />
              <button type="submit" className="rounded bg-cyber-purple px-4 py-2 font-mono text-xs font-bold text-white shadow-neon-purple">
                Generate
              </button>
            </form>

            {/* Generated display box */}
            {generatedKey && (
              <div className="border border-cyber-green/20 bg-cyber-green/5 p-3 rounded space-y-2 text-xs">
                <p className="text-cyber-green font-semibold">⚡ Key generated! Copy it now (it won't show again):</p>
                <div className="flex items-center justify-between border border-gray-800 bg-black/40 p-2 rounded text-[11px] font-mono text-gray-300">
                  <span className="truncate">{generatedKey}</span>
                  <button onClick={copyKeyToClipboard} className="text-gray-400 hover:text-white ml-2">
                    {copiedKey ? <Check className="h-3.5 w-3.5 text-cyber-green" /> : <Copy className="h-3.5 w-3.5" />}
                  </button>
                </div>
              </div>
            )}

            {/* List keys */}
            {keys.length > 0 && (
              <div className="space-y-2.5 pt-2 border-t border-gray-900">
                <p className="text-[10px] text-gray-500 uppercase tracking-widest font-mono">Active Key tokens</p>
                {keys.map((key) => (
                  <div key={key.id} className="flex justify-between items-center text-xs font-mono border border-gray-900 bg-black/25 p-2.5 rounded text-gray-400">
                    <div>
                      <div className="text-gray-300 font-bold">{key.name}</div>
                      <div className="text-[10px] text-gray-500 mt-0.5">Prefix: {key.prefix}...</div>
                    </div>
                    <button
                      onClick={() => handleDeleteKey(key.id)}
                      className="text-cyber-red hover:underline text-[10px]"
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
