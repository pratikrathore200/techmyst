import React, { useEffect, useRef } from 'react';
import { Terminal, AlertCircle, CheckCircle, Loader } from 'lucide-react';

export default function ScannerTerminal({ status, target, logs = [], result }) {
  const terminalEndRef = useRef(null);

  useEffect(() => {
    // Auto scroll to bottom of logs
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const getStatusColor = () => {
    switch (status) {
      case 'completed': return 'text-cyber-green border-cyber-green/30 bg-cyber-green/5';
      case 'failed': return 'text-cyber-red border-cyber-red/30 bg-cyber-red/5';
      case 'running': return 'text-cyber-cyan border-cyber-cyan/30 bg-cyber-cyan/5';
      case 'queued': return 'text-cyber-purple border-cyber-purple/30 bg-cyber-purple/5';
      default: return 'text-gray-400 border-gray-800 bg-gray-900/40';
    }
  };

  return (
    <div className="w-full rounded border border-gray-800 bg-[#070b13] shadow-lg font-mono text-sm crt-effect">
      {/* Terminal Title Bar */}
      <div className="flex items-center justify-between border-b border-gray-800 bg-gray-900/60 px-4 py-2 text-xs text-gray-400">
        <div className="flex items-center gap-2">
          <Terminal className="h-3.5 w-3.5 text-cyber-cyan" />
          <span>CONSOLE: {target || 'SESSION_IDLE'}</span>
        </div>
        <div className={`flex items-center gap-1 border rounded-full px-2 py-0.5 capitalize ${getStatusColor()}`}>
          {status === 'running' && <Loader className="h-2.5 w-2.5 animate-spin" />}
          <span>{status}</span>
        </div>
      </div>

      {/* Terminal Logs Content */}
      <div className="h-64 overflow-y-auto p-4 space-y-1.5 scrollbar-thin scrollbar-thumb-gray-800">
        {/* Connection Init */}
        {target && (
          <p className="text-gray-500">
            [SYS] Initializing TechMyst shell on target connection...
          </p>
        )}

        {/* Dynamic Log Lines */}
        {logs.map((log, index) => {
          let color = 'text-gray-300';
          if (log.includes('[ERROR]')) color = 'text-cyber-red';
          else if (log.includes('[OK]') || log.includes('[SUCCESS]')) color = 'text-cyber-green';
          else if (log.includes('[INFO]')) color = 'text-cyber-cyan';
          else if (log.includes('[WARN]')) color = 'text-cyber-pink';

          return (
            <p key={index} className={`${color} leading-relaxed`}>
              {log}
            </p>
          );
        })}

        {/* Current State Indicator */}
        {status === 'queued' && (
          <p className="text-cyber-purple animate-pulse">
            &gt; Waiting in scan queue scheduler...
          </p>
        )}
        {status === 'running' && (
          <div className="flex items-center gap-2 text-cyber-cyan animate-pulse">
            <span>&gt; Scan process active. Executing scripts...</span>
            <Loader className="h-3 w-3 animate-spin" />
          </div>
        )}
        {status === 'completed' && (
          <div className="text-cyber-green space-y-1">
            <p>&gt; [SUCCESS] Pipeline audit completed.</p>
            <p className="text-gray-500">Press EXPORT button below for full report.</p>
          </div>
        )}
        {status === 'failed' && (
          <div className="text-cyber-red space-y-1">
            <p>&gt; [ERROR] Execution terminated prematurely.</p>
            <p className="text-gray-500">Reason: {result?.error || 'Target connection timed out'}</p>
          </div>
        )}

        {/* Dummy div to scroll to */}
        <div ref={terminalEndRef} />
      </div>
    </div>
  );
}
