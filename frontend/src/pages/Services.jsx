import React, { useState } from 'react';
import { Terminal, Shield, Mail, CheckCircle, Loader, MessageSquare, Send, Cpu, Layout } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Services() {
  const [formData, setFormData] = useState({ name: '', email: '', subject: '', message: '' });
  const [sending, setSending] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const servicesList = [
    {
      icon: <Cpu className="h-6 w-6 text-cyber-cyan" />,
      title: "AI & LLM Integration",
      desc: "Architect custom LLM backend proxies, semantic embedding searches, vector DB flows, and real-time streaming interfaces."
    },
    {
      icon: <Layout className="h-6 w-6 text-cyber-purple" />,
      title: "Web App Development",
      desc: "Full-stack React/Next.js/FastAPI builds focusing on high responsiveness, custom styling, and clean API design."
    },
    {
      icon: <Shield className="h-6 w-6 text-cyber-pink" />,
      title: "Security & Deploy Audit",
      desc: "Audit Docker/Railway/Supabase architecture configurations for SSRF protections, CORS misconfigurations, and key leaks."
    }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name || !formData.email || !formData.message) return;

    setSending(true);
    setError('');
    setSuccess(false);

    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/contact`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      const data = await response.json();
      if (response.ok && data.success) {
        setSuccess(true);
        setFormData({ name: '', email: '', subject: '', message: '' });
      } else {
        throw new Error(data.detail || "API rejected contact lead submission.");
      }
    } catch (err) {
      setError(err.message || "Failed to submit message. Connect with me directly on GitHub.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-16 space-y-16 font-sans">
      <PageMeta
        title="Services & Contact"
        description="Web engineering, AI integration, and security audit services by TechMyst."
        path="/services"
      />
      {/* Title */}
      <div className="text-center space-y-3">
        <span className="text-[10px] font-mono text-cyber-pink tracking-widest font-bold">FREELANCE_SERVICES_SHEET</span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white uppercase tracking-tight">Work with TechMyst</h1>
        <p className="mx-auto max-w-lg text-gray-400 text-xs sm:text-sm">
          Hire an independent software developer & security researcher for custom web engineering, AI integrations, or deployment reviews.
        </p>
      </div>

      {/* Services Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {servicesList.map((svc, idx) => (
          <div key={idx} className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-cyan flex flex-col justify-between">
            <div className="space-y-4">
              <span className="flex h-12 w-12 items-center justify-center rounded bg-gray-900 border border-gray-800">
                {svc.icon}
              </span>
              <h3 className="text-lg font-bold text-white tracking-wide">{svc.title}</h3>
              <p className="text-xs text-gray-400 leading-relaxed">{svc.desc}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Contact Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 pt-8">
        {/* Info Left */}
        <div className="space-y-6">
          <h2 className="text-xl sm:text-2xl font-bold text-white uppercase">Submit project brief</h2>
          <p className="text-gray-400 text-xs sm:text-sm leading-relaxed max-w-md">
            Need a secure platform built from scratch, or an automated audit workflow implemented into your codebase? Use the form to send your project brief.
          </p>
          <div className="space-y-4 text-xs font-mono text-gray-400">
            <div className="flex items-center gap-3">
              <span className="flex h-8 w-8 items-center justify-center rounded bg-gray-900 border border-gray-800">
                <Mail className="h-4 w-4 text-cyber-cyan" />
              </span>
              <a href="mailto:pratikrathore200@gmail.com" className="hover:text-cyber-cyan transition-colors">
                pratikrathore200@gmail.com
              </a>
            </div>
            <div className="flex items-center gap-3">
              <span className="flex h-8 w-8 items-center justify-center rounded bg-gray-900 border border-gray-800">
                <Terminal className="h-4 w-4 text-cyber-purple" />
              </span>
              <span>GitHub: pratikrathore200</span>
            </div>
          </div>
        </div>

        {/* Contact Form Right */}
        <div className="rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple">
          <form onSubmit={handleSubmit} className="space-y-4 font-mono text-xs">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-gray-400 font-bold uppercase">Name *</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  disabled={sending}
                  className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none"
                />
              </div>
              <div className="space-y-1">
                <label className="text-gray-400 font-bold uppercase">Email *</label>
                <input
                  type="email"
                  required
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  disabled={sending}
                  className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none"
                />
              </div>
            </div>
            <div className="space-y-1">
              <label className="text-gray-400 font-bold uppercase">Subject</label>
              <input
                type="text"
                value={formData.subject}
                onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                disabled={sending}
                className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none"
              />
            </div>
            <div className="space-y-1">
              <label className="text-gray-400 font-bold uppercase">Message brief *</label>
              <textarea
                required
                rows={5}
                value={formData.message}
                onChange={(e) => setFormData({ ...formData, message: e.target.value })}
                disabled={sending}
                className="w-full rounded border border-gray-800 bg-black/40 px-3 py-2.5 text-white focus:border-cyber-purple focus:outline-none resize-none"
              />
            </div>

            {error && <div className="text-cyber-red font-semibold">{error}</div>}
            {success && (
              <div className="text-cyber-green font-semibold flex items-center gap-1">
                <CheckCircle className="h-4 w-4" />
                Submission recorded. Thank you for reaching out.
              </div>
            )}

            <button
              type="submit"
              disabled={sending}
              className="w-full rounded bg-cyber-purple py-3 font-bold text-white shadow-neon-purple hover:bg-cyber-purple/90 disabled:opacity-50 transition-all flex items-center justify-center gap-1.5"
            >
              {sending ? <Loader className="h-3.5 w-3.5 animate-spin" /> : <Send className="h-3.5 w-3.5" />}
              SUBMIT INBOX BRIEF
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
