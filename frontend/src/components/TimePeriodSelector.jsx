import React from 'react';
import { motion } from 'framer-motion';
import { Calendar, TrendingUp, BarChart3, PieChart } from 'lucide-react';

const TimePeriodSelector = ({ selected, onChange }) => {
  const periods = [
    { id: 'total', label: 'Total', description: 'Full Year 2023' },
    { id: 'quarterly', label: 'Quarterly', description: '4 Quarters' },
    { id: 'monthly', label: 'Monthly', description: '12 Months' },
    { id: 'weekly', label: 'Weekly', description: '52 Weeks' },
    { id: 'daily', label: 'Daily', description: '365 Days' }
  ];

  return (
    <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-soft border border-slate-200/60 p-2 inline-flex gap-1">
      {periods.map((period) => {
        const isSelected = selected === period.id;
        
        return (
          <motion.button
            key={period.id}
            onClick={() => onChange(period.id)}
            className={`
              relative px-4 py-2.5 rounded-xl font-medium text-sm
              transition-all duration-200 min-w-20 justify-center
              ${isSelected 
                ? 'text-primary-700 bg-white shadow-sm border border-primary-200/80 font-semibold' 
                : 'text-slate-600 hover:text-slate-700 hover:bg-white/50 border border-transparent font-medium'
              }
            `}
            whileHover={{ scale: 1.02, y: -1 }}
            whileTap={{ scale: 0.98 }}
          >
            {period.label}
          </motion.button>
        );
      })}
    </div>
  );
};

export default TimePeriodSelector;