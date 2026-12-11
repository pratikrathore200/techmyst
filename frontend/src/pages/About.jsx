import React from 'react';
import { Link } from 'react-router-dom';
import { Shield, Terminal, Mail, Code2, ArrowRight } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function About() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-10 font-sans">
      <PageMeta
        title="About"
        description="About TechMyst — defensive web security scanners and developer utilities built by Pratik Rathore."
        path="/about"
      />

      <div className="space-y-3 border-b border-gray-800 pb-6">
        <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">ABOUT_TECHMYST</span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white uppercase tracking-tight">About TechMyst</h1>
        <p className="text-xs sm:text-sm text-gray-400 leading-relaxed">
          TechMyst ("TECH × Design × Code") is an independent developer and defensive security utilities platform maintained by Pratik Rathore.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-3">
          <div className="flex items-center gap-2 text-white font-bold">
            <Shield className="h-5 w-5 text-cyber-cyan" />
            <h2>What TechMyst Does</h2>
          </div>
          <p className="text-xs text-gray-400 leading-relaxed">
            TechMyst runs server-side defensive checks — HTTP security headers auditing, passive certificate/DNS subdomain discovery, common path checks, JavaScript credential pattern checks, and CORS configuration audits — alongside a curated directory of developer tools and technical walkthroughs.
          </p>
        </div>

        <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-3">
          <div className="flex items-center gap-2 text-white font-bold">
            <Terminal className="h-5 w-5 text-cyber-purple" />
            <h2>Responsible Use</h2>
          </div>
          <p className="text-xs text-gray-400 leading-relaxed">
            Every tool on TechMyst is built strictly for inspecting applications and domains you own or have explicit written authorization to test.
          </p>
        </div>
      </div>

      <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel space-y-4">
        <h2 className="text-base font-bold text-white uppercase font-mono">Contact &amp; Source</h2>
        <div className="flex flex-col sm:flex-row gap-4 text-xs font-mono text-gray-300">
          <a href="mailto:pratikrathore200@gmail.com" className="inline-flex items-center gap-2 hover:text-cyber-cyan transition-colors">
            <Mail className="h-4 w-4 text-cyber-cyan" />
            pratikrathore200@gmail.com
          </a>
          <a href="https://github.com/pratikrathore200" target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 hover:text-cyber-purple transition-colors">
            <Code2 className="h-4 w-4 text-cyber-purple" />
            github.com/pratikrathore200
          </a>
        </div>
        <div>
          <Link to="/services" className="inline-flex items-center gap-1 text-xs font-mono text-cyber-cyan hover:underline">
            Use the contact form
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
}
