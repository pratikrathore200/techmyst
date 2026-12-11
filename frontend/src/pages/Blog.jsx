import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Terminal, Newspaper, BookOpen, Clock, Calendar, ArrowRight } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Blog() {
  // Pre-seeded static blog posts database (allows offline operation out-of-the-box!)
  const posts = [
    {
      id: "b1",
      title: "Understanding Server-Side Request Forgery (SSRF) Protection",
      excerpt: "SSRF is one of the most critical vulnerabilities in modern web architectures. Learn how DNS-rebinding attacks bypass standard IP checks and how to write a secure connection backend in Python.",
      date: "August 20, 2026",
      readTime: 6,
      tags: ["security", "ssrf", "python"],
      slug: "understanding-ssrf-protection"
    },
    {
      id: "b2",
      title: "Securing Client Bundles: Searching for Exposed JavaScript Secrets",
      excerpt: "Exposing private API keys in client-side code bundles is a common security oversight. In this tutorial, we demonstrate how credentials scanning regex filters audit static files during CI/CD checks.",
      date: "August 18, 2026",
      readTime: 4,
      tags: ["dev", "secrets", "react"],
      slug: "securing-client-bundles-js-secrets"
    },
    {
      id: "b3",
      title: "Why CORS Misconfigurations Lead to Sensitive Data Extraction",
      excerpt: "CORS controls how foreign origins fetch your backend resources. We explore origin reflection weaknesses, credential leakage, and how to verify cross-origin policies securely.",
      date: "July 29, 2026",
      readTime: 5,
      tags: ["security", "cors", "api"],
      slug: "why-cors-misconfigurations-leak-data"
    }
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-16 space-y-10 font-sans">
      <PageMeta
        title="Security & Dev Blog"
        description="Technical articles and defensive security walkthroughs on TechMyst."
        path="/blog"
      />
      {/* Title */}
      <div className="border-b border-gray-800 pb-5">
        <span className="text-[10px] font-mono text-cyber-purple tracking-widest font-bold">TECH_NEWS_BLOG_CMS</span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-tight">Security & Dev Blog</h1>
        <p className="text-xs text-gray-500 font-mono mt-1">TECHNICAL ARTICLES × DEFENSIVE VULNERABILITY WALKTHROUGHS</p>
      </div>

      {/* Grid of posts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {posts.map((post) => (
          <div
            key={post.id}
            className="flex flex-col justify-between rounded border border-gray-850 bg-cyber-card p-6 glass-panel neon-border-purple"
          >
            <div className="space-y-4">
              {/* Tags and Metadata */}
              <div className="flex flex-wrap items-center gap-3 text-[10px] font-mono text-gray-500">
                <span className="flex items-center gap-1">
                  <Calendar className="h-3.5 w-3.5 text-cyber-purple" />
                  {post.date}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5 text-cyber-cyan" />
                  {post.readTime} min read
                </span>
              </div>

              {/* Title and Excerpt */}
              <h2 className="text-lg font-bold text-white tracking-wide hover:text-cyber-cyan transition-colors">
                <Link to={`/blog/${post.slug}`}>{post.title}</Link>
              </h2>
              <p className="text-xs text-gray-400 leading-relaxed">{post.excerpt}</p>

              {/* Tags */}
              <div className="flex gap-1.5 pt-2">
                {post.tags.map((tag) => (
                  <span
                    key={tag}
                    className="border border-gray-800 rounded bg-black/30 px-2 py-0.5 text-[9px] font-mono text-gray-400 capitalize"
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            </div>

            <Link
              to={`/blog/${post.slug}`}
              className="mt-6 inline-flex items-center gap-1.5 text-xs font-mono font-bold text-cyber-cyan hover:underline"
            >
              Read Article
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
