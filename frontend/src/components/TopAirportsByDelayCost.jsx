import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowUpDown, Filter, X, TrendingUp, Clock, Plane, DollarSign, MapPin } from 'lucide-react';
import { formatNumber, formatCurrency } from '../utils/formatters';

const TopAirportsByDelayCost = ({ data, onAirportSelect }) => {
  const [sortField, setSortField] = useState('total_delay_cost_usd');
  const [sortDirection, setSortDirection] = useState('desc');
  const [searchTerm, setSearchTerm] = useState('');

  // Process and sort data
  const processedData = useMemo(() => {
    let filtered = data || [];
    
    // Apply search filter
    if (searchTerm) {
      filtered = filtered.filter(airport => 
        airport.airport_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        airport.airport_code?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        airport.city?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }
    
    // Apply sorting
    filtered.sort((a, b) => {
      const aVal = a[sortField] || 0;
      const bVal = b[sortField] || 0;
      
      if (sortDirection === 'desc') {
        return bVal - aVal;
      }
      return aVal - bVal;
    });
    
    return filtered.slice(0, 3); // Top 3
  }, [data, sortField, sortDirection, searchTerm]);

  const handleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('desc');
    }
  };

  const SortIcon = ({ field }) => (
    <ArrowUpDown 
      className={`w-4 h-4 ${
        sortField === field ? 'text-primary-600' : 'text-slate-400'
      }`} 
    />
  );

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload?.[0]) {
      const airport = payload[0].payload;
      return (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200 max-w-xs"
        >
          <div className="flex items-center gap-2 mb-2">
            <MapPin className="w-4 h-4 text-primary-600" />
            <p className="text-sm font-semibold text-slate-900">{airport.airport_name}</p>
          </div>
          
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-600">Location:</span>
              <span className="text-xs font-medium text-slate-900">
                {airport.city}, {airport.state}
              </span>
            </div>
            
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-600">Total Flights:</span>
              <span className="text-xs font-medium text-slate-900">
                {formatNumber(airport.total_flights)}
              </span>
            </div>
            
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-600">On-Time Arrivals:</span>
              <span className="text-xs font-medium text-slate-900">
                {airport.pct_on_time_arrivals?.toFixed(1)}%
              </span>
            </div>
            
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-600">Avg Arrival Delay:</span>
              <span className="text-xs font-medium text-red-600">
                {airport.avg_arr_delay_min?.toFixed(1)} min
              </span>
            </div>
            
            <div className="flex justify-between items-center">
              <span className="text-xs text-slate-600">Cancellation Rate:</span>
              <span className="text-xs font-medium text-orange-600">
                {(airport.cancellation_rate * 100)?.toFixed(1)}%
              </span>
            </div>
          </div>
        </motion.div>
      );
    }
    return null;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-slate-900">Top 3 Airports by Delay Cost</h3>
        
        {/* Search and Filter */}
        <div className="flex items-center gap-3">
          <div className="relative">
            <input
              type="text"
              placeholder="Search airports..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-9 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
            <Filter className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
            {searchTerm && (
              <button
                onClick={() => setSearchTerm('')}
                className="absolute right-3 top-1/2 transform -translate-y-1/2"
              >
                <X className="w-4 h-4 text-slate-400 hover:text-slate-600" />
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-200">
              <th className="text-left py-3 px-4 text-sm font-medium text-slate-700">
                Rank
              </th>
              <th 
                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                onClick={() => handleSort('airport_name')}
              >
                <div className="flex items-center gap-2">
                  Airport
                  <SortIcon field="airport_name" />
                </div>
              </th>
              <th 
                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                onClick={() => handleSort('total_delay_cost_usd')}
              >
                <div className="flex items-center gap-2">
                  <DollarSign className="w-4 h-4" />
                  Delay Cost
                  <SortIcon field="total_delay_cost_usd" />
                </div>
              </th>
              <th 
                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                onClick={() => handleSort('avg_arr_delay_min')}
              >
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  Avg Delay
                  <SortIcon field="avg_arr_delay_min" />
                </div>
              </th>
              <th 
                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                onClick={() => handleSort('pct_on_time_arrivals')}
              >
                <div className="flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" />
                  On-Time %
                  <SortIcon field="pct_on_time_arrivals" />
                </div>
              </th>
            </tr>
          </thead>
          <tbody>
            <AnimatePresence>
              {processedData.map((airport, index) => (
                <motion.tr
                  key={airport.airport_code}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer transition-colors"
                  onClick={() => onAirportSelect && onAirportSelect(airport)}
                >
                  <td className="py-3 px-4 text-sm text-slate-600 font-medium">
                    #{index + 1}
                  </td>
                  <td className="py-3 px-4">
                    <div>
                      <div className="font-semibold text-slate-900">
                        {airport.airport_code}
                      </div>
                      <div className="text-xs text-slate-500">
                        {airport.airport_name}
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-sm font-bold text-red-600">
                    {formatCurrency(airport.total_delay_cost_usd)}
                  </td>
                  <td className="py-3 px-4 text-sm text-slate-700">
                    {airport.avg_arr_delay_min?.toFixed(1)} min
                  </td>
                  <td className="py-3 px-4 text-sm">
                    <span className={`font-medium ${
                      airport.pct_on_time_arrivals >= 80 ? 'text-green-600' : 
                      airport.pct_on_time_arrivals >= 70 ? 'text-yellow-600' : 'text-red-600'
                    }`}>
                      {airport.pct_on_time_arrivals?.toFixed(1)}%
                    </span>
                  </td>
                </motion.tr>
              ))}
            </AnimatePresence>
          </tbody>
        </table>

        {processedData.length === 0 && (
          <div className="text-center py-8 text-slate-500">
            No airports found matching your search.
          </div>
        )}
      </div>
    </motion.div>
  );
};

export default TopAirportsByDelayCost;