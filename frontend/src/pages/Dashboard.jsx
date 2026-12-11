import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import { RefreshCw, Key, LogOut, History, Database, ArrowRight, AlertTriangle } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Dashboard() {
  const { user, token, logout, isAuthConfigured } = useAuth();
  const navigate = useNavigate();

  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [historyError, setHistoryError] = useState('');

  useEffect(() => {
    if (!isAuthConfigured) {
      setLoadingHistory(false);
      return;
    }
    if (!user) {
      navigate('/login');
      return;
    }
    fetchScanHistory();
  }, [user, isAuthConfigured]);

  const fetchScanHistory = async () => {
    if (!token) {
      setHistory([]);
      setLoadingHistory(false);
      return;
    }
    setLoadingHistory(true);
    setHistoryError('');
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/scan/history`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || 'Could not load scan history.');
      }
      setHistory(data.history || []);
    } catch (err) {
      setHistory([]);
      setHistoryError(err.message || 'Failed to fetch scan history from server.');
    } finally {
      setLoadingHistory(false);
    }
  };

  if (!isAuthConfigured) {
    return (
      <div className="mx-auto max-w-xl px-4 py-20 text-center space-y-4 font-sans">
        <PageMeta title="Dashboard" description="TechMyst user dashboard." path="/dashboard" />
        <AlertTriangle className="h-10 w-10 text-cyber-purple mx-auto" />
        <h1 className="text-2xl font-extrabold text-white uppercase">Accounts Disabled</h1>
        <p className="text-xs sm:text-sm text-gray-400 font-mono">
          User authentication and saved scan history require Supabase to be configured on this deployment. Public scanners remain available without an account.
        </p>
        <Link
          to="/tools"
          className="inline-flex items-center gap-1.5 rounded bg-cyber-cyan px-5 py-2.5 font-mono text-xs font-bold text-black shadow-neon-cyan"
        >
          Open Scanners
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    );
  }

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
          <p className="text-xs text-gray-500 font-mono mt-1">LOGGED IN AS: {user?.email}</p>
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
            ) : historyError ? (
              <div className="py-8 border border-cyber-red/20 bg-cyber-red/5 rounded text-center text-xs text-cyber-red font-mono px-4">
                {historyError}
              </div>
            ) : history.length === 0 ? (
              <div className="py-12 border border-dashed border-gray-800 rounded text-center text-xs text-gray-500 font-mono space-y-3">
                <p>NO AUDITS RECORDED FOR THIS ACCOUNT YET.</p>
                <Link to="/tools" className="inline-block text-cyber-cyan hover:underline">
                  Run your first scan →
                </Link>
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
                    {history.map((h) => {
                      let badgeColor = 'text-cyber-cyan border-cyber-cyan/20 bg-cyber-cyan/5';
                      if (h.status === 'completed') badgeColor = 'text-cyber-green border-cyber-green/20 bg-cyber-green/5';
                      else if (h.status === 'failed') badgeColor = 'text-cyber-red border-cyber-red/20 bg-cyber-red/5';

                      return (
                        <tr key={h.id} className="hover:bg-gray-900/10">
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

        {/* Right Col - Real Account Usage & Planned API Keys */}
        <div className="space-y-6">
          {/* Real Account Summary */}
          <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
            <h3 className="font-mono text-sm font-bold text-white uppercase border-b border-gray-900 pb-3 flex items-center gap-1.5">
              <Database className="h-4.5 w-4.5 text-cyber-purple" />
              Account Activity
            </h3>
            <div className="space-y-2 text-xs font-mono">
              <div className="flex justify-between text-gray-400">
                <span>Saved Scans</span>
                <span className="text-white font-bold">{history.length}</span>
              </div>
              <div className="flex justify-between text-gray-400">
                <span>Current Rate Limit</span>
                <span className="text-cyber-cyan">20 req / min</span>
              </div>
              <div className="flex justify-between text-[10px] text-gray-500 pt-1 border-t border-gray-900">
                <span>Plan</span>
                <span>FREE TIER</span>
              </div>
            </div>
          </div>

          {/* API Keys (Coming Soon) */}
          <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple space-y-3">
            <div className="flex items-center justify-between border-b border-gray-900 pb-3">
              <h3 className="font-mono text-sm font-bold text-white uppercase flex items-center gap-1.5">
                <Key className="h-4.5 w-4.5 text-cyber-purple" />
                API Keys
              </h3>
              <span className="rounded border border-cyber-purple/30 bg-cyber-purple/10 px-2 py-0.5 font-mono text-[9px] text-cyber-purple uppercase">
                Coming soon
              </span>
            </div>
            <p className="text-xs text-gray-400 leading-relaxed">
              Programmatic API key authentication is planned for the Pro tier and is not active yet.
            </p>
            <Link
              to="/pricing#waitlist"
              className="inline-flex items-center gap-1 text-xs font-mono text-cyber-cyan hover:underline"
            >
              Join Pro Waitlist
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
