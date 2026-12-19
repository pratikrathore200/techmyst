import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Terminal, Shield, UserPlus, Loader } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Signup() {
  const { signup, isAuthConfigured } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password || !confirmPassword) return;

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    setError('');

    try {
      await signup(email, password);
      alert("Registration successful!");
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || "Failed to establish new credentials record.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-16 sm:py-24 space-y-6 font-sans">
      <PageMeta title="Sign Up" description="Create a TechMyst account." path="/signup" />
      {/* Title */}
      <div className="text-center space-y-2">
        <span className="text-[10px] font-mono text-cyber-purple tracking-widest font-bold">SESSION_REGISTRATION_V1</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-tight">Register Access</h1>
        <p className="text-xs text-gray-500 font-mono">
          {isAuthConfigured ? 'SUPABASE AUTHENTICATION' : 'REGISTRATION DISABLED (SUPABASE NOT CONFIGURED)'}
        </p>
      </div>

      {/* Form Card */}
      <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple space-y-4">
        {!isAuthConfigured && (
          <div className="rounded border border-cyber-red/30 bg-cyber-red/10 p-3 font-mono text-xs text-cyber-red">
            Account registration is disabled because Supabase is not configured on this deployment. Public scanners remain usable without an account.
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
              className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none disabled:opacity-50"
            />
          </div>
          <div className="space-y-1">
            <label className="text-gray-400 font-bold uppercase">Secure Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading || !isAuthConfigured}
              className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none disabled:opacity-50"
            />
          </div>
          <div className="space-y-1">
            <label className="text-gray-400 font-bold uppercase">Confirm Password</label>
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              disabled={loading || !isAuthConfigured}
              className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none disabled:opacity-50"
            />
          </div>

          {error && <div className="text-cyber-red font-semibold">{error}</div>}

          <button
            type="submit"
            disabled={loading || !isAuthConfigured}
            className="w-full rounded bg-cyber-purple py-3 font-bold text-white shadow-neon-purple hover:bg-cyber-purple/90 disabled:opacity-50 transition-all flex items-center justify-center gap-1.5"
          >
            {loading ? <Loader className="h-3.5 w-3.5 animate-spin" /> : <UserPlus className="h-3.5 w-3.5" />}
            CREATE ACCOUNT
          </button>
        </form>

        <div className="mt-6 pt-4 border-t border-gray-900 text-center font-mono text-[10px] text-gray-500">
          <span>Already registered? </span>
          <Link to="/login" className="text-cyber-purple hover:underline font-bold">Access Terminal</Link>
        </div>
      </div>
    </div>
  );
}
