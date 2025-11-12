import React from 'react';
import { getPeriodLabel } from '../utils/formatters';

const PeriodNavigator = ({ viewMode, currentIndex, maxIndex, onChange }) => {
  if (viewMode === 'total') return null;

  return (
    <div className="flex items-center gap-4 bg-white rounded-xl shadow-card px-4 py-3">
      <button
        onClick={() => onChange(Math.max(0, currentIndex - 1))}
        disabled={currentIndex === 0}
        className="p-2 rounded-lg hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
        </svg>
      </button>
      
      <div className="text-center min-w-[200px]">
        <div className="text-lg font-semibold text-slate-900">
          {getPeriodLabel(viewMode, currentIndex)}
        </div>
        <div className="text-xs text-slate-500">
          {currentIndex + 1} of {maxIndex + 1}
        </div>
      </div>

      <button
        onClick={() => onChange(Math.min(maxIndex, currentIndex + 1))}
        disabled={currentIndex === maxIndex}
        className="p-2 rounded-lg hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
        </svg>
      </button>
    </div>
  );
};

export default PeriodNavigator;