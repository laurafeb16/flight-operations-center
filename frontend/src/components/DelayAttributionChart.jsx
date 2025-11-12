import React from 'react';
import { PieChart as RechartsPie, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';
import { formatNumber } from '../utils/formatters';

const DelayAttributionChart = ({ data }) => {
  const COLORS = ['#1e40af', '#0ea5e9', '#06b6d4', '#10b981', '#f59e0b'];
  
  // Calculate total delays first
  const totalDelays = 
    (data.total_carrier_delay_min || 0) +
    (data.total_weather_delay_min || 0) +
    (data.total_nas_delay_min || 0) +
    (data.total_security_delay_min || 0) +
    (data.total_last_aircraft_delay_min || 0);
  
  const chartData = [
    { name: 'Carrier', value: data.total_carrier_delay_min },
    { name: 'Weather', value: data.total_weather_delay_min },
    { name: 'NAS', value: data.total_nas_delay_min },
    { name: 'Security', value: data.total_security_delay_min },
    { name: 'Late Aircraft', value: data.total_last_aircraft_delay_min }
  ].filter(item => item.value > 0)
  .map(item => ({
    ...item,
    displayPercent: (item.value / totalDelays * 100) < 0.1 ? '<0.1%' : `${(item.value / totalDelays * 100).toFixed(1)}%`
  }));

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload?.[0]) {
      return (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200"
        >
          <p className="text-sm font-semibold text-slate-900">
            {payload[0].name}
          </p>
          <p className="text-lg font-bold text-primary-600">
            {formatNumber(payload[0].value)} min
          </p>
          {/* Optional: Show percentage in tooltip */}
          <p className="text-sm text-slate-600 mt-1">
            {((payload[0].value / totalDelays) * 100).toFixed(1)}% of total delays
          </p>
        </motion.div>
      );
    }
    return null;
  };

  const CustomLegend = ({ payload }) => (
    <motion.div 
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.5 }}
      className="flex flex-wrap justify-center gap-4 mt-4"
    >
      {payload.map((entry, index) => (
        <div key={`legend-${index}`} className="flex items-center gap-2">
          <div 
            className="w-3 h-3 rounded-full"
            style={{ backgroundColor: entry.color }}
          />
          <span className="text-sm text-slate-700">{entry.value}</span>
        </div>
      ))}
    </motion.div>
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl p-6 shadow-card h-full flex flex-col" // Added h-full and flex-col
    >
      <h3 className="text-lg font-semibold text-slate-900 mb-4">Delay Attribution</h3>
      
      {/* Chart container that grows to fill space */}
      <div className="flex-1 min-h-0"> 
        <ResponsiveContainer width="100%" height="100%"> 
          <RechartsPie>
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
              labelLine={false}
              label={({ displayPercent }) => displayPercent} // Fixed: back to simple percentage display
              outerRadius={110} // Slightly increased for better visibility
              innerRadius={60}
              paddingAngle={2}
              fill="#8884d8"
              dataKey="value"
              animationBegin={0}
              animationDuration={800}
              animationEasing="ease-out"
            >
              {chartData.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={COLORS[index % COLORS.length]} 
                  stroke="#ffffff"
                  strokeWidth={2}
                />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
            <Legend content={<CustomLegend />} />
          </RechartsPie>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
};

export default DelayAttributionChart;