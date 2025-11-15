import React, { useState, useMemo, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { CloudRain, Wind, Snowflake, TrendingUp, AlertCircle, RefreshCw, Info } from 'lucide-react';
import { createPortal } from 'react-dom';

// Add metric explanations for correlation analysis
const correlationExplanations = {
    correlation_coefficient: {
        title: "Correlation Coefficient (r)",
        description: "Measures the strength and direction of the relationship between weather conditions and flight delays. Values range from -1 (perfect negative correlation) to +1 (perfect positive correlation).",
        interpretation: "|r| > 0.7: Strong, 0.3 < |r| ≤ 0.7: Moderate, |r| ≤ 0.3: Weak"
    },
    scatter_plot: {
        title: "Scatter Plot Analysis",
        description: "Each point represents a month's weather data vs average delays. The pattern shows how delays change with weather conditions.",
        interpretation: "Upward trend = more delays in worse weather, No pattern = little relationship"
    },
    weather_metrics: {
        title: "Weather Metrics",
        description: "Different weather factors affect aviation differently. Precipitation impacts visibility and runway conditions, wind affects takeoff/landing, and snow causes major operational disruptions.",
        interpretation: "Compare how different weather types correlate with delays"
    }
};

const WeatherCorrelationChart = ({ selectedAirport, selectedRegion }) => {
  const [weatherMetric, setWeatherMetric] = useState('prcp');
  const [chartData, setChartData] = useState(null);
  const [correlation, setCorrelation] = useState({ coefficient: 0, sampleSize: 0 });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Add tooltip state
  const [showTooltip, setShowTooltip] = useState(null);
  const [triggerRect, setTriggerRect] = useState(null);

  const metricConfig = {
    prcp: { label: 'Precipitation', unit: 'mm', icon: CloudRain, color: '#3b82f6' },
    wspd: { label: 'Wind Speed', unit: 'km/h', icon: Wind, color: '#8b5cf6' },
    snow: { label: 'Snowfall', unit: 'mm', icon: Snowflake, color: '#60a5fa' }
  };

  // Portal Tooltip Component (same as before)
  const PortalTooltip = () => {
    if (!showTooltip || !triggerRect) return null;

    const viewportHeight = window.innerHeight;
    const viewportWidth = window.innerWidth;
    
    let top = triggerRect.bottom + 8;
    let left = triggerRect.left;
    
    const tooltipHeight = 200;
    if (top + tooltipHeight > viewportHeight - 20) {
      top = triggerRect.top - tooltipHeight - 8;
    }
    
    const tooltipWidth = 320;
    if (left + tooltipWidth > viewportWidth - 20) {
      left = viewportWidth - tooltipWidth - 20;
    }

    return createPortal(
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 10 }}
        className="fixed z-9999 w-80 p-4 bg-white rounded-2xl shadow-xl border border-slate-200/80 backdrop-blur-sm"
        style={{
          left: `${left}px`,
          top: `${top}px`
        }}
      >
        <h4 className="font-semibold text-slate-900 text-sm mb-2">
          {correlationExplanations[showTooltip]?.title || 'Information'}
        </h4>
        <p className="text-slate-600 text-sm mb-3">
          {correlationExplanations[showTooltip]?.description || 'No description available.'}
        </p>
        <div className="bg-slate-50 rounded-lg p-3">
          <p className="text-xs text-slate-500 font-medium">Interpretation:</p>
          <p className="text-xs text-slate-600 mt-1">
            {correlationExplanations[showTooltip]?.interpretation || 'Interpretation guide not available.'}
          </p>
        </div>
      </motion.div>,
      document.body
    );
  };

  // MetricTooltip Component (same pattern)
  const MetricTooltip = ({ metric, children }) => {
    const elementRef = useRef(null);

    const handleMouseEnter = (e) => {
      e.stopPropagation();
      if (elementRef.current) {
        const rect = elementRef.current.getBoundingClientRect();
        setTriggerRect(rect);
        setShowTooltip(metric);
      }
    };

    const handleMouseLeave = (e) => {
      e.stopPropagation();
      setShowTooltip(null);
      setTriggerRect(null);
    };

    return (
      <div 
        ref={elementRef}
        className="relative inline-flex items-center"
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
      >
        {children}
        <Info className="w-4 h-4 text-slate-400 ml-1 cursor-help hover:text-slate-600 transition-colors" />
      </div>
    );
  };

  const fetchData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      params.append('weather_metric', weatherMetric);
      if (selectedAirport) {
        params.append('airport_code', selectedAirport);
      }
      if (selectedRegion) {
        params.append('region', selectedRegion);
      }

      const url = `http://localhost:8000/api/v1/weather/correlation?${params.toString()}`;
      console.log('🔍 Fetching from:', url);

      const response = await fetch(url);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('✅ API Response received:', result);
      
      if (result.success) {
        setChartData(result.data || []);
        setCorrelation({
          coefficient: result.correlation || 0,
          sampleSize: result.sample_size || 0
        });
      } else {
        throw new Error(result.error || result.message || 'API returned unsuccessful response');
      }
    } catch (error) {
      console.error('❌ Error fetching correlation data:', error);
      setError(error.message);
      setChartData([]);
      setCorrelation({ coefficient: 0, sampleSize: 0 });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [weatherMetric, selectedAirport, selectedRegion]); 

  const getMonthName = (month) => {
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return months[month - 1] || 'Unknown';
  };

  const processedData = useMemo(() => {
    if (!chartData || !Array.isArray(chartData)) return [];
    return chartData.map(item => ({
      ...item,
      monthName: getMonthName(item.month),
      radius: Math.min(20, Math.max(5, Math.sqrt(item.total_flights || 1) * 0.3))
    }));
  }, [chartData]);

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload[0]) {
      const data = payload[0].payload;
      return (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white/95 backdrop-blur-sm rounded-2xl shadow-lg p-4 border border-slate-200/60"
        >
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: metricConfig[weatherMetric].color }} />
              <p className="font-semibold text-slate-900">{data.airport_code}</p>
            </div>
            <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
              <span className="text-slate-500">Month:</span>
              <span className="font-medium text-slate-900">{data.monthName}</span>
              
              <span className="text-slate-500">{metricConfig[weatherMetric].label}:</span>
              <span className="font-medium text-slate-900">
                {data.weather_value?.toFixed(1)} {metricConfig[weatherMetric].unit}
              </span>
              
              <span className="text-slate-500">Avg Delay:</span>
              <span className="font-medium text-red-500">{data.avg_delay?.toFixed(1)} min</span>
              
              <span className="text-slate-500">Flights:</span>
              <span className="font-medium text-slate-900">{data.total_flights}</span>
            </div>
          </div>
        </motion.div>
      );
    }
    return null;
  };

  if (error) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60"
      >
        <div className="flex items-center gap-3 text-red-600 mb-4">
          <AlertCircle className="w-6 h-6" />
          <h3 className="text-lg font-semibold">Error Loading Data</h3>
        </div>
        <p className="text-slate-700 mb-4">{error}</p>
        <button
          onClick={fetchData}
          className="flex items-center gap-2 px-4 py-2 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Retry
        </button>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60"
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            Weather vs Delay Correlation
          </h3>
          <p className="text-sm text-slate-500 mt-1">
            {selectedAirport ? `Showing data for ${selectedAirport}` : 'All airports'}
          </p>
        </div>
        
        <div className="flex items-center gap-2 bg-slate-100 rounded-xl p-1">
          {Object.entries(metricConfig).map(([key, config]) => {
            const Icon = config.icon;
            return (
              <button
                key={key}
                onClick={() => setWeatherMetric(key)}
                disabled={isLoading}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-all ${
                  weatherMetric === key
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                } ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                <Icon className="w-4 h-4" />
                {config.label}
              </button>
            );
          })}
        </div>
      </div>

      {isLoading ? (
        <div className="h-80 flex items-center justify-center">
          <div className="flex items-center gap-2 text-slate-500">
            <RefreshCw className="w-4 h-4 animate-spin" />
            Loading correlation data...
          </div>
        </div>
      ) : (
        <>
          {/* Add tooltip for the scatter plot */}
          <div className="mb-4 flex justify-end">
            <MetricTooltip metric="scatter_plot">
              <span className="text-sm text-slate-600 font-medium">Chart Guide</span>
            </MetricTooltip>
          </div>

          <div className="h-80 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 20, right: 30, bottom: 20, left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis 
                  dataKey="weather_value" 
                  name={metricConfig[weatherMetric].label}
                  unit={metricConfig[weatherMetric].unit}
                  tick={{ fill: '#64748b', fontSize: 12 }}
                  axisLine={{ stroke: '#e2e8f0' }}
                  tickFormatter={(value) => `${value?.toFixed(1)}`}
                  interval="preserveStartEnd"
                />
                <YAxis 
                  dataKey="avg_delay" 
                  name="Average Delay"
                  unit="min"
                  tick={{ fill: '#64748b' }}
                  axisLine={{ stroke: '#e2e8f0' }}
                  tickFormatter={(value) => `${value?.toFixed(1)}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Scatter data={processedData} fill={metricConfig[weatherMetric].color}>
                  {processedData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={metricConfig[weatherMetric].color} opacity={0.7} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 p-4 bg-slate-50/80 rounded-xl border border-slate-200/60">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MetricTooltip metric="weather_metrics">
                  <span className="text-slate-700 font-medium">Correlation Analysis</span>
                </MetricTooltip>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-sm text-slate-500">
                  {processedData.length} data points
                </div>
                <MetricTooltip metric="correlation_coefficient">
                  <div className={`px-3 py-2 rounded-lg font-semibold text-sm ${
                    Math.abs(correlation.coefficient) > 0.7 ? 'bg-red-100 text-red-800' :
                    Math.abs(correlation.coefficient) > 0.3 ? 'bg-yellow-100 text-yellow-800' :
                    'bg-green-100 text-green-800'
                  }`}>
                    r = {correlation.coefficient?.toFixed(3)} (n={correlation.sampleSize})
                  </div>
                </MetricTooltip>
              </div>
            </div>
          </div>
        </>
      )}

      {/* Single Portal Tooltip */}
      <PortalTooltip />
    </motion.div>
  );
};

export default WeatherCorrelationChart;