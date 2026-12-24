import React from 'react';
import { Wifi, WifiOff, RefreshCw } from 'lucide-react';
import { formatRelativeUpdated } from './format';

/** Small connection-state pill for the header — live / reconnecting / connecting. */
function ConnectionStatus({ connected, usingFallback, lastUpdated }) {
  let label = 'Connecting...';
  let Icon = RefreshCw;
  let color = 'text-gray-300';
  let dot = 'bg-gray-400';
  let spin = true;

  if (connected) {
    label = 'Live';
    Icon = Wifi;
    color = 'text-green-400';
    dot = 'bg-green-400';
    spin = false;
  } else if (usingFallback) {
    label = 'Reconnecting';
    Icon = RefreshCw;
    color = 'text-yellow-400';
    dot = 'bg-yellow-400';
    spin = true;
  } else {
    label = 'Offline';
    Icon = WifiOff;
    color = 'text-red-400';
    dot = 'bg-red-400';
    spin = false;
  }

  return (
    <div className="flex items-center gap-1.5" title={lastUpdated ? `Last update ${formatRelativeUpdated(lastUpdated)}` : undefined}>
      <div className={`w-1.5 h-1.5 rounded-full ${dot} ${connected ? 'animate-pulse' : ''}`} />
      <Icon className={`w-3.5 h-3.5 ${color} ${spin ? 'animate-spin' : ''}`} />
      <span className={`text-[11px] font-medium hidden sm:inline ${color}`}>{label}</span>
    </div>
  );
}

export default ConnectionStatus;
