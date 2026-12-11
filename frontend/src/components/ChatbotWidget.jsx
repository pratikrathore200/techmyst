import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, Send, X, Bot, Shield, Loader } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function ChatbotWidget() {
  const { token } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Welcome to TechMyst Terminal. I am your AI security & code audit bot. How can I help you secure or build your application today?"
    }
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [offline, setOffline] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isOpen]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setSending(true);

    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({
          messages: [...messages, userMessage].map(m => ({ role: m.role, content: m.content }))
        })
      });

      const data = await response.json();

      if (data.offline || response.status === 503) {
        setOffline(true);
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: data.message?.content || "Assistant offline: AI service is not configured on this server."
        }]);
      } else if (data.success && data.message) {
        setOffline(false);
        setMessages(prev => [...prev, data.message]);
      } else {
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: data.message?.content || "Assistant temporarily unavailable. Please try again shortly."
        }]);
      }
    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: "Error: Failed to reach TechMyst AI proxy. Check local network connection."
      }]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-50 font-sans">
      {/* Floating Toggle Icon */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="flex h-14 w-14 items-center justify-center rounded-full bg-cyber-purple text-white shadow-neon-purple hover:bg-cyber-purple/90 transition-all duration-300 transform hover:scale-105"
        >
          <Bot className="h-6 w-6" />
        </button>
      )}

      {/* Expanded Chat Box */}
      {isOpen && (
        <div className="flex h-[450px] w-80 sm:w-96 flex-col rounded border border-gray-800 bg-[#070b13] shadow-2xl overflow-hidden glass-panel neon-border-purple">
          {/* Header */}
          <div className="flex items-center justify-between border-b border-gray-800 bg-gray-900/80 px-4 py-3">
            <div className="flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded bg-cyber-purple shadow-neon-purple">
                <Shield className="h-4 w-4 text-white" />
              </span>
              <div>
                <h3 className="text-xs font-mono font-bold text-white">TECHMYST CO-PILOT</h3>
                <p className={`text-[10px] font-mono ${offline ? 'text-cyber-red' : 'text-cyber-cyan'}`}>
                  {offline ? 'ASSISTANT_OFFLINE' : 'SECURE_SHELL_V1'}
                </p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="text-gray-400 hover:text-white transition-colors"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Message List */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin scrollbar-thumb-gray-800">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded px-3 py-2 text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-cyber-purple/20 border border-cyber-purple/30 text-white font-medium'
                      : 'bg-gray-900/60 border border-gray-800 text-gray-300 font-mono'
                  }`}
                >
                  <p className="whitespace-pre-line text-xs">{msg.content}</p>
                </div>
              </div>
            ))}
            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded bg-gray-900/60 border border-gray-800 px-3 py-2 text-xs text-cyber-cyan font-mono">
                  <Loader className="h-3.5 w-3.5 animate-spin" />
                  <span>Thinking...</span>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Message Form */}
          <form onSubmit={handleSend} className="border-t border-gray-800 bg-[#030712] p-3 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about security, configs, commands..."
              disabled={sending}
              className="flex-1 rounded border border-gray-800 bg-gray-900/40 px-3 py-2 text-xs text-white placeholder-gray-600 focus:border-cyber-purple focus:outline-none transition-colors"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="flex h-8 w-8 items-center justify-center rounded bg-cyber-purple text-white hover:bg-cyber-purple/90 disabled:opacity-50 transition-colors"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
