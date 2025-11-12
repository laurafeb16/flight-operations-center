import React from 'react';
import { motion } from 'framer-motion';
import { Calendar, TrendingUp, BarChart3, PieChart } from 'lucide-react';

const TimePeriodSelector = ({ selected, onChange }) => {
  const periods = [
    { id: 'total', label: 'Total', icon: PieChart, description: 'Full Year 2023' },
    { id: 'quarterly', label: 'Quarterly', icon: Calendar, description: '4 Quarters' },
    { id: 'monthly', label: 'Monthly', icon: Calendar, description: '12 Months' },
    { id: 'weekly', label: 'Weekly', icon: TrendingUp, description: '52 Weeks' },
    { id: 'daily', label: 'Daily', icon: BarChart3, description: '365 Days' }
  ];

  return (
    <div className="bg-white rounded-2xl shadow-soft p-2 inline-flex gap-1">
      {periods.map((period) => {
        const Icon = period.icon;
        const isSelected = selected === period.id;
        
        return (
          <motion.button
            key={period.id}
            onClick={() => onChange(period.id)}
            className={`
              relative px-6 py-3 rounded-xl font-medium text-sm
              transition-all duration-200 flex items-center gap-2
              ${isSelected 
                ? 'text-slate-900'  // Changed from 'text-white' to 'text-slate-900'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
              }
            `}
            whileHover={{ scale: isSelected ? 1 : 1.02 }}
            whileTap={{ scale: 0.98 }}
          >
            {isSelected && (
              <motion.div
                layoutId="activeTab"
                className="absolute inset-0 bg-primary-100 rounded-xl border border-primary-200"
                transition={{ type: "spring", bounce: 0.2, duration: 0.6 }}
              />
            )}
            <Icon className={`w-4 h-4 ${isSelected ? 'relative z-10' : ''}`} />
            <span className={isSelected ? 'relative z-10' : ''}>
              {period.label}
            </span>
          </motion.button>
        );
      })}
    </div>
  );
};

export default TimePeriodSelector;