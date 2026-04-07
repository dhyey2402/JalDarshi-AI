import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const TrendChart = ({ title, data, dataKey, color, unit }) => {
  const formatData = (rawData) => {
    return rawData.map(item => ({
      ...item,
      time: new Date(item.timestamp).toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit',
        hour12: false 
      })
    }));
  };

  const formattedData = formatData(data || []);

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-zinc-900 border border-zinc-700 rounded-md p-3 shadow-xl">
          <p className="text-xs text-zinc-400 mb-1">{payload[0].payload.time}</p>
          <p className="text-sm font-mono font-bold text-white">
            {payload[0].value.toFixed(2)} {unit}
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="card-base card-hover" data-testid={`chart-${title.toLowerCase().replace(' ', '-')}`}>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xl sm:text-2xl tracking-tight font-semibold text-white">
          {title}
        </h3>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
          <span className="text-xs text-zinc-400 font-mono">{unit}</span>
        </div>
      </div>

      {formattedData.length === 0 ? (
        <div className="flex items-center justify-center h-48">
          <p className="text-sm text-zinc-500 font-mono">No data available</p>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={formattedData}>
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
            <Line 
              type="linear" 
              dataKey={dataKey} 
              stroke={color} 
              strokeWidth={1.5}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
};

export default TrendChart;