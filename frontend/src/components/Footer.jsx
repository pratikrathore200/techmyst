import React from 'react';
import { Link } from 'react-router-dom';
import { Code2, AtSign, Terminal, ShieldAlert } from 'lucide-react';
export default function Footer() {
  return (
    <footer className="mt-auto border-t border-gray-800 bg-[#030712] py-8 text-gray-500 font-mono text-xs">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
          {/* Brand Col */}
          <div className="space-y-3">
            <Link to="/" className="flex items-center gap-1.5 font-sans text-sm font-bold text-white tracking-wider">
              <span>TECH<span className="text-cyber-cyan">MYST</span></span>
            </Link>
            <p className="max-w-xs leading-relaxed text-gray-600">
              Professional-grade security scanners, network utility tools, and technical developer resources.
            </p>
            <div className="flex gap-3">
              <a href="https://github.com/pratikrathore200" target="_blank" rel="noreferrer" className="text-gray-600 hover:text-white transition-colors">
                <Code2 className="h-4 w-4" />
              </a>
              <a
                href="mailto:pratikrathore200@gmail.com"
                aria-label="Email support"
                className="text-gray-600 hover:text-white transition-colors"
              >
                <AtSign className="h-4 w-4" />
              </a>
            </div>
          </div>

          {/* Scanners Col */}
          <div>
            <h4 className="mb-3 text-sm font-semibold text-gray-300 font-sans">Native Tools</h4>
            <ul className="space-y-2">
              <li><Link to="/tools/headers-checker" className="hover:text-cyber-cyan transition-colors">Headers Checker</Link></li>
              <li><Link to="/tools/subdomain-enumerator" className="hover:text-cyber-cyan transition-colors">Subdomain Enumerator</Link></li>
              <li><Link to="/tools/directory-fuzzer" className="hover:text-cyber-cyan transition-colors">Path Fuzzer</Link></li>
              <li><Link to="/tools/js-secrets-scanner" className="hover:text-cyber-cyan transition-colors">JS Secrets Scanner</Link></li>
            </ul>
          </div>

          {/* Links Col */}
          <div>
            <h4 className="mb-3 text-sm font-semibold text-gray-300 font-sans">Platform</h4>
            <ul className="space-y-2">
              <li><Link to="/tools" className="hover:text-cyber-cyan transition-colors">All Tools</Link></li>
              <li><Link to="/news" className="hover:text-cyber-cyan transition-colors">Tech News</Link></li>
              <li><Link to="/blog" className="hover:text-cyber-cyan transition-colors">Blog</Link></li>
              <li><Link to="/pricing" className="hover:text-cyber-cyan transition-colors">Pricing &amp; Waitlist</Link></li>
              <li><Link to="/about" className="hover:text-cyber-cyan transition-colors">About</Link></li>
              <li><Link to="/privacy" className="hover:text-cyber-cyan transition-colors">Privacy Policy</Link></li>
              <li><Link to="/terms" className="hover:text-cyber-cyan transition-colors">Terms &amp; Acceptable Use</Link></li>
            </ul>
          </div>

          {/* Legal/Disclaimer Col */}
          <div className="space-y-2 border border-cyber-red/20 bg-cyber-red/5 p-3 rounded text-gray-500 leading-relaxed max-w-xs">
            <div className="flex items-center gap-1.5 font-semibold text-cyber-red font-sans">
              <ShieldAlert className="h-3.5 w-3.5" />
              Legal Disclaimer
            </div>
            <p className="text-[10px]">
              TechMyst scanners are designed for authorized defensive audits. Users are solely responsible for compliance. Unauthorized target scanning is prohibited. Support:{' '}
              <a href="mailto:pratikrathore200@gmail.com" className="text-gray-300 hover:text-cyber-cyan underline">
                pratikrathore200@gmail.com
              </a>
            </p>
          </div>
        </div>

        <hr className="border-gray-900 my-6" />

        <div className="flex flex-col sm:flex-row justify-between items-center gap-4 text-gray-600">
          <p>© 2026 TECHMYST. All rights reserved.</p>
          <p>
            Maintained by <a href="https://github.com/pratikrathore200" target="_blank" rel="noreferrer" className="text-gray-400 hover:text-white underline">pratikrathore200</a>
          </p>
        </div>
      </div>
    </footer>
  );
}
