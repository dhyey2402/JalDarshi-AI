import React from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { TrendingUp, TrendingDown, Clock } from 'lucide-react';

const HistoricalTrends = ({ trendData, loading }) => {
  if (loading) {
    return (
      <div className="card-base" data-testid="historical-trends-loading">
        <div className="flex items-center justify-center h-64">
          <p className="text-sm text-zinc-500 font-mono">Loading historical trends...</p>
        </div>
      </div>
    );
  }

  if (!trendData) {
    return (
      <div className="card-base" data-testid="historical-trends-empty">
        <h3 className="text-lg font-semibold text-white mb-2">10-Day Weather Trends</h3>
        <div className="flex items-center justify-center h-48">
          <p className="text-sm text-zinc-500 font-mono">No historical data available</p>
        </div>
      </div>
    );
  }

  const analysis = trendData.trend_analysis || {};
  const hourlyData = (analysis.hourly_data || []).map(d => ({
    ...d,
    time: new Date(d.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    timeDetail: new Date(d.timestamp).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit' }),
  }));

  // Use raw hourly data directly without downsampling
  const sampledData = hourlyData;

  const isTrendUp = analysis.rainfall_trend === 'increasing';

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const d = payload[0].payload;
      return (
        <div className="bg-zinc-900 border border-zinc-700 rounded-md p-3 shadow-xl">
          <p className="text-xs text-zinc-400 mb-2 font-mono">{d.timeDetail}</p>
          <div className="space-y-1">
            <div className="flex justify-between gap-4">
              <span className="text-xs text-blue-400">Rain</span>
              <span className="text-xs font-mono text-white">{d.rainfall} mm/h</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-xs text-amber-400">Temp</span>
              <span className="text-xs font-mono text-white">{d.temperature}C</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-xs text-teal-400">Humidity</span>
              <span className="text-xs font-mono text-white">{d.humidity}%</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="card-base" data-testid="historical-trends">
      <div className="flex items-center justify-between mb-1">
        <div className="flex items-center gap-2">
          <Clock className="w-5 h-5 text-teal-400" />
          <h3 className="text-lg font-semibold text-white">10-Day Weather Trends</h3>
        </div>
        <span className="text-xs text-zinc-500 font-mono">Real-World Data (RAW)</span>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-2">
        <div className="rounded-md bg-zinc-900/50 border border-zinc-800 p-2.5">
          <p className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Total Rain</p>
          <p className="text-lg font-mono font-bold text-blue-400">{analysis.total_rainfall?.toFixed(1) || 0}<span className="text-xs text-zinc-500 ml-1">mm</span></p>
        </div>
        <div className="rounded-md bg-zinc-900/50 border border-zinc-800 p-2.5">
          <p className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Avg Rain</p>
          <p className="text-lg font-mono font-bold text-blue-400">{analysis.avg_rainfall?.toFixed(2) || 0}<span className="text-xs text-zinc-500 ml-1">mm/h</span></p>
        </div>
        <div className="rounded-md bg-zinc-900/50 border border-zinc-800 p-2.5">
          <p className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Last 24h</p>
          <p className="text-lg font-mono font-bold text-white">{analysis.last_24h_rainfall?.toFixed(1) || 0}<span className="text-xs text-zinc-500 ml-1">mm</span></p>
        </div>
        <div className="rounded-md bg-zinc-900/50 border border-zinc-800 p-2.5">
          <p className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Trend</p>
          <div className="flex items-center gap-1.5">
            {isTrendUp ? (
              <TrendingUp className="w-4 h-4 text-red-400" />
            ) : (
              <TrendingDown className="w-4 h-4 text-emerald-400" />
            )}
            <p className={`text-sm font-mono font-bold ${isTrendUp ? 'text-red-400' : 'text-emerald-400'}`}>
              {analysis.rainfall_trend || 'N/A'}
            </p>
          </div>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={sampledData}>
          <defs>
            <linearGradient id="rainGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="tempGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.2} />
              <stop offset="95%" stopColor="#F59E0B" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#27272A" />
          <XAxis
            dataKey="time"
            stroke="#71717A"
            style={{ fontSize: '10px', fontFamily: 'JetBrains Mono' }}
            tickLine={false}
          />
          <YAxis
            stroke="#71717A"
            style={{ fontSize: '10px', fontFamily: 'JetBrains Mono' }}
            tickLine={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            wrapperStyle={{ fontSize: '10px', fontFamily: 'JetBrains Mono' }}
          />
          <Area type="linear" dataKey="rainfall" name="Rainfall mm/h" stroke="#3B82F6" fill="url(#rainGrad)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
          <Area type="linear" dataKey="temperature" name="Temp C" stroke="#F59E0B" fill="url(#tempGrad)" strokeWidth={1} dot={false} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default HistoricalTrends;
