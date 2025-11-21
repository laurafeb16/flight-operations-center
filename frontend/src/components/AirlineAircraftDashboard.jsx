import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { 
  BarChart, Bar, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, 
  Tooltip, Legend, ResponsiveContainer, Cell, ZAxis, LineChart, Line 
} from 'recharts';
import { Plane, TrendingUp, AlertCircle, CheckCircle2, XCircle, Award } from 'lucide-react';

// API configuration
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Airline colors for consistent theming
const AIRLINE_COLORS = {
  'AA': '#0078D2',
  'DL': '#C4122F', 
  'UA': '#0033A0',
  'WN': '#FFB81C',
  'B6': '#00205B',
  'AS': '#01426A',
  'NK': '#FFD100',
  'F9': '#13B84E'
};

const AIRCRAFT_COLORS = {
  'Boeing': '#0033A0',
  'Airbus': '#00205B',
  'Embraer': '#00B0F0',
  'Bombardier': '#F26522',
  'Other': '#8B8589'
};

// Airline Comparison Component
const AirlineComparison = ({ data }) => {
  const [selectedMetric, setSelectedMetric] = useState('all');
  const [selectedAirlines, setSelectedAirlines] = useState([]);
  
  // Sort by reliability index and take top airlines
  const sortedData = [...data].sort((a, b) => 
    (b.normalized_reliability_index || 0) - (a.normalized_reliability_index || 0)
  ).slice(0, 10);

  const displayData = selectedAirlines.length > 0
    ? sortedData.filter(d => selectedAirlines.includes(d.airline))
    : sortedData;
  
  const chartData = displayData.map(airline => ({
    airline: airline.airline,
    onTimePercent: airline.on_time_performance_pct || 0,
    cancelRate: (airline.cancellation_rate || 0) * 100,
    avgDelay: airline.avg_arr_delay_min || 0,
    costPerFlight: (airline.avg_delay_cost_per_flight || 0) / 100, // Scale for visibility
    reliabilityIndex: (airline.normalized_reliability_index || 0) * 100
  }));

  const allAirlines = sortedData.map(d => d.airline);

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const airline = payload[0].payload;
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200">
          <p className="font-bold text-slate-900 mb-2">{airline.airline}</p>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Reliability Index:</span>
              <span className="font-semibold text-primary-600">{airline.reliabilityIndex?.toFixed(1)}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">On-Time:</span>
              <span className="font-semibold text-green-600">{airline.onTimePercent?.toFixed(1)}%</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Cancel Rate:</span>
              <span className="font-semibold text-red-600">{airline.cancelRate?.toFixed(2)}%</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Avg Delay:</span>
              <span className="font-semibold text-orange-600">{airline.avgDelay?.toFixed(1)} min</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Cost/Flight:</span>
              <span className="font-semibold text-blue-600">${(airline.costPerFlight * 100)?.toFixed(0)}</span>
            </div>
          </div>
        </div>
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
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Airline Performance Comparison</h3>
          <p className="text-sm text-slate-600 mt-1">Top airlines by reliability index</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setSelectedMetric('all')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              selectedMetric === 'all'
                ? 'bg-primary-600 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            All Metrics
          </button>
          <button
            onClick={() => setSelectedMetric('reliability')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              selectedMetric === 'reliability'
                ? 'bg-purple-600 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            Reliability
          </button>
        </div>
      </div>

      {/* Airline Filter */}
      <div className="mb-4 flex flex-wrap gap-2">
        {allAirlines.map(airline => (
          <button
            key={airline}
            onClick={() => {
              setSelectedAirlines(prev => 
                prev.includes(airline) 
                  ? prev.filter(a => a !== airline)
                  : [...prev, airline]
              )
            }}
            className={`px-3 py-1 rounded-lg text-xs font-medium transition-all ${
              selectedAirlines.length === 0 || selectedAirlines.includes(airline)
                ? 'bg-primary-100 text-primary-700 border-2 border-primary-300'
                : 'bg-slate-100 text-slate-500 border-2 border-transparent'
            }`}
          >
            {airline}
          </button>
        ))}
        {selectedAirlines.length > 0 && (
          <button
            onClick={() => setSelectedAirlines([])}
            className="px-3 py-1 rounded-lg text-xs font-medium bg-red-100 text-red-700 hover:bg-red-200"
          >
            Clear Filter
          </button>
        )}
      </div>

      <ResponsiveContainer width="100%" height={400}>
        <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 25 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis 
            dataKey="airline" 
            angle={-45}
            textAnchor="end"
            height={80}
            style={{ fontSize: '12px', fill: '#64748b' }}
          />
          <YAxis style={{ fontSize: '12px', fill: '#64748b' }} />
          <Tooltip content={<CustomTooltip />} />
          <Legend 
            wrapperStyle={{ paddingTop: '45px',
                paddingBottom: '0px'
             }}
            formatter={(value) => {
              const labels = {
                reliabilityIndex: 'Reliability Index',
                onTimePercent: 'On-Time %',
                cancelRate: 'Cancel Rate %',
                avgDelay: 'Avg Delay (min)',
                costPerFlight: 'Cost/Flight ($100s)'
              };
              return labels[value] || value;
            }}
          />
          
          {selectedMetric === 'reliability' && (
            <Bar dataKey="reliabilityIndex" fill="#9333ea" name="Reliability Index" radius={[8, 8, 0, 0]} />
          )}
          
          {selectedMetric === 'all' && (
            <>
              <Bar dataKey="onTimePercent" fill="#10b981" name="On-Time %" radius={[8, 8, 0, 0]} />
              <Bar dataKey="cancelRate" fill="#ef4444" name="Cancel Rate %" radius={[8, 8, 0, 0]} />
              <Bar dataKey="avgDelay" fill="#f59e0b" name="Avg Delay (min)" radius={[8, 8, 0, 0]} />
              <Bar dataKey="costPerFlight" fill="#3b82f6" name="Cost/Flight ($100s)" radius={[8, 8, 0, 0]} />
            </>
          )}
        </BarChart>
      </ResponsiveContainer>
    </motion.div>
  );
};

