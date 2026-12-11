import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ArrowLeft, Terminal } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function NotFound() {
  return (
    <div className="mx-auto max-w-xl px-4 py-24 text-center space-y-6 font-sans">
      <PageMeta title="Page Not Found" path="/404" />
      <div className="inline-flex h-16 w-16 items-center justify-center rounded-full border border-cyber-red/30 bg-cyber-red/10 mx-auto">
        <ShieldAlert className="h-8 w-8 text-cyber-red" />
      </div>
      <div className="space-y-2">
        <span className="font-mono text-xs text-cyber-red tracking-widest uppercase font-bold">ERROR_404 // ROUTE_NOT_FOUND</span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white uppercase tracking-tight">
          Target Path Not Found
        </h1>
        <p className="text-xs sm:text-sm text-gray-400">
          The page you requested does not exist or has been moved.
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-3 pt-2 font-mono text-xs">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded bg-cyber-cyan px-5 py-2.5 font-bold text-black shadow-neon-cyan hover:bg-cyber-cyan/85 transition-all"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Home
        </Link>
        <Link
          to="/tools"
          className="inline-flex items-center gap-1.5 rounded border border-gray-800 bg-gray-950/60 px-5 py-2.5 font-bold text-gray-300 hover:text-white hover:border-gray-700 transition-all"
        >
          <Terminal className="h-3.5 w-3.5 text-cyber-purple" />
          Explore Scanners
        </Link>
      </div>
    </div>
  );
}
