import React from 'react';
import { motion } from 'framer-motion';
import { Users, Plane, Clock, DollarSign, TrendingUp, AlertTriangle } from 'lucide-react';

const ImpactSummary = ({ data }) => {
  const { impact_summary } = data;
  
  const metrics = [
    {
      icon: Plane,
      label: 'Flights Affected',
      value: impact_summary?.flights_affected || 0,
      color: 'text-blue-500',
      bgColor: 'bg-blue-50'
    },
    {
      icon: Users,
      label: 'Passengers Impacted',
      value: impact_summary?.passengers_affected || 0,
      format: 'compact',
      color: 'text-purple-500',
      bgColor: 'bg-purple-50'
    },
    {
      icon: Clock,
      label: 'Total Delay Minutes',
      value: impact_summary?.total_delay_minutes || 0,
      format: 'compact',
      color: 'text-orange-500',
      bgColor: 'bg-orange-50'
    },
    {
      icon: DollarSign,
      label: 'Estimated Cost',
      value: impact_summary?.estimated_cost_usd || 0,
      format: 'currency',
      color: 'text-green-500',
      bgColor: 'bg-green-50'
    },
    {
      icon: TrendingUp,
      label: 'Avg Delay Increase',
      value: impact_summary?.avg_delay_increase || 0,
      suffix: 'min',
      color: 'text-red-500',
      bgColor: 'bg-red-50'
    }
  ];

  const formatValue = (value, format) => {
    if (format === 'currency') {
      return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        notation: 'compact',
        maximumFractionDigits: 1
      }).format(value);
    }
    
    if (format === 'compact') {
      return new Intl.NumberFormat('en-US', {
        notation: 'compact',
        maximumFractionDigits: 1
      }).format(value);
    }
    
    return new Intl.NumberFormat('en-US').format(value);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="grid grid-cols-2 lg:grid-cols-5 gap-4"
    >
      {metrics.map((metric, index) => (
        <motion.div
          key={metric.label}
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: index * 0.1 }}
          className="bg-white rounded-xl p-4 shadow-sm border border-slate-200"
        >
          <div className="flex items-center justify-between mb-2">
            <div className={`p-2 rounded-lg ${metric.bgColor}`}>
              <metric.icon className={`w-4 h-4 ${metric.color}`} />
            </div>
            {metric.label.includes('Delay') && metric.value > 20 && (
              <AlertTriangle className="w-4 h-4 text-red-500" />
            )}
          </div>
          
          <div>
            <p className="text-2xl font-bold text-slate-900">
              {formatValue(metric.value, metric.format)}
              {metric.suffix && <span className="text-sm font-normal ml-1">{metric.suffix}</span>}
            </p>
            <p className="text-sm text-slate-600 mt-1">{metric.label}</p>
          </div>
        </motion.div>
      ))}
    </motion.div>
  );
};

export default ImpactSummary;