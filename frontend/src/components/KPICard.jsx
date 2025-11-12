import React from 'react';
import { motion } from 'framer-motion';
import { ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react';

const KPICard = ({ label, value, formatter, change, isPositiveGood = true }) => {
  const hasChange = change !== null && change !== undefined;
  const isPositive = change > 0;
  const isNegative = change < 0;
  const showAsGood = isPositiveGood ? isPositive : isNegative;
  const showAsBad = isPositiveGood ? isNegative : isPositive;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -4 }}
      className="bg-white rounded-2xl p-6 shadow-card hover:shadow-card-hover transition-all duration-300 cursor-pointer group"
    >
      <div className="space-y-3">
        <div className="text-sm font-medium text-slate-600 group-hover:text-primary-600 transition-colors">
          {label}
        </div>
        <div className="flex items-end justify-between">
          <div className="text-3xl font-bold text-slate-900">
            {formatter ? formatter(value) : value}
          </div>
          {hasChange && (
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className={`
                px-2 py-1 rounded-lg text-xs font-semibold flex items-center gap-1
                ${showAsGood ? 'bg-emerald-100 text-emerald-700' : ''}
                ${showAsBad ? 'bg-rose-100 text-rose-700' : ''}
                ${!isPositive && !isNegative ? 'bg-slate-100 text-slate-600' : ''}
              `}
            >
              {isPositive && <ArrowUpRight className="w-3 h-3" />}
              {isNegative && <ArrowDownRight className="w-3 h-3" />}
              {!isPositive && !isNegative && <Minus className="w-3 h-3" />}
              {Math.abs(change).toFixed(1)}%
            </motion.div>
          )}
        </div>
        <div className="h-1 bg-slate-100 rounded-full overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: hasChange ? (showAsGood ? '75%' : '45%') : '60%' }}
            transition={{ duration: 1, ease: "easeOut" }}
            className={`h-full rounded-full ${
              showAsGood ? 'bg-linear-to-r from-emerald-500 to-emerald-400' :
              showAsBad ? 'bg-linear-to-r from-rose-500 to-rose-400' :
              'bg-linear-to-r from-primary-500 to-accent-cyan'
            }`}
          />
        </div>
      </div>
    </motion.div>
  );
};

export default KPICard;