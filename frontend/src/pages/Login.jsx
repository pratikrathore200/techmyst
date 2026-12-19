import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Terminal, Shield, Eye, Loader } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Login() {
  const { login, isAuthConfigured } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) return;

    setLoading(true);
    setError('');

    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || "Failed to authenticate session credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16 sm:py-24 space-y-6 font-sans">
      <PageMeta title="Login" description="Sign in to your TechMyst account." path="/login" />
      {/* Title */}
      <div className="text-center space-y-2">
        <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">SESSION_INITIATION_V1</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-tight">Access Terminal</h1>
        <p className="text-xs text-gray-500 font-mono">
          {isAuthConfigured ? 'SUPABASE AUTHENTICATION' : 'AUTHENTICATION DISABLED (SUPABASE NOT CONFIGURED)'}
        </p>
      </div>

      {/* Form Card */}
      <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-cyan space-y-4">
        {!isAuthConfigured && (
          <div className="rounded border border-cyber-red/30 bg-cyber-red/10 p-3 font-mono text-xs text-cyber-red">
            User accounts are currently disabled because Supabase is not configured on this deployment. Public scanners remain usable without signing in.
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
          <div className="space-y-1">
            <label className="text-gray-400 font-bold uppercase">Terminal Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading || !isAuthConfigured}
              className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-cyan focus:outline-none disabled:opacity-50"
            />
          </div>
          <div className="space-y-1">
            <div className="flex justify-between items-center">
              <label className="text-gray-400 font-bold uppercase">Secret Password</label>
            </div>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading || !isAuthConfigured}
              className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-cyan focus:outline-none disabled:opacity-50"
            />
          </div>

          {error && <div className="text-cyber-red font-semibold">{error}</div>}

          <button
            type="submit"
            disabled={loading || !isAuthConfigured}
            className="w-full rounded bg-cyber-cyan py-3 font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/90 disabled:opacity-50 transition-all flex items-center justify-center gap-1.5"
          >
            {loading ? <Loader className="h-3.5 w-3.5 animate-spin" /> : <Eye className="h-3.5 w-3.5" />}
            SIGN IN
          </button>
        </form>

        <div className="mt-6 pt-4 border-t border-gray-900 text-center font-mono text-[10px] text-gray-500">
          <span>Don't have terminal credentials? </span>
          <Link to="/signup" className="text-cyber-cyan hover:underline font-bold">Register Access</Link>
        </div>
      </div>
    </div>
  );
}
