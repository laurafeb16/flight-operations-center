import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { TrendingUp, MapPin, Clock, AlertTriangle } from 'lucide-react';
import { formatNumber } from '../utils/formatters';

const HubAnalysis = ({ hubs, selectedHub, onHubSelect }) => {
  const getDelayRankColor = (rank) => {
    if (rank <= 10) return '#ef4444'; // Red - worst delays
    if (rank <= 25) return '#f97316'; // Orange
    if (rank <= 50) return '#f59e0b'; // Yellow
    return '#10b981'; // Green - best delays
  };

  const getDelayRankText = (rank) => {
    if (rank <= 10) return 'Critical';
    if (rank <= 25) return 'High';
    if (rank <= 50) return 'Moderate';
    return 'Low';
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl p-6 shadow-card h-full flex flex-col"
    >
      <div className="flex items-center gap-2 mb-6">
        <h3 className="text-lg font-semibold text-slate-900">Hub Analysis</h3>
      </div>

      <div className="flex-1 min-h-0 overflow-hidden max-h-[600px] overflow-y-auto">
        <div className="space-y-3">
          <AnimatePresence>
            {hubs.map((hub, index) => (
              <motion.div
                key={hub.airport_code}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
                className={`
                  p-4 rounded-xl border-2 transition-all duration-200 cursor-pointer
                  ${selectedHub?.airport_code === hub.airport_code
                    ? 'border-primary-300 bg-primary-50 shadow-sm'
                    : 'border-slate-100 hover:border-slate-200 hover:bg-slate-50'
                  }
                `}
                onClick={() => onHubSelect(hub)}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-slate-600" />
                      <span className="font-semibold text-slate-900">
                        {hub.airport_code}
                      </span>
                    </div>
                    <span className="text-sm text-slate-500">
                      {hub.city}, {hub.state}
                    </span>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium text-primary-600">
                      {(hub.hub_centrality_score * 100).toFixed(1)}%
                    </div>
                    <div className="text-xs text-slate-500">Centrality</div>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-4 text-sm">
                  <div>
                    <div className="flex items-center gap-1 mb-1">
                      <span className="font-medium text-slate-700">Routes</span>
                    </div>
                    <div className="text-lg font-bold text-slate-900">
                      {formatNumber(hub.connection_capacity)}
                    </div>
                  </div>
                  
                  <div>
                    <div className="flex items-center gap-1 mb-1">
                      <span className="font-medium text-slate-700">Flights</span>
                    </div>
                    <div className="text-lg font-bold text-slate-900">
                      {formatNumber(hub.total_flights)}
                    </div>
                  </div>
                  
                  <div>
                    <div className="flex items-center gap-1 mb-1">
                      <span className="font-medium text-slate-700">Delay Rank</span>
                    </div>
                    <div 
                      className="text-lg font-bold"
                      style={{ color: getDelayRankColor(hub.delay_rank) }}
                    >
                      #{hub.delay_rank}
                    </div>
                  </div>
                </div>

                {/* Delay Rank Indicator Bar */}
                <div className="mt-3">
                  <div className="flex justify-between text-xs text-slate-600 mb-1">
                    <span>Delay Severity</span>
                    <span>{getDelayRankText(hub.delay_rank)}</span>
                  </div>
                  <div className="w-full bg-slate-200 rounded-full h-2">
                    <div 
                      className="h-2 rounded-full transition-all duration-500"
                      style={{ 
                        width: `${Math.min(100, (hub.delay_rank / 100) * 100)}%`,
                        backgroundColor: getDelayRankColor(hub.delay_rank)
                      }}
                    />
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>

      {hubs.length === 0 && (
        <div className="flex-1 flex items-center justify-center text-slate-500">
          <div className="text-center">
            <p>No hub data available</p>
          </div>
        </div>
      )}
    </motion.div>
  );
};

export default HubAnalysis;