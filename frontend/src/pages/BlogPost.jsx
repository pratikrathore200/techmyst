import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { Calendar, Clock, ArrowLeft, ShieldCheck, Terminal, Cpu } from 'lucide-react';
import PageMeta from '../components/PageMeta';

const POSTS_DB = {
  "understanding-ssrf-protection": {
    title: "Understanding Server-Side Request Forgery (SSRF) Protection",
    date: "August 20, 2026",
    readTime: 6,
    author: "Pratik Rathore",
    tags: ["security", "ssrf", "python"],
    content: (
      <div className="space-y-6 text-gray-300 text-sm leading-relaxed">
        <p>
          Server-Side Request Forgery (SSRF) allows an attacker to abuse server functionality to perform HTTP requests to unauthorized targets. Often, this is used to pivot against internal databases, localhost ports, or cloud provider metadata endpoints (such as AWS metadata at <code>169.254.169.254</code>).
        </p>

        <h3 className="text-lg font-bold text-white uppercase tracking-wide border-l-2 border-cyber-cyan pl-2">The Danger of DNS Rebinding</h3>
        <p>
          Many basic SSRF filters attempt to resolve a user-supplied domain name first, check if it resolves to a private IP (like <code>127.0.0.1</code>), and if it does not, they execute the request.
        </p>
        <p>
          This is vulnerable to a <strong>DNS Rebinding</strong> attack. An attacker configures a custom DNS server that resolves to a safe public IP on the first resolution (the validation check), but resolves to <code>127.0.0.1</code> on the second resolution (when the actual HTTP library connects).
        </p>

        <h3 className="text-lg font-bold text-white uppercase tracking-wide border-l-2 border-cyber-cyan pl-2">Securing Connections with Connection Pinning</h3>
        <p>
          To prevent DNS rebinding, we must resolve the target host *once*, validate it, and force the HTTP request to connect directly to that specific validated IP. Here is how we implement this safely in python using <code>httpx</code> and <code>httpcore</code>:
        </p>

        <pre className="bg-black/50 border border-gray-800 p-4 rounded font-mono text-xs text-cyber-cyan overflow-x-auto">
{`# Prevent DNS Rebinding in httpx
class SafeAsyncNetworkBackend(httpcore.AsyncNetworkBackend):
    async def connect_tcp(self, host, port, timeout=None, local_address=None):
        # Resolve host and validate against blocked subnets (127.0.0.0/8, etc.)
        safe_ip = safe_resolve(host)
        # Pin the TCP connection directly to the IP
        return await self._backend.connect_tcp(
            host=safe_ip, port=port, timeout=timeout, local_address=local_address
        )`}
        </pre>

        <p>
          By checking and pinning at the lowest TCP connection layer, the HTTP client will never perform a second DNS resolution for the request, completely mitigating rebinding vectors.
        </p>
      </div>
    )
  },
  "securing-client-bundles-js-secrets": {
    title: "Securing Client Bundles: Searching for Exposed JavaScript Secrets",
    date: "August 18, 2026",
    readTime: 4,
    author: "Pratik Rathore",
    tags: ["dev", "secrets", "react"],
    content: (
      <div className="space-y-6 text-gray-300 text-sm leading-relaxed">
        <p>
          Modern frontend applications build and bundle entire asset hierarchies (Javascript, CSS) into single distribution folders. While convenient for speed, developers often forget that everything compiled into these static bundles is public information.
        </p>
        <p>
          Leaving AWS, Google Firebase, Stripe publishable or private keys, or Slack Webhooks inside client-side components poses a high security risk.
        </p>

        <h3 className="text-lg font-bold text-white uppercase tracking-wide border-l-2 border-cyber-cyan pl-2">Regex Search Auditing</h3>
        <p>
          To identify leaks before deployment, we can write automated audit scripts that locate script bundles and scan them for high-entropy structures matching common API keys:
        </p>

        <pre className="bg-black/50 border border-gray-800 p-4 rounded font-mono text-xs text-cyber-cyan overflow-x-auto">
{`# Sample Credential Detection Signatures
SECRET_RULES = {
    "AWS Access Key": r"\\b(AKIA[0-9A-Z]{16})\\b",
    "Google API Key": r"\\b(AIzaSy[A-Za-z0-9_\\\\-]{35})\\b",
    "Stripe Secret Key": r"\\b(sk_live_[0-9a-zA-Z]{24})\\b"
}`}
        </pre>

        <p>
          Running these checks inside Git push pre-commit hooks or GitHub actions ensures that secrets never leak into production builds.
        </p>
      </div>
    )
  },
  "why-cors-misconfigurations-leak-data": {
    title: "Why CORS Misconfigurations Lead to Sensitive Data Extraction",
    date: "July 29, 2026",
    readTime: 5,
    author: "Pratik Rathore",
    tags: ["security", "cors", "api"],
    content: (
      <div className="space-y-6 text-gray-300 text-sm leading-relaxed">
        <p>
          Cross-Origin Resource Sharing (CORS) is a browser safety feature that prevents foreign websites from fetching resources from your backend API unless explicitly authorized.
        </p>
        
        <h3 className="text-lg font-bold text-white uppercase tracking-wide border-l-2 border-cyber-cyan pl-2">The Danger of Origin Reflection</h3>
        <p>
          A common mistake made by developers is attempting to support multiple subdomains or domains by reading the request's <code>Origin</code> header and immediately echoing it back in the response's <code>Access-Control-Allow-Origin</code> header.
        </p>
        <p>
          If this reflection is coupled with <code>Access-Control-Allow-Credentials: true</code>, any website that a user visits (including malicious ones) can send cross-origin requests, capture the authenticated user's session, and steal sensitive data.
        </p>
      </div>
    )
  }
};

