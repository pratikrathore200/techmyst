import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Check, Terminal, Shield, Zap, Flame, Globe } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Pricing() {
  const { user, token } = useAuth();
  const [loadingPlan, setLoadingPlan] = useState(null);

  const tiers = [
    {
      name: "Free Terminal",
      price: "₹0",
      period: "forever",
      desc: "Essential security utilities for self-taught developers testing individual endpoints.",
      features: [
        "3 native scans per day",
        "Headers Checker full access",
        "SSRF Collaborator mock listener",
        "API limits (5 requests/minute)",
        "24-hour scan history retention"
      ],
      icon: <Terminal className="h-5 w-5 text-gray-400" />,
      actionText: "Current Plan",
      tierSlug: "free",
      borderClass: "border-gray-850 bg-cyber-card",
      btnClass: "border border-gray-800 text-gray-500 cursor-default bg-gray-950/20"
    },
    {
      name: "Pro Auditor",
      price: "₹349",
      period: "month",
      desc: "Robust vulnerability scanning and programmatic access for security researchers.",
      features: [
        "Unlimited audits (fair-use)",
        "All 6 native scanning tools",
        "Full SSRF Collaborator listener",
        "Developer API key generation",
        "90-day history retention",
        "Export reports as JSON/PDF"
      ],
      icon: <Zap className="h-5 w-5 text-cyber-cyan" />,
      actionText: "Upgrade to Pro",
      tierSlug: "pro",
      borderClass: "border-cyber-cyan/35 bg-cyber-cyan/5 shadow-xl glass-panel neon-border-cyan",
      btnClass: "bg-cyber-cyan text-black shadow-neon-cyan hover:bg-cyber-cyan/90 font-bold"
    },
    {
      name: "Team Command",
      price: "₹999",
      period: "month",
      desc: "Priority scanning queues, team workspaces, and scheduled automation checks.",
      features: [
        "Priority queue processing",
        "Shared team workspace log",
        "Automated scheduled scans",
        "Developer API integrations",
        "Unlimited API key tokens",
        "Dedicated email support"
      ],
      icon: <Flame className="h-5 w-5 text-cyber-purple" />,
      actionText: "Get Team Access",
      tierSlug: "team",
      borderClass: "border-cyber-purple/20 bg-cyber-purple/5 glass-panel neon-border-purple",
      btnClass: "bg-cyber-purple text-white shadow-neon-purple hover:bg-cyber-purple/85 font-bold"
    }
  ];

  const handleCheckout = async (tierSlug) => {
    if (tierSlug === 'free') return;
    if (!user) {
      alert("Please log in or sign up first to purchase a subscription.");
      return;
    }
    
    setLoadingPlan(tierSlug);

    try {
      // 1. In production, we call the FastAPI route to generate a Razorpay Order:
      // const response = await fetch('/api/billing/checkout', { method: 'POST', body: JSON.stringify({ tier: tierSlug }) });
      // const order = await response.json();
      
      // 2. Open Razorpay checkout interface
      // Since we are running in Dev environment, we'll simulate the successful payment checkout:
      setTimeout(() => {
        alert(`Razorpay Checkout: Successfully simulated subscription charge for ${tierSlug.toUpperCase()} tier.`);
        setLoadingPlan(null);
      }, 1500);
    } catch (err) {
      console.error(err);
      setLoadingPlan(null);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-16 space-y-12 font-sans">
      <PageMeta
        title="Pricing"
        description="TechMyst plans and upcoming Pro features waitlist."
        path="/pricing"
      />
      {/* Title */}
      <div className="text-center space-y-3">
        <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">PLATFORM_MONETIZATION_V1</span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white uppercase tracking-tight">Simple, Developer-First Pricing</h1>
        <p className="mx-auto max-w-lg text-gray-400 text-xs sm:text-sm">
          Flexible local subscriptions billed in INR. UPI payment support included natively. Cancel or change plans at any time.
        </p>
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {tiers.map((t) => (
          <div
            key={t.tierSlug}
            className={`flex flex-col justify-between rounded p-8 border ${t.borderClass}`}
          >
            <div className="space-y-6">
              <div className="flex justify-between items-center border-b border-gray-900 pb-4">
                <div>
                  <h3 className="font-bold text-white text-lg tracking-wide">{t.name}</h3>
                  <p className="text-[10px] text-gray-500 font-mono mt-0.5">{t.desc}</p>
                </div>
                <span className="flex h-9 w-9 items-center justify-center rounded bg-gray-900 border border-gray-800">
                  {t.icon}
                </span>
              </div>

              <div className="flex items-baseline">
                <span className="text-3xl font-extrabold text-white">{t.price}</span>
                <span className="text-gray-500 text-xs font-mono ml-1">/ {t.period}</span>
              </div>

              <ul className="space-y-3 text-xs text-gray-400 font-mono">
                {t.features.map((feat, idx) => (
                  <li key={idx} className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-cyber-green shrink-0" />
                    <span>{feat}</span>
                  </li>
                ))}
              </ul>
            </div>

            <button
              onClick={() => handleCheckout(t.tierSlug)}
              disabled={loadingPlan !== null && loadingPlan !== t.tierSlug}
              className={`w-full rounded py-2.5 mt-8 font-mono text-xs transition-all duration-300 ${t.btnClass} ${
                loadingPlan === t.tierSlug ? 'animate-pulse' : ''
              }`}
            >
              {loadingPlan === t.tierSlug ? 'Processing Checkout...' : t.actionText}
            </button>
          </div>
        ))}
      </div>

      {/* UPI Info Strip */}
      <div className="mx-auto max-w-4xl border border-gray-800 bg-gray-950/40 p-4 rounded flex items-center justify-center gap-3 font-mono text-[10px] text-gray-500">
        <Globe className="h-4.5 w-4.5 text-cyber-cyan shrink-0" />
        <span>INDIA PAYMENT FLOW: SUPPORT FOR ALL MAJOR IN-DEMAND GATEWAYS INCLUDING **UPI (GPay, PhonePe, Paytm)** AND CREDIT/DEBIT CARDS COMPLETED.</span>
      </div>
    </div>
  );
}