// Aircraft Age Scatter Plot Component
const AircraftAgeScatter = ({ data }) => {
  const CustomDot = (props) => {
    const { cx, cy, payload } = props;
    const size = Math.sqrt(payload.flights / 100) + 5;
    
    const manufacturer = payload.manufacturer || 'Other';
    const color = AIRCRAFT_COLORS[manufacturer] || AIRCRAFT_COLORS.Other;
    
    return (
      <circle
        cx={cx}
        cy={cy}
        r={size}
        fill={color}
        fillOpacity={0.7}
        stroke={color}
        strokeWidth={2}
      />
    );
  };

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const aircraft = payload[0].payload;
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200 max-w-xs">
          <p className="font-bold text-slate-900 mb-2">{aircraft.airline}</p>
          <div className="space-y-1 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Manufacturer:</span>
              <span className="font-semibold">{aircraft.manufacturer}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Primary Model:</span>
              <span className="font-semibold text-xs">{aircraft.model}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Avg Fleet Age:</span>
              <span className="font-semibold">{aircraft.age?.toFixed(1)} years</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Avg Delay:</span>
              <span className="font-semibold text-red-600">{aircraft.delay?.toFixed(1)} min</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">On-Time %:</span>
              <span className="font-semibold text-green-600">{aircraft.on_time_performance_pct?.toFixed(1)}%</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-slate-600">Total Flights:</span>
              <span className="font-semibold">{aircraft.flights?.toLocaleString()}</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  // Calculate trend line
  const ages = data.map(d => d.age);
  const delays = data.map(d => d.delay);
  const avgAge = ages.reduce((a, b) => a + b, 0) / ages.length;
  const avgDelay = delays.reduce((a, b) => a + b, 0) / delays.length;
  
  let slope = 0;
  let numerator = 0;
  let denominator = 0;
  
  for (let i = 0; i < ages.length; i++) {
    numerator += (ages[i] - avgAge) * (delays[i] - avgDelay);
    denominator += (ages[i] - avgAge) ** 2;
  }
  
  if (denominator !== 0) {
    slope = numerator / denominator;
  }
  
  const intercept = avgDelay - slope * avgAge;
  const trendLine = [
    { age: Math.min(...ages), delay: slope * Math.min(...ages) + intercept },
    { age: Math.max(...ages), delay: slope * Math.max(...ages) + intercept }
  ];

  const correlationStrength = slope > 0.5 ? 'strong' : slope > 0.2 ? 'moderate' : 'weak';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.1 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <div className="mb-6">
        <h3 className="text-lg font-semibold text-slate-900 mb-2">Aircraft Age vs Performance</h3>
        <div className="flex items-start gap-2 text-sm">
          {slope > 0 ? (
            <AlertCircle className="w-4 h-4 text-orange-500 mt-0.5 shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-green-500 mt-0.5 shrink-0" />
          )}
          <p className="text-slate-600">
            {slope > 0 
              ? `Older aircraft show ${correlationStrength} correlation with delays (+${slope.toFixed(2)} min/year)`
              : 'No significant correlation between aircraft age and delays'
            }
          </p>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={350}>
        <ScatterChart margin={{ top: 20, right: 30, bottom: 10, left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis 
            type="number" 
            dataKey="age" 
            name="Aircraft Age" 
            unit=" yr"
            style={{ fontSize: '12px', fill: '#64748b' }}
            label={{ value: 'Average Fleet Age (years)', position: 'insideBottom', offset: -10, style: { fill: '#64748b' } }}
          />
          <YAxis 
            type="number" 
            dataKey="delay" 
            name="Avg Delay" 
            unit=" min"
            style={{ fontSize: '12px', fill: '#64748b' }}
            label={{ value: 'Average Delay (min)', angle: -90, position: 'insideLeft', style: { fill: '#64748b' } }}
          />
          <ZAxis type="number" dataKey="flights" range={[100, 2000]} name="Flights" />
          <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
          <Legend 
             wrapperStyle={{ 
                paddingTop: '20px',
                paddingBottom: '0px'
            }}
            payload={Object.entries(AIRCRAFT_COLORS).map(([name, color]) => ({
              value: name,
              type: 'circle',
              color: color
            }))}
          />
          <Scatter name="Airlines" data={data} shape={<CustomDot />} />
          <Line 
            data={trendLine} 
            dataKey="delay" 
            stroke="#64748b" 
            strokeWidth={2} 
            strokeDasharray="5 5"
            dot={false}
            legendType="none"
          />
        </ScatterChart>
      </ResponsiveContainer>
    </motion.div>
  );
};

// Fleet Composition Component
const FleetComposition = ({ data }) => {
  const [selectedAirline, setSelectedAirline] = useState('all');
  
  const airlines = ['all', ...new Set(data.map(d => d.airline))].sort();
  
  const filteredData = selectedAirline === 'all' 
    ? data 
    : data.filter(d => d.airline === selectedAirline);
  
  // Aggregate by airline and aircraft family
  const compositionData = {};
  filteredData.forEach(item => {
    if (!compositionData[item.airline]) {
      compositionData[item.airline] = {};
    }
    if (!compositionData[item.airline][item.aircraft_family]) {
      compositionData[item.airline][item.aircraft_family] = {
        count: 0,
        flights: 0,
        models: []
      };
    }
    compositionData[item.airline][item.aircraft_family].count += item.count;
    compositionData[item.airline][item.aircraft_family].flights += item.total_flights || 0;
    compositionData[item.airline][item.aircraft_family].models.push(item.aircraft_model);
  });

  const chartData = Object.entries(compositionData).map(([airline, families]) => {
    const total = Object.values(families).reduce((sum, fam) => sum + fam.count, 0);
    const result = { airline, total };
    Object.entries(families).forEach(([family, data]) => {
      result[family] = data.count;
      result[`${family}_pct`] = ((data.count / total) * 100).toFixed(1);
      result[`${family}_models`] = [...new Set(data.models)].join(', ');
    });
    return result;
  }).sort((a, b) => b.total - a.total).slice(0, 15); // Top 15 airlines

  const allFamilies = [...new Set(data.map(d => d.aircraft_family))].sort();
  const familyColors = {
    // Airbus families (shades of blue/purple)
    'Airbus A220': '#7c3aed',
    'Airbus A300': '#6366f1',
    'Airbus A320': '#00205B',
    'Airbus A330': '#1e40af',
    'Airbus A350': '#4c1d95',
    
    // Boeing families (shades of blue)
    'Boeing 717': '#60a5fa',
    'Boeing 737': '#0033A0',
    'Boeing 757': '#1e40af',
    'Boeing 767': '#2563eb',
    'Boeing 777': '#1E3A8A',
    'Boeing 787': '#312E81',
    
    // Regional jets (bright colors)
    'Embraer E-Jet': '#00B0F0',
    'CRJ': '#F26522',
    
    // Small aircraft
    'Diamond DA40': '#fbbf24',
    
    // Other
    'Other': '#8B8589'
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-white rounded-xl shadow-2xl p-4 border border-slate-200 max-w-xs z-50">
          <p className="font-bold text-slate-900 mb-1">{label}</p>
          <p className="text-xs text-slate-600 mb-2">Total: {data.total} aircraft</p>
          <div className="space-y-1 text-sm max-h-48 overflow-y-auto">
            {payload.slice(0, 5).map((entry, index) => {
              const models = data[`${entry.dataKey}_models`];
              return (
                <div key={index} className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <div 
                      className="w-2.5 h-2.5 rounded-full shrink-0" 
                      style={{ backgroundColor: entry.fill }}
                    />
                    <span className="text-slate-700 text-xs truncate">{entry.name}</span>
                  </div>
                  <span className="font-semibold text-slate-900 text-xs whitespace-nowrap">
                    {entry.value} <span className="text-slate-500">({data[`${entry.dataKey}_pct`]}%)</span>
                  </span>
                </div>
              );
            })}
            {payload.length > 5 && (
              <p className="text-xs text-slate-500 italic pt-1">
                +{payload.length - 5} more families
              </p>
            )}
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">Fleet Composition</h3>
          <p className="text-sm text-slate-600 mt-1">Aircraft families by airline (top 15)</p>
        </div>
        <select
          value={selectedAirline}
          onChange={(e) => setSelectedAirline(e.target.value)}
          className="px-4 py-2 rounded-lg border border-slate-300 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {airlines.map(airline => (
            <option key={airline} value={airline}>
              {airline === 'all' ? 'All Airlines' : airline}
            </option>
          ))}
        </select>
      </div>

      <div className="relative z-10">
        <ResponsiveContainer width="100%" height={350}>
          <BarChart data={chartData} margin={{ top: 20, right: 30, bottom: 5, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis 
              dataKey="airline" 
              angle={-45}
              textAnchor="end"
              height={80}
              style={{ fontSize: '12px', fill: '#64748b' }}
            />
            <YAxis 
              style={{ fontSize: '12px', fill: '#64748b' }}
              label={{ value: 'Number of Aircraft', angle: -90, position: 'insideLeft', style: { fill: '#64748b' } }}
            />
            <Tooltip content={<CustomTooltip />} wrapperStyle={{ zIndex: 1000 }} />
            <Legend 
              wrapperStyle={{ paddingTop: '20px' }}
              iconType="circle"
            />
            
            {allFamilies.map((family, index) => (
              <Bar 
                key={family}
                dataKey={family}
                stackId="a"
                fill={familyColors[family] || familyColors.Other}
                radius={index === allFamilies.length - 1 ? [8, 8, 0, 0] : [0, 0, 0, 0]}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
};

// Top Performers Component
const TopPerformers = ({ data }) => {
  const topReliability = [...data]
    .sort((a, b) => (b.normalized_reliability_index || 0) - (a.normalized_reliability_index || 0))
    .slice(0, 3);

  const topOnTime = [...data]
    .sort((a, b) => (b.on_time_performance_pct || 0) - (a.on_time_performance_pct || 0))
    .slice(0, 3);

  const lowestCost = [...data]
    .sort((a, b) => (a.avg_delay_cost_per_flight || Infinity) - (b.avg_delay_cost_per_flight || Infinity))
    .slice(0, 3);

  const categories = [
    { title: 'Most Reliable', data: topReliability, metric: 'normalized_reliability_index', format: (v) => (v * 100).toFixed(1), color: 'purple' },
    { title: 'Best On-Time', data: topOnTime, metric: 'on_time_performance_pct', format: (v) => v.toFixed(1) + '%', color: 'green' },
    { title: 'Most Cost Efficient', data: lowestCost, metric: 'avg_delay_cost_per_flight', format: (v) => '$' + v.toFixed(0), color: 'blue' }
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="bg-white rounded-2xl p-6 shadow-card"
    >
      <h3 className="text-lg font-semibold text-slate-900 mb-6">Top Performers</h3>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {categories.map((category, idx) => (
          <div key={idx} className="space-y-3">
            <h4 className={`text-sm font-semibold text-${category.color}-600 flex items-center gap-2`}>
              <Award className="w-4 h-4" />
              {category.title}
            </h4>
            <div className="space-y-2">
              {category.data.map((airline, index) => (
                <div 
                  key={index}
                  className={`p-3 rounded-lg bg-${category.color}-50 border border-${category.color}-200`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className={`text-lg font-bold text-${category.color}-600`}>
                        #{index + 1}
                      </span>
                      <span className="font-semibold text-slate-900">
                        {airline.airline}
                      </span>
                    </div>
                    <span className={`text-sm font-bold text-${category.color}-700`}>
                      {category.format(airline[category.metric])}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
};

// Main Dashboard Component
const AirlineAircraftDashboard = () => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [airlineData, setAirlineData] = useState([]);
  const [aircraftData, setAircraftData] = useState([]);
  const [fleetData, setFleetData] = useState([]);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      
      const [airlineResponse, fleetAgeResponse, fleetCompResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/api/v1/airlines/performance`),
        fetch(`${API_BASE_URL}/api/v1/airlines/fleet/age-analysis`),
        fetch(`${API_BASE_URL}/api/v1/airlines/fleet/composition`)
      ]);

      const airlineJson = await airlineResponse.json();
      const fleetAgeJson = await fleetAgeResponse.json();
      const fleetCompJson = await fleetCompResponse.json();

      if (!airlineJson.success) {
        throw new Error(airlineJson.detail || 'Failed to fetch airline data');
      }

      setAirlineData(airlineJson.data || []);
      setAircraftData(fleetAgeJson.data || []);
      setFleetData(fleetCompJson.data || []);
      setError(null);
    } catch (error) {
      console.error('Error loading data:', error);
      setError(error.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-primary-600 border-t-transparent"></div>
          <p className="text-slate-600 font-medium">Loading dashboard data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="bg-white rounded-2xl shadow-card p-8 max-w-md text-center space-y-4">
          <div className="text-rose-500 text-5xl">⚠️</div>
          <h2 className="text-2xl font-bold text-slate-900">Connection Error</h2>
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
              Airline & Aircraft Analysis
            </h1>
            <p className="text-slate-600">Fleet management and airline performance insights for 2023</p>
          </div>
        </motion.div>

        {/* Top Performers */}
        <TopPerformers data={airlineData} />

        {/* Airline Comparison - Full Width */}
        <AirlineComparison data={airlineData} />

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <AircraftAgeScatter data={aircraftData} />
          <FleetComposition data={fleetData} />
        </div>

      </div>
    </div>
  );
};

export default AirlineAircraftDashboard;