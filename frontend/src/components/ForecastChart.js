import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { CloudRain, AlertTriangle, CheckCircle, AlertCircle } from 'lucide-react';

const ForecastChart = ({ forecastData, loading }) => {
  if (loading) {
    return (
      <div className="card-base" data-testid="forecast-chart-loading">
        <div className="flex items-center justify-center h-64">
          <p className="text-sm text-zinc-500 font-mono">Loading 7-day forecast...</p>
        </div>
      </div>
    );
  }

  if (!forecastData || forecastData.length === 0) {
    return (
      <div className="card-base" data-testid="forecast-chart-empty">
        <h3 className="text-lg font-semibold text-white mb-2">7-Day Flood Forecast</h3>
        <div className="flex items-center justify-center h-48">
          <p className="text-sm text-zinc-500 font-mono">No forecast data available</p>
        </div>
      </div>
    );
  }

  const getRiskColor = (level) => {
    switch (level) {
      case 'HIGH': return '#EF4444';
      case 'MEDIUM': return '#F59E0B';
      case 'LOW': return '#10B981';
      default: return '#6B7280';
    }
  };

  const getRiskIcon = (level) => {
    switch (level) {
      case 'HIGH': return AlertTriangle;
      case 'MEDIUM': return AlertCircle;
      default: return CheckCircle;
    }
  };

  const chartData = forecastData.map(d => ({
    ...d,
    name: d.day,
    displayDate: new Date(d.date).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }),
    prob_pct: Math.round(d.flood_probability * 100),
  }));

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const d = payload[0].payload;
      return (
        <div className="bg-zinc-900 border border-zinc-700 rounded-md p-3 shadow-xl min-w-[180px]">
          <p className="text-xs text-zinc-400 mb-2 font-mono">{d.displayDate}</p>
          <div className="space-y-1.5">
            <div className="flex justify-between">
              <span className="text-xs text-zinc-400">Risk</span>
              <span className="text-xs font-bold" style={{ color: getRiskColor(d.risk_level) }}>{d.risk_level}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-xs text-zinc-400">Flood Prob</span>
              <span className="text-xs font-mono text-white">{d.prob_pct}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-xs text-zinc-400">Avg Rain</span>
              <span className="text-xs font-mono text-white">{d.avg_rainfall_mm} mm</span>
            </div>
            <div className="flex justify-between">
              <span className="text-xs text-zinc-400">Trend</span>
              <span className="text-xs font-mono text-white">{d.rain_trend}</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="card-base" data-testid="forecast-chart">
      <div className="flex items-center justify-between mb-1">
        <div className="flex items-center gap-2">
          <CloudRain className="w-5 h-5 text-blue-400" />
          <h3 className="text-lg font-semibold text-white">7-Day Flood Forecast</h3>
        </div>
        <span className="text-xs text-zinc-500 font-mono">AI + ARIMA Blended</span>
      </div>

      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={chartData} barSize={36}>
          <CartesianGrid strokeDasharray="3 3" stroke="#27272A" vertical={false} />
          <XAxis
            dataKey="displayDate"
            stroke="#71717A"
            style={{ fontSize: '10px', fontFamily: 'JetBrains Mono' }}
            tickLine={false}
          />
          <YAxis
            stroke="#71717A"
            style={{ fontSize: '10px', fontFamily: 'JetBrains Mono' }}
            tickLine={false}
            domain={[0, 100]}
            tickFormatter={(v) => `${v}%`}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
          <Bar dataKey="prob_pct" radius={[4, 4, 0, 0]}>
            {chartData.map((entry, index) => (
              <Cell key={index} fill={getRiskColor(entry.risk_level)} fillOpacity={0.8} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      <div className="flex gap-2 flex-wrap mt-1">
        {forecastData.map((d, i) => {
          const Icon = getRiskIcon(d.risk_level);
          return (
            <div
              key={i}
              className="flex items-center gap-1.5 px-2 py-1 rounded border text-xs font-mono"
              style={{
                borderColor: getRiskColor(d.risk_level) + '40',
                backgroundColor: getRiskColor(d.risk_level) + '10',
                color: getRiskColor(d.risk_level),
              }}
              data-testid={`forecast-day-${i + 1}`}
            >
              <Icon className="w-3 h-3" />
              {d.day}: {d.risk_level}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ForecastChart;
