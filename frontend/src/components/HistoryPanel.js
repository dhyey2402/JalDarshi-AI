import React from 'react';
import { Clock, AlertTriangle, AlertCircle, CheckCircle } from 'lucide-react';

const HistoryPanel = ({ history }) => {
  const getRiskIcon = (level) => {
    switch (level) {
      case 'HIGH': return <AlertTriangle className="w-4 h-4 text-red-400" />;
      case 'MEDIUM': return <AlertCircle className="w-4 h-4 text-amber-400" />;
      case 'LOW': return <CheckCircle className="w-4 h-4 text-emerald-400" />;
      default: return <Clock className="w-4 h-4 text-zinc-400" />;
    }
  };

  const getRiskColor = (level) => {
    switch (level) {
      case 'HIGH': return 'text-red-400';
      case 'MEDIUM': return 'text-amber-400';
      case 'LOW': return 'text-emerald-400';
      default: return 'text-zinc-400';
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false
    });
  };

  return (
    <div className="card-base" data-testid="history-panel">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xl sm:text-2xl tracking-tight font-semibold text-white">
          Prediction History
        </h3>
        <span className="text-xs text-zinc-400 font-mono">
          {history.length} records
        </span>
      </div>

      {history.length === 0 ? (
        <div className="flex items-center justify-center py-12">
          <p className="text-sm text-zinc-500 font-mono">No prediction history available</p>
        </div>
      ) : (
        <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
          {history.map((record, index) => (
            <div
              key={record.id || index}
              className="flex items-center justify-between p-3 rounded-md bg-zinc-900/50 hover:bg-zinc-900 transition-colors border border-zinc-800 hover:border-zinc-700"
              data-testid={`history-item-${index}`}
            >
              <div className="flex items-center gap-3 flex-1">
                {getRiskIcon(record.risk_level)}
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className={`text-sm font-bold font-mono ${getRiskColor(record.risk_level)}`}>
                      {record.risk_level}
                    </span>
                    <span className="text-xs text-zinc-500">•</span>
                    <span className="text-xs text-zinc-400 font-mono">
                      {formatDate(record.prediction_time)}
                    </span>
                  </div>
                  <div className="flex items-center gap-4 mt-1">
                    <span className="text-xs text-zinc-500">
                      Rain: {record.environmental_data?.rainfall_intensity?.toFixed(1) || 'N/A'} mm/h
                    </span>
                    <span className="text-xs text-zinc-500">
                      River: {record.environmental_data?.river_water_level?.toFixed(1) || 'N/A'} m
                    </span>
                  </div>
                </div>
              </div>
              <div className="text-right">
                <p className="text-xs text-zinc-400 font-mono">
                  {(record.confidence_score * 100).toFixed(0)}%
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      <style jsx="true">{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 6px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: #18181B;
          border-radius: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: #3F3F46;
          border-radius: 3px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: #52525B;
        }
      `}</style>
    </div>
  );
};

export default HistoryPanel;