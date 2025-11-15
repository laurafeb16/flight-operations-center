import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowUpDown, Plane, Clock, Cloud, TrendingUp } from 'lucide-react';
import { formatNumber } from '../utils/formatters';

const RoutePerformance = ({ routes, selectedRoute, onRouteSelect }) => {
  const [sortField, setSortField] = useState('avg_arr_delay_min');
  const [sortDirection, setSortDirection] = useState('desc');

  const sortedRoutes = useMemo(() => {
    return [...routes].sort((a, b) => {
      const aVal = a[sortField] || 0;
      const bVal = b[sortField] || 0;
      
      if (sortDirection === 'desc') {
        return bVal - aVal;
      }
      return aVal - aVal;
    });
  }, [routes, sortField, sortDirection]);

  const handleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('desc');
    }
  };

  const getDelayColor = (delay) => {
    if (delay < 15) return '#10b981';
    if (delay < 30) return '#f59e0b';
    if (delay < 45) return '#f97316';
    return '#ef4444';
  };

  const getWeatherImpactColor = (percentage) => {
    if (percentage < 20) return '#10b981';
    if (percentage < 50) return '#f59e0b';
    return '#ef4444';
  };

  const SortIcon = ({ field }) => (
    <ArrowUpDown 
      className={`w-4 h-4 ${
        sortField === field ? 'text-primary-600' : 'text-slate-400'
      }`} 
    />
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl p-6 shadow-card h-full flex flex-col"
    >
      <div className="flex items-center gap-2 mb-6">
        <h3 className="text-lg font-semibold text-slate-900">Route Performance</h3>
      </div>

      <div className="flex-1 min-h-0 overflow-hidden max-h-[600px]">
        <div className="overflow-y-auto h-full" style={{ maxHeight: '600px' }}>
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-200">
                <th className="text-left py-3 px-4 text-sm font-medium text-slate-700">
                  Route
                </th>
                <th 
                  className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                  onClick={() => handleSort('avg_arr_delay_min')}
                >
                  <div className="flex items-center gap-2">
                    Avg Delay
                    <SortIcon field="avg_arr_delay_min" />
                  </div>
                </th>
                <th 
                  className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                  onClick={() => handleSort('total_flights')}
                >
                  <div className="flex items-center gap-2">
                    Flights
                    <SortIcon field="total_flights" />
                  </div>
                </th>
                <th 
                  className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                  onClick={() => handleSort('weather_delay_contribution')}
                >
                  <div className="flex items-center gap-2">
                    Weather %
                    <SortIcon field="weather_delay_contribution" />
                  </div>
                </th>
              </tr>
            </thead>
            <tbody>
              <AnimatePresence>
                {sortedRoutes.map((route, index) => (
                  <motion.tr
                    key={route.route_id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: index * 0.05 }}
                    className={`
                      border-b border-slate-100 hover:bg-slate-50 cursor-pointer transition-colors
                      ${selectedRoute?.route_id === route.route_id ? 'bg-primary-50' : ''}
                    `}
                    onClick={() => onRouteSelect(route)}
                  >
                    <td className="py-3 px-4">
                      <div>
                        <div className="font-semibold text-slate-900">
                          {route.origin_airport} → {route.destination_airport}
                        </div>
                        <div className="text-xs text-slate-500">
                          {route.distance_miles} mi • {route.route_type}
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div 
                          className="w-2 h-2 rounded-full"
                          style={{ backgroundColor: getDelayColor(route.avg_arr_delay_min) }}
                        />
                        <span 
                          className="font-medium"
                          style={{ color: getDelayColor(route.avg_arr_delay_min) }}
                        >
                          {route.avg_arr_delay_min?.toFixed(1)} min
                        </span>
                      </div>
                      <div className="text-xs text-slate-500 mt-1">
                        {route.on_time_percentage?.toFixed(1)}% on-time
                      </div>
                    </td>
                    <td className="py-3 px-4 text-sm font-medium text-slate-900">
                      {formatNumber(route.total_flights)}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div 
                          className="w-2 h-2 rounded-full"
                          style={{ backgroundColor: getWeatherImpactColor(route.weather_delay_contribution) }}
                        />
                        <span className="text-sm font-medium text-slate-900">
                          {route.weather_delay_contribution?.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                  </motion.tr>
                ))}
              </AnimatePresence>
            </tbody>
          </table>

          {sortedRoutes.length === 0 && (
            <div className="text-center py-8 text-slate-500">
              <p>No route data available</p>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
};

export default RoutePerformance;