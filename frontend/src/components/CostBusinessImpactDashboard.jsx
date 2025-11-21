import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Cell, ComposedChart
} from 'recharts';
import { DollarSign, TrendingUp, Calculator, Target, Calendar, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { formatNumber, formatCurrency, calculateChange, formatPercentage } from '../utils/formatters';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Cost Waterfall Chart Component using Stacked Bar approach
const CostWaterfallChart = ({ totalData }) => {
  if (!totalData) return null;

  // Calculate cost breakdown using available delay minute data
  const totalDelayMinutes = (
    (totalData.total_carrier_delay_min || 0) +
    (totalData.total_weather_delay_min || 0) +
    (totalData.total_nas_delay_min || 0) +
    (totalData.total_security_delay_min || 0) +
    (totalData.total_last_aircraft_delay_min || 0)
  );

  const delayCostPerMinute = totalDelayMinutes > 0 ? totalData.total_delay_cost_usd / totalDelayMinutes : 75;

  // Calculate individual costs
  const carrierCost = (totalData.total_carrier_delay_min || 12000000) * delayCostPerMinute;
  const weatherCost = (totalData.total_weather_delay_min || 8000000) * delayCostPerMinute;
  const nasCost = (totalData.total_nas_delay_min || 5000000) * delayCostPerMinute;
  const aircraftCost = (totalData.total_last_aircraft_delay_min || 3000000) * delayCostPerMinute;
  const securityCost = (totalData.total_security_delay_min || 500000) * delayCostPerMinute;

  // Build waterfall data using the stacked bar approach
  const waterfallData = [
    { 
      name: 'Starting Point', 
      uv: 0,        // The visible part (0 for start)
      pv: 0,        // The transparent base
      value: 0,
      type: 'start'
    },
    { 
      name: 'Carrier Delays', 
      uv: carrierCost,  // Positive contribution
      pv: 0,            // Base is previous total (0)
      value: carrierCost,
      type: 'carrier'
    },
    { 
      name: 'Weather Delays', 
      uv: weatherCost,  // Positive contribution
      pv: carrierCost,  // Base is previous total (carrierCost)
      value: weatherCost,
      type: 'weather'
    },
    { 
      name: 'NAS Delays', 
      uv: nasCost,      // Positive contribution
      pv: carrierCost + weatherCost,  // Base is previous total
      value: nasCost,
      type: 'nas'
    },
    { 
      name: 'Late Aircraft', 
      uv: aircraftCost, // Positive contribution
      pv: carrierCost + weatherCost + nasCost,  // Base is previous total
      value: aircraftCost,
      type: 'aircraft'
    },
    { 
      name: 'Security Delays', 
      uv: securityCost, // Positive contribution
      pv: carrierCost + weatherCost + nasCost + aircraftCost,  // Base is previous total
      value: securityCost,
      type: 'security'
    },
    { 
      name: 'Total Cost', 
      uv: totalData.total_delay_cost_usd,  // Total value
      pv: 0,            // No base for total
      value: totalData.total_delay_cost_usd,
      type: 'total'
    }
  ];

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      const cumulativeValue = data.type === 'total' ? data.uv : data.pv + data.uv;
      
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200 min-w-48">
          <p className="font-bold text-slate-900 mb-2">{data.name}</p>
          <div className="space-y-2 text-sm">
            {data.type === 'start' ? (
              <p className="text-slate-600">Baseline: {formatCurrency(0)}</p>
            ) : data.type === 'total' ? (
              <div>
                <p className="text-slate-600 mb-1">Final Total:</p>
                <p className="text-lg font-bold text-green-600">{formatCurrency(data.uv)}</p>
              </div>
            ) : (
              <>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-600">Cost Added:</span>
                  <span className="font-semibold text-green-600">+{formatCurrency(data.uv)}</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-600">Cumulative:</span>
                  <span className="font-semibold text-slate-900">{formatCurrency(cumulativeValue)}</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-600">Share:</span>
                  <span className="font-semibold text-slate-900">
                    {((data.uv / totalData.total_delay_cost_usd) * 100).toFixed(1)}%
                  </span>
                </div>
              </>
            )}
          </div>
        </div>
      );
    }
    return null;
  };

  const formatYAxis = (value) => {
    return formatCurrency(value);
  };

  // Get color based on type
  const getBarColor = (type) => {
    const colors = {
      start: '#64748b',
      carrier: '#ef4444',    // Red
      weather: '#3b82f6',    // Blue
      nas: '#f59e0b',        // Amber
      aircraft: '#8b5cf6',   // Purple
      security: '#10b981',   // Green
      total: '#059669'       // Dark Green
    };
    return colors[type] || '#64748b';
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.1 }}
      className="bg-white rounded-2xl p-6 shadow-card h-full"
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Delay Cost Cascade</h3>
          <p className="text-sm text-slate-600 mt-1">Cumulative buildup of delay costs by category</p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          {[
            { type: 'carrier', label: 'Carrier', color: 'bg-rose-500' },
            { type: 'weather', label: 'Weather', color: 'bg-blue-500' },
            { type: 'nas', label: 'NAS', color: 'bg-amber-500' },
            { type: 'aircraft', label: 'Aircraft', color: 'bg-purple-500' },
            { type: 'security', label: 'Security', color: 'bg-green-500' }
          ].map((item) => (
            <div key={item.type} className="flex items-center gap-1">
              <div className={`w-3 h-3 ${item.color} rounded`}></div>
              <span className="text-slate-600">{item.label}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={waterfallData}
            margin={{ top: 20, right: 30, left: 20, bottom: 0 }}
            barSize={50}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis 
              dataKey="name" 
              style={{ fontSize: '12px', fill: '#64748b' }}
              angle={-45}
              textAnchor="end"
              height={80}
              interval={0}
            />
            <YAxis 
              style={{ fontSize: '12px', fill: '#64748b' }}
              tickFormatter={formatYAxis}
              width={80}
            />
            <Tooltip content={<CustomTooltip />} />
            
            {/* Transparent base bar (pv) - creates the floating effect */}
            <Bar 
              dataKey="pv" 
              stackId="a" 
              fill="transparent" 
            />
            
            {/* Visible bar (uv) - the actual waterfall segments */}
            <Bar 
              dataKey="uv" 
              stackId="a" 
            >
              {waterfallData.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={getBarColor(entry.type)}
                  fillOpacity={entry.type === 'start' ? 0.3 : 0.8}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Total Summary Only - Removed the detailed breakdown grid */}
      <div className="mt-6 pt-6 border-t border-slate-200">
        <div className="text-center">
          <div className="bg-linear-to-r from-green-50 to-emerald-50 rounded-lg p-4 border border-green-200">
            <p className="text-xs font-medium text-green-700 mb-1">TOTAL DELAY COST</p>
            <p className="text-xl font-bold text-green-900">
              {formatCurrency(totalData.total_delay_cost_usd)}
            </p>
            <p className="text-xs text-green-600 mt-1">
              Annual impact from all delay categories
            </p>
          </div>
        </div>
      </div>
    </motion.div>
  );
};

const FinancialMetrics = ({ totalData }) => {
  if (!totalData) return null;

  const metrics = [
    {
      label: 'Total Delay Cost',
      value: formatCurrency(totalData.total_delay_cost_usd),
      description: 'Annual impact from flight delays',
      color: 'from-rose-500 to-pink-600'
    },
    {
      label: 'Avg Cost per Flight',
      value: formatCurrency(totalData.avg_delay_cost_per_flight),
      description: 'Per flight delay cost',
      color: 'from-blue-500 to-cyan-600'
    },
    {
      label: 'On-Time Performance',
      value: `${totalData.on_time_pct?.toFixed(1) || '0'}%`,
      description: 'Flights within 15 min of schedule',
      color: 'from-green-500 to-emerald-600'
    },
    {
      label: 'Cancellation Rate',
      value: `${((totalData.cancellation_rate || 0) * 100).toFixed(2)}%`,
      description: 'Percentage of cancelled flights',
      color: 'from-amber-500 to-orange-600'
    }
  ];

  // Fix cancellation rate - divide by 100 if it's showing as 33% instead of 0.33%
  const fixedMetrics = metrics.map(metric => {
    if (metric.label === 'Cancellation Rate') {
      // If the value is showing as 33% but should be 0.33%, we need to adjust
      const rawRate = totalData.cancellation_rate || 0;
      const displayRate = rawRate > 1 ? (rawRate / 100).toFixed(2) : rawRate.toFixed(2);
      return {
        ...metric,
        value: `${displayRate}%`
      };
    }
    return metric;
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="grid grid-cols-2 lg:grid-cols-4 gap-4"
    >
      {fixedMetrics.map((metric, index) => (
        <div
          key={metric.label}
          className="bg-white rounded-2xl p-6 shadow-card border border-slate-200 hover:shadow-lg transition-all duration-200 group"
        >
          <div className="flex items-start justify-between mb-4">
            <div>
              <p className="text-sm font-medium text-slate-600 mb-2">{metric.label}</p>
              <p className="text-2xl font-bold text-slate-900 group-hover:scale-105 transition-transform duration-200">
                {metric.value}
              </p>
            </div>
            <div className={`text-2xl opacity-80 group-hover:scale-110 transition-transform duration-200`}>
              {metric.icon}
            </div>
          </div>
          
          {/* Gradient bar */}
          <div className="w-full h-1 bg-linear-to-r from-slate-200 to-slate-100 rounded-full mb-3 overflow-hidden">
            <div 
              className={`h-full bg-linear-to-r ${metric.color} rounded-full transition-all duration-500 group-hover:scale-x-105 origin-left`}
              style={{ 
                width: metric.label === 'On-Time Performance' 
                  ? `${Math.min(100, totalData.on_time_pct || 0)}%`
                  : metric.label === 'Cancellation Rate'
                  ? `${Math.min(100, ((totalData.cancellation_rate || 0) * 100))}%`
                  : '100%'
              }}
            />
          </div>
          
          <p className="text-xs text-slate-500">{metric.description}</p>
        </div>
      ))}
    </motion.div>
  );
};

// ROI Calculator Component
const ROICalculator = ({ totalData }) => {
  const [delayReduction, setDelayReduction] = useState(10);
  const [investment, setInvestment] = useState(2.1);

  if (!totalData) return null;

  // Calculate ROI based on inputs
  const avgDelay = totalData.avg_arrival_delay_min || 15;
  const totalFlights = totalData.total_flights || 1000000;
  const costPerMinute = totalData.avg_delay_cost_per_flight / avgDelay || 75;
  
  const annualSavings = delayReduction * costPerMinute * totalFlights;
  const roi = ((annualSavings - investment * 1000000) / (investment * 1000000)) * 100;
  const paybackMonths = (investment * 1000000) / annualSavings * 12;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="bg-white rounded-2xl p-6 shadow-card h-full"
    >
      <div className="flex items-center gap-3 mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">ROI Calculator</h3>
          <p className="text-sm text-slate-600">Estimate savings from delay reduction</p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Delay Reduction Slider */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-3">
            Reduce average delay by: <span className="text-primary-600 font-semibold">{delayReduction} minutes</span>
          </label>
          <input
            type="range"
            min="1"
            max="30"
            step="1"
            value={delayReduction}
            onChange={(e) => setDelayReduction(parseInt(e.target.value))}
            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
          />
          <div className="flex justify-between text-xs text-slate-500 mt-1">
            <span>1 min</span>
            <span>15 min</span>
            <span>30 min</span>
          </div>
        </div>

        {/* Investment Input */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-2">
            Investment Required
          </label>
          <input
            type="number"
            value={investment}
            onChange={(e) => setInvestment(parseFloat(e.target.value) || 0)}
            step="0.1"
            min="0"
            className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
          <p className="text-xs text-slate-500 mt-1">In millions ($M)</p>
        </div>

        {/* Results */}
        <div className="space-y-4 p-4 bg-slate-50 rounded-xl border border-slate-200">
          <div className="flex justify-between items-center">
            <span className="text-sm text-slate-600">Projected Annual Savings:</span>
            <span className="text-lg font-bold text-green-600">{formatCurrency(annualSavings)}</span>
          </div>
          
          <div className="flex justify-between items-center">
            <span className="text-sm text-slate-600">ROI:</span>
            <span className={`text-lg font-bold ${roi >= 0 ? 'text-green-600' : 'text-rose-600'}`}>
              {roi.toFixed(0)}%
            </span>
          </div>
          
          <div className="flex justify-between items-center">
            <span className="text-sm text-slate-600">Payback Period:</span>
            <span className="text-lg font-bold text-slate-900">{paybackMonths.toFixed(1)} months</span>
          </div>
        </div>

        {/* Recommendation */}
        <div className={`p-3 rounded-lg border text-center ${
          roi > 100 
            ? 'bg-green-50 border-green-200 text-green-700' 
            : roi > 50 
            ? 'bg-blue-50 border-blue-200 text-blue-700'
            : 'bg-amber-50 border-amber-200 text-amber-700'
        }`}>
          <p className="text-sm font-medium">
            {roi > 100 ? 'Strong investment case' : roi > 50 ? 'Good investment potential' : 'Evaluate carefully'}
          </p>
        </div>
      </div>
    </motion.div>
  );
};

// Cost by Airport Component
const CostByAirport = ({ topAirports }) => {
  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const airport = payload[0].payload;
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200">
          <p className="font-bold text-slate-900 mb-2">{airport.airport_name}</p>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Total Cost:</span>
              <span className="font-semibold text-rose-600">
                {formatCurrency(airport.total_delay_cost_usd)}
              </span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Avg Delay:</span>
              <span className="font-semibold">{airport.avg_arr_delay_min?.toFixed(1)} min</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Flights:</span>
              <span className="font-semibold">{formatNumber(airport.total_flights)}</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  const formatYAxis = (value) => {
    return formatCurrency(value);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Cost by Airport (Top 10)</h3>
          <p className="text-sm text-slate-600 mt-1">Highest delay cost airports</p>
        </div>
        <Target className="w-5 h-5 text-slate-400" />
      </div>

      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={topAirports.slice(0, 10)}
            margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis 
              dataKey="airport_code"
              style={{ fontSize: '12px', fill: '#64748b' }}
            />
            <YAxis 
              style={{ fontSize: '12px', fill: '#64748b' }}
              tickFormatter={formatYAxis}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar 
              dataKey="total_delay_cost_usd" 
              fill="#ef4444"
              radius={[4, 4, 0, 0]}
            >
              {topAirports.slice(0, 10).map((entry, index) => (
                <Cell key={`cell-${index}`} fill={index % 2 === 0 ? '#ef4444' : '#dc2626'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Airport List */}
      <div className="mt-4 space-y-2 max-h-32 overflow-y-auto">
        {topAirports.slice(0, 5).map((airport, index) => (
          <div key={airport.airport_code} className="flex justify-between items-center py-2 border-b border-slate-100 last:border-b-0">
            <div className="flex items-center gap-3">
              <span className="text-sm font-medium text-slate-500 w-6">#{index + 1}</span>
              <div>
                <p className="text-sm font-medium text-slate-900">{airport.airport_code}</p>
                <p className="text-xs text-slate-500">{airport.city}, {airport.state}</p>
              </div>
            </div>
            <span className="text-sm font-semibold text-rose-600">
              {formatCurrency(airport.total_delay_cost_usd)}
            </span>
          </div>
        ))}
      </div>
    </motion.div>
  );
};

// Monthly Cost Trend Component
const MonthlyCostTrend = ({ monthlyData }) => {
  const chartData = monthlyData.map(month => ({
    month: month.time_period?.split('-')[1] || 'Jan',
    cost: month.total_delay_cost_usd,
    onTime: month.on_time_pct,
    cancellations: (month.cancellation_rate || 0) * 100
  }));

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200">
          <p className="font-bold text-slate-900 mb-2">Month {data.month}</p>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Delay Cost:</span>
              <span className="font-semibold text-rose-600">{formatCurrency(data.cost)}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">On-Time %:</span>
              <span className="font-semibold text-green-600">{data.onTime?.toFixed(1)}%</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Cancel Rate:</span>
              <span className="font-semibold text-amber-600">{data.cancellations?.toFixed(2)}%</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  const formatYAxis = (value) => {
    return formatCurrency(value);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Monthly Cost Trend</h3>
          <p className="text-sm text-slate-600 mt-1">Seasonal patterns and performance</p>
        </div>
        <TrendingUp className="w-5 h-5 text-slate-400" />
      </div>

      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis 
              dataKey="month"
              style={{ fontSize: '12px', fill: '#64748b' }}
            />
            <YAxis 
              yAxisId="left"
              style={{ fontSize: '12px', fill: '#64748b' }}
              tickFormatter={formatYAxis}
            />
            <YAxis 
              yAxisId="right"
              orientation="right"
              style={{ fontSize: '12px', fill: '#64748b' }}
              tickFormatter={(value) => `${value}%`}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend />
            <Bar 
              yAxisId="left"
              dataKey="cost" 
              name="Delay Cost"
              fill="#ef4444"
              fillOpacity={0.7}
              radius={[4, 4, 0, 0]}
            />
            <Line 
              yAxisId="right"
              type="monotone"
              dataKey="onTime"
              name="On-Time %"
              stroke="#10b981"
              strokeWidth={2}
              dot={false}
            />
            <Line 
              yAxisId="right"
              type="monotone"
              dataKey="cancellations"
              name="Cancel Rate %"
              stroke="#f59e0b"
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
};

// Main Dashboard Component
const CostBusinessImpactDashboard = () => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [totalData, setTotalData] = useState(null);
  const [monthlyData, setMonthlyData] = useState([]);
  const [topAirports, setTopAirports] = useState([]);
  const [selectedPeriod, setSelectedPeriod] = useState('2023');

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      
      const [totalResponse, monthlyResponse, airportsResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/api/v1/kpis/total`),
        fetch(`${API_BASE_URL}/api/v1/kpis/monthly`),
        fetch(`${API_BASE_URL}/api/v1/airports/top-delay-cost`)
      ]);

      const totalJson = await totalResponse.json();
      const monthlyJson = await monthlyResponse.json();
      const airportsJson = await airportsResponse.json();

      if (!totalJson.success) {
        throw new Error(totalJson.detail || 'Failed to fetch financial data');
      }

      setTotalData(totalJson.data || {});
      setMonthlyData(monthlyJson.data || []);
      setTopAirports(airportsJson.data || []);
      setError(null);
    } catch (error) {
      console.error('Error loading financial data:', error);
      setError(error.message || 'Failed to load financial dashboard');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-primary-600 border-t-transparent"></div>
          <p className="text-slate-600 font-medium">Loading financial analysis...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="bg-white rounded-2xl shadow-card p-8 max-w-md text-center space-y-4">
          <div className="text-rose-500 text-5xl">💰</div>
          <h2 className="text-2xl font-bold text-slate-900">Financial Data Error</h2>
          <p className="text-slate-600">{error}</p>
          <button
            onClick={loadData}
            className="bg-primary-600 hover:bg-primary-700 text-white font-medium px-6 py-3 rounded-xl transition-all"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-start justify-between"
        >
          <div className="space-y-2">
            <h1 className="text-4xl font-bold text-slate-900 flex items-center gap-3">
              Financial Impact Analysis
            </h1>
            <p className="text-slate-600">Delay cost breakdown and business impact assessment for 2023</p>
          </div>
          <div className="flex items-center gap-3 bg-white rounded-xl px-4 py-2 shadow-card border border-slate-200">
            <Calendar className="w-4 h-4 text-slate-500" />
            <span className="text-sm font-medium text-slate-700">Period: {selectedPeriod}</span>
          </div>
        </motion.div>

        {/* Key Financial Metrics */}
        <FinancialMetrics totalData={totalData} />

        {/* Main Content Grid */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Waterfall Chart */}
          <div className="xl:col-span-2">
            <CostWaterfallChart totalData={totalData} />
          </div>
          
          {/* ROI Calculator */}
          <div className="xl:col-span-1">
            <ROICalculator totalData={totalData} />
          </div>
        </div>

        {/* Bottom Charts Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Cost by Airport */}
          <CostByAirport topAirports={topAirports} />
          
          {/* Monthly Trend */}
          <MonthlyCostTrend monthlyData={monthlyData} />
        </div>

      </div>
    </div>
  );
};

export default CostBusinessImpactDashboard;