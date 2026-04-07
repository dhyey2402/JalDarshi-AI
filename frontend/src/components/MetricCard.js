import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

const MetricCard = ({ title, value, unit, status = 'normal' }) => {
  const getStatusColor = () => {
    switch (status) {
      case 'warning':
        return 'text-amber-400';
      case 'critical':
        return 'text-red-400';
      default:
        return 'text-emerald-400';
    }
  };

  const getStatusIcon = () => {
    switch (status) {
      case 'warning':
        return <TrendingUp className="w-5 h-5 text-amber-400" />;
      case 'critical':
        return <TrendingUp className="w-5 h-5 text-red-400" />;
      default:
        return <Minus className="w-5 h-5 text-emerald-400" />;
    }
  };

  return (
    <div className="card-base card-hover" data-testid={`metric-card-${title.toLowerCase().replace(' ', '-')}`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-xs uppercase tracking-[0.2em] text-zinc-400 font-mono mb-2">
            {title}
          </p>
          <div className="flex items-baseline gap-2">
            <span className={`text-3xl sm:text-4xl font-mono tracking-tighter font-bold ${getStatusColor()}`}>
              {typeof value === 'number' ? value.toFixed(1) : value}
            </span>
            <span className="text-sm text-zinc-500 font-mono">{unit}</span>
          </div>
        </div>
        <div className="flex-shrink-0">
          {getStatusIcon()}
        </div>
      </div>
    </div>
  );
};

export default MetricCard;