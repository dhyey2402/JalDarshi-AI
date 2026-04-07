import React from 'react';
import { Activity, Droplets, Cloud } from 'lucide-react';

const Header = () => {
  return (
    <header
      className="sticky top-0 z-50 w-full border-b border-zinc-800 bg-zinc-950/80 backdrop-blur-xl backdrop-saturate-150 h-16 flex items-center px-6"
      data-testid="app-header"
    >
      <div className="flex items-center gap-3">
        <div className="flex items-center justify-center w-10 h-10 rounded-md bg-blue-600">
          <Droplets className="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 className="text-xl font-black tracking-tighter text-white">
            JalDarshi AI
          </h1>
          <p className="text-xs text-zinc-400 font-mono">Real-time flood forecasting</p>
        </div>
      </div>
      <div className="ml-auto flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-md bg-teal-500/10 border border-teal-500/30">
          <Cloud className="w-3.5 h-3.5 text-teal-400" />
          <span className="text-xs font-mono text-teal-400">Open-Meteo</span>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-emerald-500/10 border border-emerald-500/30">
          <Activity className="w-4 h-4 text-emerald-400" />
          <span className="text-xs font-mono text-emerald-400" data-testid="system-status">v3.0</span>
        </div>
      </div>
    </header>
  );
};

export default Header;
