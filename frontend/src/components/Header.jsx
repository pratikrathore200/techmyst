import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Shield, Menu, X, LogOut, LayoutDashboard, Terminal } from 'lucide-react';

export default function Header() {
  const { user, logout, isAuthConfigured } = useAuth();
  const location = useLocation();
  const [isOpen, setIsOpen] = useState(false);

  const isActive = (path) => location.pathname === path;

  const navLinks = [
    { name: 'Tools', path: '/tools' },
    { name: 'News', path: '/news' },
    { name: 'Blog', path: '/blog' },
    { name: 'Pricing', path: '/pricing' },
    { name: 'Services', path: '/services' },
  ];

  return (
    <header className="sticky top-0 z-40 w-full border-b border-gray-800 bg-[#030712]/80 backdrop-blur-md">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 font-mono text-xl font-bold tracking-wider text-white">
            <span className="flex items-center justify-center rounded bg-cyber-purple p-1 shadow-neon-purple">
              <Shield className="h-5 w-5 text-white" />
            </span>
            <span>TECH<span className="text-cyber-cyan">MYST</span></span>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-6">
            {navLinks.map((link) => (
              <Link
                key={link.path}
                to={link.path}
                className={`text-sm font-medium transition-colors hover:text-cyber-cyan ${
                  isActive(link.path) ? 'text-cyber-cyan border-b-2 border-cyber-cyan pb-1' : 'text-gray-400'
                }`}
              >
                {link.name}
              </Link>
            ))}
          </nav>

          {/* User Section (Desktop) */}
          <div className="hidden md:flex items-center gap-4">
            {!isAuthConfigured ? (
              <span className="rounded border border-gray-800 bg-gray-950/60 px-3 py-1.5 font-mono text-[10px] text-gray-500">
                ACCOUNTS_OFFLINE
              </span>
            ) : user ? (
              <>
                <Link
                  to="/dashboard"
                  className={`flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-mono font-medium border border-cyber-purple/30 bg-cyber-purple/10 text-cyber-purple hover:bg-cyber-purple/20 transition-all ${
                    isActive('/dashboard') ? 'border-cyber-purple shadow-neon-purple' : ''
                  }`}
                >
                  <LayoutDashboard className="h-3.5 w-3.5" />
                  Dashboard
                </Link>
                <button
                  onClick={logout}
                  className="flex items-center gap-1 text-xs font-mono text-gray-400 hover:text-cyber-red transition-colors"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Logout
                </button>
              </>
            ) : (
              <Link
                to="/login"
                className="flex items-center gap-1.5 rounded border border-cyber-cyan bg-cyber-cyan/10 px-4 py-1.5 font-mono text-xs font-bold text-cyber-cyan shadow-neon-cyan hover:bg-cyber-cyan hover:text-black transition-all duration-300"
              >
                <Terminal className="h-3.5 w-3.5" />
                Access Terminal
              </Link>
            )}
          </div>

          {/* Hamburger Menu (Mobile) */}
          <div className="flex md:hidden">
            <button
              onClick={() => setIsOpen(!isOpen)}
              className="text-gray-400 hover:text-white transition-colors"
            >
              {isOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Drawer */}
      {isOpen && (
        <div className="md:hidden border-t border-gray-800 bg-[#070b13] px-4 py-4 space-y-3">
          {navLinks.map((link) => (
            <Link
              key={link.path}
              to={link.path}
              onClick={() => setIsOpen(false)}
              className={`block rounded py-2 px-3 text-base font-medium ${
                isActive(link.path) ? 'bg-cyber-cyan/10 text-cyber-cyan border-l-2 border-cyber-cyan' : 'text-gray-400 hover:bg-gray-900'
              }`}
            >
              {link.name}
            </Link>
          ))}
          <hr className="border-gray-800 my-2" />
          {!isAuthConfigured ? (
            <div className="rounded border border-gray-800 bg-gray-950/60 py-2 text-center font-mono text-xs text-gray-500">
              Accounts offline (Supabase not configured)
            </div>
          ) : user ? (
            <div className="space-y-2">
              <Link
                to="/dashboard"
                onClick={() => setIsOpen(false)}
                className="flex w-full items-center justify-center gap-2 rounded bg-cyber-purple/10 border border-cyber-purple/40 text-cyber-purple py-2 text-sm font-medium"
              >
                <LayoutDashboard className="h-4 w-4" />
                Dashboard
              </Link>
              <button
                onClick={() => {
                  logout();
                  setIsOpen(false);
                }}
                className="flex w-full items-center justify-center gap-2 rounded border border-gray-800 text-gray-400 py-2 text-sm font-medium"
              >
                <LogOut className="h-4 w-4" />
                Logout
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              onClick={() => setIsOpen(false)}
              className="flex w-full items-center justify-center gap-2 rounded bg-cyber-cyan/15 border border-cyber-cyan text-cyber-cyan py-2 text-sm font-medium shadow-neon-cyan"
            >
              <Terminal className="h-4 w-4" />
              Access Terminal
            </Link>
          )}
        </div>
      )}
    </header>
  );
}
