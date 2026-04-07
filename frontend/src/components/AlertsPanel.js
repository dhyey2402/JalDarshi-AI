import React from 'react';
import { Bell, AlertTriangle, AlertCircle, Info, X } from 'lucide-react';

const AlertsPanel = ({ alerts, loading }) => {
  if (loading) {
    return (
      <div className="card-base" data-testid="alerts-loading">
        <div className="flex items-center justify-center h-32">
          <p className="text-sm text-zinc-500 font-mono">Loading alerts...</p>
        </div>
      </div>
    );
  }

  const alertList = alerts?.alerts || [];

  const getSeverityConfig = (severity) => {
    switch (severity) {
      case 'critical':
        return { icon: AlertTriangle, color: 'text-red-400', bg: 'bg-red-500/10', border: 'border-red-500/30' };
      case 'warning':
        return { icon: AlertCircle, color: 'text-amber-400', bg: 'bg-amber-500/10', border: 'border-amber-500/30' };
      default:
        return { icon: Info, color: 'text-blue-400', bg: 'bg-blue-500/10', border: 'border-blue-500/30' };
    }
  };

  return (
    <div className="card-base" data-testid="alerts-panel">
      <div className="flex items-center justify-between mb-1">
        <div className="flex items-center gap-2">
          <Bell className="w-5 h-5 text-amber-400" />
          <h3 className="text-lg font-semibold text-white">Flood Alerts</h3>
        </div>
        <span className="text-xs font-mono text-zinc-500">{alertList.length} active</span>
      </div>

      {alertList.length === 0 ? (
        <div className="flex items-center justify-center py-6">
          <p className="text-sm text-zinc-500 font-mono">No active alerts</p>
        </div>
      ) : (
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {alertList.map((alert, i) => {
            const config = getSeverityConfig(alert.severity);
            const Icon = config.icon;
            return (
              <div
                key={alert.id || i}
                className={`flex items-start gap-3 p-3 rounded-md border ${config.bg} ${config.border}`}
                data-testid={`alert-item-${i}`}
              >
                <Icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${config.color}`} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white leading-snug">{alert.message}</p>
                  <p className="text-[10px] text-zinc-500 font-mono mt-1">
                    {new Date(alert.triggered_at).toLocaleString()} - {alert.alert_type}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default AlertsPanel;
