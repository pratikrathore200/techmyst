import React, { useState, useEffect } from 'react';
import { Terminal, Newspaper, ExternalLink, RefreshCw, AlertTriangle, Eye } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function News() {
  const [stories, setStories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [source, setSource] = useState('api');

  useEffect(() => {
    fetchNews();
  }, []);

  const fetchNews = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/news`);
      const data = await response.json();
      if (data.success && data.stories) {
        setStories(data.stories);
        setSource(data.source);
      } else {
        throw new Error(data.detail || "Empty news feed returned from API.");
      }
    } catch (err) {
      setError("Failed to fetch Hacker News feed. Server side caching might be resolving. Try refreshing.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-16 space-y-8 font-sans">
      <PageMeta
        title="Tech News"
        description="Cached top stories from Hacker News curated on TechMyst."
        path="/news"
      />
      {/* Title */}
      <div className="flex justify-between items-end border-b border-gray-800 pb-5">
        <div>
          <span className="text-[10px] font-mono text-cyber-cyan tracking-widest font-bold">INTEGRATED_NEWS_FEED</span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white uppercase tracking-tight">Hacker News Terminal</h1>
          <p className="text-xs text-gray-500 font-mono mt-1">REAL-TIME FEEDS FROM HACKER NEWS INTERFACES (SOURCE: {source.toUpperCase()})</p>
        </div>
        <button
          onClick={fetchNews}
          disabled={loading}
          className="rounded border border-gray-850 px-3 py-1.5 font-mono text-[10px] text-gray-400 hover:text-white hover:border-gray-700 transition-all flex items-center gap-1.5 shrink-0"
        >
          <RefreshCw className={`h-3 w-3 ${loading ? 'animate-spin' : ''}`} />
          Reload
        </button>
      </div>

      {/* Stories list */}
      {loading ? (
        <div className="space-y-4 font-mono text-xs text-gray-500">
          {[1, 2, 3, 4, 5].map(n => (
            <div key={n} className="h-16 rounded border border-gray-900 bg-cyber-card/40 animate-pulse" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded border border-cyber-red/20 bg-cyber-red/5 p-6 text-center font-mono text-xs text-gray-400 space-y-2">
          <AlertTriangle className="h-6 w-6 text-cyber-red mx-auto" />
          <p>{error}</p>
        </div>
      ) : (
        <div className="space-y-4 font-mono text-xs">
          {stories.map((story, idx) => (
            <div
              key={story.id}
              className="flex items-center justify-between gap-4 rounded border border-gray-850 bg-cyber-card p-4 hover:border-cyber-cyan/50 hover:bg-cyber-cyan/5 transition-all"
            >
              <div className="space-y-1.5 min-w-0">
                <a
                  href={story.url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-sans font-bold text-sm text-white hover:text-cyber-cyan transition-colors flex items-center gap-1.5"
                >
                  <span className="text-cyber-cyan">{idx + 1}.</span>
                  <span className="truncate">{story.title}</span>
                  <ExternalLink className="h-3 w-3 text-gray-600 shrink-0" />
                </a>
                <div className="flex gap-3 text-[10px] text-gray-500">
                  <span>score: <strong className="text-cyber-purple">{story.score}</strong></span>
                  <span>by: <strong className="text-gray-400">{story.by}</strong></span>
                  <span>{new Date(story.time * 1000).toLocaleTimeString()}</span>
                </div>
              </div>
            </div>
          ))}

          {stories.length === 0 && (
            <p className="text-center text-gray-500 py-12">No current stories found. Check again shortly.</p>
          )}
        </div>
      )}
    </div>
  );
}
