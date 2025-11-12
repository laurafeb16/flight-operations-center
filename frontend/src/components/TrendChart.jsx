import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const TrendChart = ({ data, viewMode }) => {
  const chartData = data.map((item, index) => ({
    name: viewMode === 'monthly' ? item.period_start_date : `${index + 1}`,
    flights: item.total_flights,
    onTime: parseFloat(item.on_time_pct),
    avgDelay: parseFloat(item.avg_arrival_delay_min)
  }));

  // Show fewer data points for daily view to avoid cluttering
  const displayData = viewMode === 'daily' 
    ? chartData.filter((_, i) => i % 7 === 0) 
    : chartData;

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload?.length) {
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200">
          <p className="text-sm font-semibold text-slate-900 mb-2">{label}</p>
          {payload.map((entry, index) => (
            <div key={index} className="flex items-center justify-between gap-4 mb-1">
              <span className="text-xs text-slate-600">{entry.name}:</span>
              <span className="text-sm font-bold" style={{ color: entry.color }}>
                {entry.value.toFixed(1)}
                {entry.name.includes('%') ? '%' : entry.name.includes('Delay') ? ' min' : ''}
              </span>
            </div>
          ))}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-white rounded-2xl p-6 shadow-card">
      <h3 className="text-lg font-semibold text-slate-900 mb-4">Performance Trends</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={displayData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis 
            dataKey="name" 
            stroke="#64748b" 
            style={{ fontSize: '12px' }}
            angle={viewMode === 'monthly' ? -45 : 0}
            textAnchor={viewMode === 'monthly' ? 'end' : 'middle'}
            height={viewMode === 'monthly' ? 60 : 30}
          />
          <YAxis yAxisId="left" stroke="#64748b" style={{ fontSize: '12px' }} />
          <YAxis yAxisId="right" orientation="right" stroke="#64748b" style={{ fontSize: '12px' }} />
          <Tooltip content={<CustomTooltip />} />
          <Legend />
          <Line 
            yAxisId="left" 
            type="monotone" 
            dataKey="onTime" 
            stroke="#10b981" 
            strokeWidth={3}
            name="On-Time %"
            dot={{ fill: '#10b981', r: 4 }}
            animationDuration={1000}
          />
          <Line 
            yAxisId="right" 
            type="monotone" 
            dataKey="avgDelay" 
            stroke="#f43f5e" 
            strokeWidth={3}
            name="Avg Delay (min)"
            dot={{ fill: '#f43f5e', r: 4 }}
            animationDuration={1000}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default TrendChart;