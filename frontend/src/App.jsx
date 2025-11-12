import React, { useState, useMemo, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import TimePeriodSelector from './components/TimePeriodSelector';
import PeriodNavigator from './components/PeriodNavigator';
import KPICard from './components/KPICard';
import DelayAttributionChart from './components/DelayAttributionChart';
import TrendChart from './components/TrendChart';
import TopAirportsByDelayCost from './components/TopAirportsByDelayCost'; // Add this import
import { formatNumber, formatCurrency, calculateChange } from './utils/formatters';

// ============================================================================
// DIRECT API CONFIGURATION
// ============================================================================
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function App() {
  const [viewMode, setViewMode] = useState('total');
  const [currentPeriodIndex, setCurrentPeriodIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Data state
  const [currentData, setCurrentData] = useState(null);
  const [previousData, setPreviousData] = useState(null);
  const [aggregatedData, setAggregatedData] = useState([]);
  const [airportData, setAirportData] = useState([]); // Add airport data state
  const [maxIndices, setMaxIndices] = useState({
    daily: 364,
    weekly: 51,
    monthly: 11,
    quarterly: 3
  });

  // ============================================================================
  // FETCH METADATA ON MOUNT
  // ============================================================================
  useEffect(() => {
    const loadMetadata = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/metadata`);
        const data = await response.json();
        
        if (data.success) {
          setMaxIndices(data.max_indices);
        }
      } catch (err) {
        console.error('Error loading metadata:', err);
        // Continue with defaults
      }
    };

    loadMetadata();
  }, []);

  // ============================================================================
  // FETCH AIRPORT DATA
  // ============================================================================
  useEffect(() => {
    const loadAirportData = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/airports/top-delay-cost`);
        const data = await response.json();
        
        if (data.success) {
          setAirportData(data.data || []);
        }
      } catch (err) {
        console.error('Error loading airport data:', err);
      }
    };

    loadAirportData();
  }, []);

  // ============================================================================
  // FETCH DATA WHEN VIEW CHANGES
  // ============================================================================
  useEffect(() => {
  const loadData = async () => {
    setLoading(true);
    setError(null);

    try {
      if (viewMode === 'total') {
        // Fetch total year data for all components
        const [kpisResponse, allResponse, airportsResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/v1/kpis/total`),
          fetch(`${API_BASE_URL}/api/v1/kpis/daily`),
          fetch(`${API_BASE_URL}/api/v1/airports/top-delay-cost`)
        ]);

        const kpisJson = await kpisResponse.json();
        const allJson = await allResponse.json();
        const airportsJson = await airportsResponse.json();

        if (!kpisJson.success) {
          throw new Error(kpisJson.detail || 'Failed to fetch data');
        }

        setCurrentData(kpisJson.data);
        setPreviousData(null);
        setAggregatedData(allJson.data || []);
        setAirportData(airportsJson.data || []);
      } else {
        // Fetch period-specific data for all components
        const [periodResponse, allResponse, airportsResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/v1/kpis/${viewMode}/${currentPeriodIndex}`),
          fetch(`${API_BASE_URL}/api/v1/kpis/${viewMode}`),
          fetch(`${API_BASE_URL}/api/v1/airports/top-delay-cost/${viewMode}/${currentPeriodIndex}`)
        ]);

        const periodJson = await periodResponse.json();
        const allJson = await allResponse.json();
        const airportsJson = await airportsResponse.json();

        if (!periodJson.success) {
          throw new Error(periodJson.detail || 'Failed to fetch period data');
        }

        setCurrentData(periodJson.current);
        setPreviousData(periodJson.previous);
        setAggregatedData(allJson.data || []);
        setAirportData(airportsJson.data || []);
      }
    } catch (err) {
      console.error('Error loading data:', err);
      setError(err.message || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  loadData();
}, [viewMode, currentPeriodIndex]);

  // ============================================================================
  // CALCULATE KPIs
  // ============================================================================
  const kpis = useMemo(() => {
    if (!currentData) return [];

    return [
      {
        label: 'Total Flights',
        value: currentData.total_flights,
        formatter: formatNumber,
        change: previousData ? calculateChange(currentData.total_flights, previousData.total_flights) : null,
        isPositiveGood: true
      },
      {
        label: 'On-Time Performance',
        value: `${parseFloat(currentData.on_time_pct).toFixed(1)}%`,
        formatter: null,
        change: previousData ? calculateChange(parseFloat(currentData.on_time_pct), parseFloat(previousData.on_time_pct)) : null,
        isPositiveGood: true
      },
      {
        label: 'Cancellation Rate',
        value: `${parseFloat(currentData.cancellation_rate).toFixed(2)}%`,
        formatter: null,
        change: previousData ? calculateChange(parseFloat(currentData.cancellation_rate), parseFloat(previousData.cancellation_rate)) : null,
        isPositiveGood: false
      },
      {
        label: 'Delay Cost',
        value: currentData.total_delay_cost_usd,
        formatter: formatCurrency,
        change: previousData ? calculateChange(currentData.total_delay_cost_usd, previousData.total_delay_cost_usd) : null,
        isPositiveGood: false
      }
    ];
  }, [currentData, previousData]);

  // ============================================================================
  // EVENT HANDLERS
  // ============================================================================
  const handleViewModeChange = (mode) => {
    setViewMode(mode);
    setCurrentPeriodIndex(0); // Reset to first period
  };

  const handleAirportSelect = (airport) => {
    // Handle airport drill-down
    console.log('Selected airport:', airport);
    // You can implement modal, detail view, or navigation here
  };

  // ============================================================================
  // LOADING STATE
  // ============================================================================
  if (loading && !currentData) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-primary-600 border-t-transparent"></div>
          <p className="text-slate-600 font-medium">Loading dashboard data...</p>
        </div>
      </div>
    );
  }

  // ============================================================================
  // ERROR STATE
  // ============================================================================
  if (error && !currentData) {
    return (
      <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 flex items-center justify-center">
        <div className="bg-white rounded-2xl shadow-card p-8 max-w-md text-center space-y-4">
          <div className="text-rose-500 text-5xl">⚠️</div>
          <h2 className="text-2xl font-bold text-slate-900">Connection Error</h2>
          <p className="text-slate-600">{error}</p>
          <div className="flex gap-3 justify-center">
            <button
              onClick={() => window.location.reload()}
              className="bg-primary-600 hover:bg-primary-700 text-white font-medium px-6 py-3 rounded-xl transition-all"
            >
              Retry
            </button>
            <button
              onClick={() => window.open(`${API_BASE_URL}/health`, '_blank')}
              className="bg-slate-200 hover:bg-slate-300 text-slate-700 font-medium px-6 py-3 rounded-xl transition-all"
            >
              Check API
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ============================================================================
  // MAIN RENDER
  // ============================================================================
  return (
    <div className="min-h-screen bg-linear-to-br from-slate-50 via-slate-100 to-slate-200 p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="flex items-start justify-between"
        >
          <div className="space-y-2">
            <h1 className="text-4xl font-bold text-slate-900">
              Flight Operations Intelligence
            </h1>
            <p className="text-slate-600">Comprehensive performance analytics for 2023</p>
          </div>
          <div className="text-right text-sm">
            <div className="font-medium text-slate-700">Data Period</div>
            <div className="text-slate-500">January 1 - December 31, 2023</div>
            {loading && (
              <div className="mt-2 flex items-center justify-end gap-2 text-primary-600">
                <div className="animate-spin rounded-full h-3 w-3 border-2 border-primary-600 border-t-transparent"></div>
                <span className="text-xs">Updating...</span>
              </div>
            )}
          </div>
        </motion.div>

        {/* Time Period Selector */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="flex items-center gap-4 flex-wrap"
        >
          <TimePeriodSelector 
            selected={viewMode} 
            onChange={handleViewModeChange} 
          />
          
          <PeriodNavigator 
            viewMode={viewMode}
            currentIndex={currentPeriodIndex}
            maxIndex={maxIndices[viewMode] || 0}
            onChange={setCurrentPeriodIndex}
          />
        </motion.div>

        {/* KPI Cards */}
        <AnimatePresence mode="wait">
          <motion.div
            key={`${viewMode}-${currentPeriodIndex}`}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3 }}
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
          >
            {kpis.map((kpi, index) => (
              <motion.div
                key={kpi.label}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.1 * index }}
              >
                <KPICard {...kpi} />
              </motion.div>
            ))}
          </motion.div>
        </AnimatePresence>

        {/* Trend Chart - Full Width */}
        <AnimatePresence mode="wait">
          <motion.div
            key={`trend-${viewMode}`}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3 }}
            className="w-full"
          >
            <TrendChart data={aggregatedData} viewMode={viewMode} />
          </motion.div>
        </AnimatePresence>

        {/* Charts Section - Two Columns */}
        <AnimatePresence mode="wait">
          <motion.div
            key={`charts-${viewMode}`}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3 }}
            className="grid grid-cols-1 lg:grid-cols-2 gap-6"
          >
            <DelayAttributionChart data={currentData} />
            <TopAirportsByDelayCost 
              data={airportData} 
              onAirportSelect={handleAirportSelect}
            />
          </motion.div>
        </AnimatePresence>

      </div>
    </div>
  );
}

export default App;