export default function BlogPost() {
  const { slug } = useParams();
  const post = POSTS_DB[slug];

  if (!post) {
    return (
      <div className="mx-auto max-w-xl py-20 text-center font-mono text-xs text-cyber-red">
        <PageMeta title="Article Not Found" path={`/blog/${slug || ''}`} />
        ARTICLE SLUG NOT FOUND IN CMS DATABASE.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 space-y-8 font-sans">
      <PageMeta title={post.title} path={`/blog/${slug}`} />
      {/* Back button */}
      <Link to="/blog" className="inline-flex items-center gap-1.5 text-xs font-mono text-gray-400 hover:text-cyber-cyan transition-colors">
        <ArrowLeft className="h-3.5 w-3.5" />
        Return to articles index
      </Link>

      {/* Header */}
      <div className="space-y-4">
        <h1 className="text-2xl sm:text-4xl font-extrabold text-white tracking-tight uppercase leading-tight">
          {post.title}
        </h1>
        
        <div className="flex flex-wrap items-center gap-4 text-xs font-mono text-gray-500">
          <span>By: <strong className="text-gray-300">{post.author}</strong></span>
          <span>•</span>
          <span className="flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5 text-cyber-purple" />
            {post.date}
          </span>
          <span>•</span>
          <span className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 text-cyber-cyan" />
            {post.readTime} min read
          </span>
        </div>
      </div>

      <hr className="border-gray-900" />

      {/* Content */}
      <article className="prose prose-invert max-w-none">
        {post.content}
      </article>

      {/* Footer / Author */}
      <div className="rounded border border-gray-850 bg-cyber-card p-6 mt-12 glass-panel flex items-center gap-4">
        <span className="flex h-12 w-12 items-center justify-center rounded bg-cyber-purple/10 border border-cyber-purple/40 text-cyber-purple shrink-0">
          <Terminal className="h-6 w-6" />
        </span>
        <div className="space-y-1">
          <h4 className="text-xs font-mono font-bold text-white uppercase">Pratik Rathore</h4>
          <p className="text-[11px] text-gray-400 leading-relaxed">
            Solo developer & security researcher building web platform utilities. Connect on GitHub @pratikrathore200.
          </p>
        </div>
      </div>
    </div>
  );
}
