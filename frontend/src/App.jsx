import React, { useState, useMemo, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import TimePeriodSelector from './components/TimePeriodSelector';
import PeriodNavigator from './components/PeriodNavigator';
import KPICard from './components/KPICard';
import DelayAttributionChart from './components/DelayAttributionChart';
import TrendChart from './components/TrendChart';
import TopAirportsByDelayCost from './components/TopAirportsByDelayCost';
import NetworkDashboard from './components/NetworkDashboard';
import WeatherImpactDashboard from './components/WeatherImpactDashboard';
import WeatherSimulationDashboard from './components/WeatherSimulationDashboard';
import AirlineAircraftDashboard from './components/AirlineAircraftDashboard';
import CostBusinessImpactDashboard from './components/CostBusinessImpactDashboard';
import { formatNumber, formatCurrency, calculateChange } from './utils/formatters';
import { 
  Trophy, 
  Map, 
  CloudRain, 
  Sigma, 
  Settings, 
  PlaneLanding, 
  DollarSign,
  BarChart3,
  Users 
} from 'lucide-react';

// ============================================================================
// DIRECT API CONFIGURATION
// ============================================================================
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// ============================================================================
// DASHBOARDS CONFIGURATION
// ============================================================================
const dashboards = [
  { 
    id: 'operations', 
    label: 'Operations', 
    icon: Trophy, 
    description: 'High-level KPIs, delay summary & overall performance'
  },
  { 
    id: 'network', 
    label: 'Network Analysis', 
    icon: Map, 
    description: 'Geographic routes, hub centrality & performance'
  },
  { 
    id: 'weather', 
    label: 'Weather Impact', 
    icon: CloudRain, 
    description: 'Correlation between weather conditions and delays'
  },
  { 
    id: 'predictive', 
    label: 'Predictive Analytics', 
    icon: Sigma, 
    description: 'Forecasting flight risk and key delay drivers'
  },
  { 
    id: 'simulation', 
    label: 'Scenario Simulation', 
    icon: Settings, 
    description: 'Interactive "what-if" operational planning'
  },
  { 
    id: 'aircraft', 
    label: 'Fleet & Airlines', 
    icon: PlaneLanding, 
    description: 'Aircraft age analysis and airline partner comparison'
  },
  { 
    id: 'finance', 
    label: 'Cost & Business', 
    icon: DollarSign, 
    description: 'Delay cost breakdown, monthly trend & ROI calculation'
  }
];

// Dashboard Navigation Component
const DashboardNavigation = ({ activeDashboard, onDashboardChange, isSwitching, dashboards }) => {
  return (
    <div className="bg-white/80 backdrop-blur-xl rounded-3xl shadow-soft border border-white/60 p-3 relative w-full">
      {/* Loading Overlay */}
      <AnimatePresence>
        {isSwitching && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 bg-white/80 backdrop-blur-sm rounded-3xl z-10 flex items-center justify-center"
          >
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.8, opacity: 0 }}
              className="flex items-center gap-3 text-slate-600"
            >
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                className="w-5 h-5 border-2 border-primary-500 border-t-transparent rounded-full"
              />
              <span className="font-medium text-sm">Loading Dashboard...</span>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex items-center justify-between gap-1 w-full">
        {dashboards.map((dashboard) => {
          const Icon = dashboard.icon;
          const isActive = activeDashboard === dashboard.id;
          
          return (
            <motion.button
              key={dashboard.id}
              onClick={() => onDashboardChange(dashboard.id)}
              disabled={isSwitching}
              title={dashboard.description}
              className={`
                relative px-5 py-3 rounded-2xl font-semibold text-sm
                transition-all duration-300 flex items-center justify-center
                flex-1 min-w-0 whitespace-nowrap
                ${isActive 
                  ? 'text-slate-900 shadow-card bg-white' 
                  : 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                }
                ${isSwitching ? 'opacity-50 cursor-not-allowed' : ''}
              `}
              whileHover={isSwitching ? {} : { 
                scale: isActive ? 1 : 1.02,
                y: -1
              }}
              whileTap={isSwitching ? {} : { scale: 0.98 }}
            >
              {isActive && (
                <motion.div
                  layoutId="dashboardActive"
                  className="absolute inset-0 bg-white rounded-2xl border border-slate-200/60 shadow-sm"
                  transition={{ 
                    type: "spring", 
                    bounce: 0.15, 
                    duration: 0.7 
                  }}
                />
              )}
              <span className={`relative z-10 ${isActive ? 'font-bold' : 'font-medium'}`}>
                {dashboard.label}
              </span>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
};

// Skeleton Loading Component
const DashboardSkeleton = () => (
  <div className="space-y-6">
    {/* KPI Skeletons */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      {[...Array(4)].map((_, i) => (
        <motion.div
          key={i}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: i * 0.1 }}
          className="bg-white rounded-2xl shadow-soft p-6 space-y-3"
        >
          <div className="flex justify-between items-start">
            <div className="h-4 bg-slate-200 rounded w-1/2"></div>
            <div className="h-6 bg-slate-200 rounded w-1/4"></div>
          </div>
          <div className="h-8 bg-slate-200 rounded w-3/4"></div>
        </motion.div>
      ))}
    </div>
    
    {/* Chart Skeletons */}
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {[...Array(2)].map((_, i) => (
        <div key={i} className="bg-white rounded-2xl shadow-soft p-6 h-80">
          <div className="h-6 bg-slate-200 rounded w-1/3 mb-4"></div>
          <div className="h-full bg-slate-100 rounded-lg"></div>
        </div>
      ))}
    </div>
  </div>
);

function App() {
  const [viewMode, setViewMode] = useState('total');
  const [currentPeriodIndex, setCurrentPeriodIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Dashboard navigation state
  const [activeDashboard, setActiveDashboard] = useState('operations');
  const [isSwitching, setIsSwitching] = useState(false);
  
  // Data state
  const [currentData, setCurrentData] = useState(null);
  const [previousData, setPreviousData] = useState(null);
  const [aggregatedData, setAggregatedData] = useState([]);
  const [airportData, setAirportData] = useState([]);
  const [maxIndices, setMaxIndices] = useState({
    daily: 364,
    weekly: 51,
    monthly: 11,
    quarterly: 3
  });

  // ============================================================================
  // DASHBOARD NAVIGATION HANDLER
  // ============================================================================
  const handleDashboardChange = (dashboardId) => {
    if (dashboardId === activeDashboard) return;
    
    setIsSwitching(true);
    
    // Small delay to show loading state for smooth UX
    setTimeout(() => {
      setActiveDashboard(dashboardId);
      setIsSwitching(false);
    }, 400);
  };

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
    setCurrentPeriodIndex(0);
  };

  const handleAirportSelect = (airport) => {
    console.log('Selected airport:', airport);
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
              Flight Operations Dashboard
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

        {/* Dashboard Navigation */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="w-full"
        >
          <DashboardNavigation 
            activeDashboard={activeDashboard}
            onDashboardChange={handleDashboardChange}
            isSwitching={isSwitching}
            dashboards={dashboards}
          />
        </motion.div>

        {/* Time Period Selector - Only show for Operations dashboard */}
        {activeDashboard === 'operations' && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.5, delay: 0.2 }}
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
        )}

        {/* Main Content Area */}
        <AnimatePresence mode="wait">
          {isSwitching ? (
            // Loading State
            <motion.div
              key="dashboard-loading"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="min-h-[400px] flex items-center justify-center"
            >
              <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className="text-center space-y-4"
              >
                <motion.div
                  animate={{ 
                    rotate: 360,
                    scale: [1, 1.1, 1]
                  }}
                  transition={{ 
                    rotate: { duration: 1.5, repeat: Infinity, ease: "linear" },
                    scale: { duration: 1, repeat: Infinity }
                  }}
                  className="w-12 h-12 border-3 border-primary-500 border-t-transparent rounded-full mx-auto"
                />
                <div className="space-y-2">
                  <h3 className="font-semibold text-slate-900">Loading Dashboard</h3>
                  <p className="text-slate-600 text-sm">Preparing your analytics...</p>
                </div>
              </motion.div>
            </motion.div>
          ) : (
            // Dashboard Content
            <motion.div
              key={activeDashboard}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
              className="space-y-8"
            >
              {activeDashboard === 'operations' && (
                <>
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
                </>
              )}

              {activeDashboard === 'network' && (
                <NetworkDashboard />
              )}

              {activeDashboard === 'weather' && (
                <WeatherImpactDashboard />
              )}

              {activeDashboard === 'simulation' && (
                <WeatherSimulationDashboard />
              )}

              {activeDashboard === 'aircraft' && (
                <AirlineAircraftDashboard />
              )}

              {activeDashboard === 'finance' && (
                <CostBusinessImpactDashboard />
              )}

              {/* Placeholder for other dashboards */}
              {!['operations', 'network', 'weather', 'simulation', 'aircraft', 'finance'].includes(activeDashboard) && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="bg-white rounded-2xl shadow-card p-12 text-center min-h-[400px] flex items-center justify-center"
                >
                  <div>
                    <div className="text-6xl mb-4">🚧</div>
                    <h3 className="text-2xl font-bold text-slate-900 mb-2">
                      {dashboards.find(d => d.id === activeDashboard)?.label || 'Dashboard'}
                    </h3>
                    <p className="text-slate-600 max-w-md">
                      {dashboards.find(d => d.id === activeDashboard)?.description || 'This dashboard is under development.'}
                    </p>
                  </div>
                </motion.div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

      </div>
    </div>
  );
}

export default App;