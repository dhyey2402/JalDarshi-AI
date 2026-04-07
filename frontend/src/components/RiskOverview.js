import React from 'react';
import { AlertTriangle, CheckCircle, AlertCircle } from 'lucide-react';

const RiskOverview = ({ riskLevel, probability, confidence, probabilities }) => {
  const getRiskConfig = (level) => {
    switch (level) {
      case 'HIGH':
        return {
          color: 'text-red-400',
          bg: 'bg-red-500/10',
          border: 'border-red-500/30',
          icon: AlertTriangle,
          pulseClass: 'pulse-high-risk'
        };
      case 'MEDIUM':
        return {
          color: 'text-amber-400',
          bg: 'bg-amber-500/10',
          border: 'border-amber-500/30',
          icon: AlertCircle,
          pulseClass: ''
        };
      case 'LOW':
      default:
        return {
          color: 'text-emerald-400',
          bg: 'bg-emerald-500/10',
          border: 'border-emerald-500/30',
          icon: CheckCircle,
          pulseClass: ''
        };
    }
  };

  const config = getRiskConfig(riskLevel);
  const Icon = config.icon;

  return (
    <div 
      className={`card-base h-full ${config.bg} ${config.border} ${config.pulseClass}`}
      data-testid="risk-overview-card"
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-zinc-400 font-mono mb-2">
            Flood Risk Level
          </p>
          <div className="flex items-center gap-3">
            <Icon className={`w-8 h-8 ${config.color}`} data-testid="risk-icon" />
            <h3 
              className={`text-4xl sm:text-5xl font-black tracking-tighter ${config.color}`}
              data-testid="risk-level"
            >
              {riskLevel}
            </h3>
          </div>
        </div>
      </div>

      <div className="mt-6 space-y-4">
        <div>
          <div className="flex justify-between items-center mb-2">
            <span className="text-xs uppercase tracking-widest text-zinc-400 font-mono">Probability</span>
            <span className="text-sm font-mono text-white" data-testid="risk-probability">
              {(probability * 100).toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-zinc-800 rounded-full h-2 overflow-hidden">
            <div
              className={`h-full ${config.bg.replace('/10', '')} transition-all duration-500`}
              style={{ width: `${probability * 100}%` }}
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between items-center mb-2">
            <span className="text-xs uppercase tracking-widest text-zinc-400 font-mono">Confidence</span>
            <span className="text-sm font-mono text-white" data-testid="confidence-score">
              {(confidence * 100).toFixed(1)}%
            </span>
          </div>
          <div className="w-full bg-zinc-800 rounded-full h-2 overflow-hidden">
            <div
              className="h-full bg-blue-600 transition-all duration-500"
              style={{ width: `${confidence * 100}%` }}
            />
          </div>
        </div>
      </div>

      {probabilities && Object.keys(probabilities).length > 0 && (
        <div className="mt-6 pt-6 border-t border-zinc-800">
          <p className="text-xs uppercase tracking-[0.2em] text-zinc-400 font-mono mb-3">
            All Probabilities
          </p>
          <div className="space-y-2">
            {Object.entries(probabilities).map(([level, prob]) => (
              <div key={level} className="flex justify-between items-center">
                <span className={`text-sm font-medium ${getRiskConfig(level).color}`}>{level}</span>
                <span className="text-sm font-mono text-zinc-300">{(prob * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default RiskOverview;