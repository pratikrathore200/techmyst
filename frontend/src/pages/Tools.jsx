import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Search, ShieldAlert, ExternalLink, ShieldCheck, Terminal, Filter } from 'lucide-react';
import PageMeta from '../components/PageMeta';

export default function Tools() {
  const [searchTerm, setSearchTerm] = useState('');
  const [activeTab, setActiveTab] = useState('all'); // 'all', 'native', 'third-party'
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);

  // Fallback local list of tools in case DB connection is loading
  const localTools = [
    { name: "Headers Checker", slug: "headers-checker", category: "Security", description: "Audit HTTP response security headers for CSP, HSTS, X-Frame-Options configurations.", is_native: true, url: "/tools/headers-checker" },
    { name: "Subdomain Enumerator", slug: "subdomain-enumerator", category: "Security", description: "Query passive crt.sh certificate logs and API endpoints for target subdomains.", is_native: true, url: "/tools/subdomain-enumerator" },
    { name: "Path Fuzzer", slug: "directory-fuzzer", category: "Security", description: "Perform concurrency-controlled fuzzing on target web paths to locate files.", is_native: true, coming_soon: true, url: "/tools/directory-fuzzer" },
    { name: "JS Secrets Scanner", slug: "js-secrets-scanner", category: "Security", description: "Download and parse Javascript files to find exposed secrets and tokens.", is_native: true, url: "/tools/js-secrets-scanner" },
    { name: "CORS Checker", slug: "cors-checker", category: "Security", description: "Evaluate cross-origin configuration policies for reflection leaks.", is_native: true, url: "/tools/cors-checker" },
    { name: "SSRF Collaborator", slug: "ssrf-collaborator", category: "Security", description: "Generate custom callback listeners to identify server-side request behavior.", is_native: true, url: "/tools/ssrf-collaborator" },
    
    // Third-party curations
    { name: "Nmap Host Scanner", slug: "nmap", category: "Dev", description: "Free and open-source utility for network discovery and security auditing.", is_native: false, url: "https://nmap.org" },
    { name: "Burp Suite Community", slug: "burp-suite", category: "Security", description: "Industry-standard platform for web application security penetration testing.", is_native: false, url: "https://portswigger.net/burp" },
    { name: "CyberChef Kitchen", slug: "cyberchef", category: "Dev", description: "A web app for encryption, encoding, compression, and analysis operations.", is_native: false, url: "https://gchq.github.io/CyberChef/" },
    { name: "AlienVault OTX", slug: "alienvault", category: "Intel", description: "Open Threat Exchange platform sharing community-driven threat intelligence.", is_native: false, url: "https://otx.alienvault.com" },
    { name: "Shodan IO", slug: "shodan", category: "Intel", description: "Search engine for internet-connected devices and open service ports.", is_native: false, url: "https://www.shodan.io" }
  ];

  useEffect(() => {
    const fetchTools = async () => {
      try {
        const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/tools`);
        const data = await response.json();
        if (data.success && data.tools && data.tools.length > 0) {
          setTools(data.tools);
        } else {
          setTools(localTools);
        }
      } catch (err) {
        setTools(localTools);
      } finally {
        setLoading(false);
      }
    };
    fetchTools();
  }, []);

  const categories = ['all', 'Security', 'Dev', 'Intel'];

  const filteredTools = tools.filter(tool => {
    // 1. Tab filter
    if (activeTab === 'native' && !tool.is_native) return false;
    if (activeTab === 'third-party' && tool.is_native) return false;

    // 2. Category filter
    if (selectedCategory !== 'all' && tool.category.toLowerCase() !== selectedCategory.toLowerCase()) return false;

    // 3. Search term filter
    const matchesSearch = tool.name.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          tool.description.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesSearch;
  });

  return (
    <div className="space-y-10 py-10 px-4 max-w-7xl mx-auto font-sans">
      <PageMeta
        title="Tools Directory"
        description="Browse TechMyst native security scanners and curated third-party developer utilities."
        path="/tools"
      />
      {/* Title */}
      <div>
        <h1 className="text-3xl font-extrabold text-white uppercase tracking-tight">Tools Directory</h1>
        <p className="text-xs text-gray-500 font-mono mt-1">NATIVE SECURE SCANNING ENGINES × CURATED SECURITY UTILITIES</p>
      </div>

      {/* Filter Toolbar */}
      <div className="flex flex-col md:flex-row justify-between gap-4 border-b border-gray-800 pb-6 font-mono text-xs">
        {/* Tabs */}
        <div className="flex gap-2">
          {['all', 'native', 'third-party'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`rounded px-4 py-2 capitalize font-semibold transition-colors ${
                activeTab === tab ? 'bg-cyber-cyan text-black shadow-neon-cyan' : 'border border-gray-850 text-gray-400 hover:text-white'
              }`}
            >
              {tab.replace('-', ' ')}
            </button>
          ))}
        </div>

        {/* Search & Category select */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Categories */}
          <div className="flex items-center gap-1.5 border border-gray-800 rounded px-2.5 py-2 text-gray-400">
            <Filter className="h-3.5 w-3.5" />
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="bg-transparent focus:outline-none capitalize text-gray-400 text-xs font-semibold cursor-pointer"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat} className="bg-[#070b13] text-gray-300 capitalize">{cat}</option>
              ))}
            </select>
          </div>

          {/* Search */}
          <div className="flex items-center gap-2 border border-gray-800 bg-black/20 rounded px-3 py-2 text-gray-400 w-full sm:w-64 focus-within:border-cyber-cyan transition-colors">
            <Search className="h-4 w-4 text-gray-500" />
            <input
              type="text"
              placeholder="Search tools..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="bg-transparent focus:outline-none text-white text-xs w-full"
            />
          </div>
        </div>
      </div>

      {/* Grid List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {[1, 2, 3, 4].map(n => (
            <div key={n} className="h-40 rounded border border-gray-850 bg-cyber-card animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredTools.map((tool) => (
            <div
              key={tool.slug}
              className={`flex flex-col justify-between rounded border p-6 glass-panel transition-all ${
                tool.is_native 
                  ? 'border-cyber-purple/20 bg-cyber-purple/5 hover:border-cyber-purple/60 shadow-lg' 
                  : 'border-gray-850 bg-cyber-card hover:border-gray-700'
              }`}
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className={`text-[9px] font-mono border rounded px-1.5 py-0.5 uppercase tracking-wider ${
                    tool.is_native ? 'border-cyber-purple/30 text-cyber-purple bg-cyber-purple/5' : 'border-gray-700 text-gray-500'
                  }`}>
                    {tool.category}
                  </span>
                  
                  {tool.coming_soon ? (
                    <span className="text-[10px] font-mono text-cyber-purple border border-cyber-purple/30 bg-cyber-purple/10 rounded px-1.5 py-0.5 font-semibold">
                      COMING SOON
                    </span>
                  ) : tool.is_native ? (
                    <span className="flex items-center gap-1 text-[10px] font-mono text-cyber-cyan font-semibold">
                      <ShieldCheck className="h-3.5 w-3.5" />
                      NATIVE SCANNER
                    </span>
                  ) : (
                    <span className="text-[10px] font-mono text-gray-500 flex items-center gap-1">
                      <ExternalLink className="h-3 w-3" />
                      THIRD PARTY
                    </span>
                  )}
                </div>

                <h3 className="text-lg font-bold text-white tracking-wide">{tool.name}</h3>
                <p className="text-xs text-gray-400 leading-relaxed">{tool.description}</p>
              </div>

              <div className="mt-6 pt-4 border-t border-gray-900/60 flex justify-between items-center">
                {tool.is_native ? (
                  <Link
                    to={tool.url}
                    className="inline-flex items-center gap-1.5 text-xs font-mono font-bold text-cyber-cyan hover:underline"
                  >
                    <Terminal className="h-3.5 w-3.5" />
                    Open Console
                  </Link>
                ) : (
                  <a
                    href={tool.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-mono text-gray-400 hover:text-white hover:underline"
                  >
                    Visit Tool Website
                    <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
          ))}

          {filteredTools.length === 0 && (
            <div className="col-span-full rounded border border-cyber-red/20 bg-cyber-red/5 p-8 text-center text-gray-400 font-mono text-xs">
              <ShieldAlert className="h-8 w-8 text-cyber-red mx-auto mb-2" />
              NO SEARCH RESULTS MATCHING "{searchTerm.toUpperCase()}"
            </div>
          )}
        </div>
      )}
    </div>
  );
}
