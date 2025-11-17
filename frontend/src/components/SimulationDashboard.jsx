import React, { useState, useMemo, useCallback, useRef, useEffect } from 'react';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer, ArcLayer } from '@deck.gl/layers';
import { Map } from 'react-map-gl/maplibre';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Play, AlertTriangle, Plane, CloudRain, Wind, 
  Snowflake, Users, Clock, DollarSign, Target,
  BarChart3, TrendingUp, RefreshCw, Zap,
  MapPin, Navigation, Maximize2, Minimize2
} from 'lucide-react';

// Apple-inspired design
const MAP_STYLE = 'https://tiles.stadiamaps.com/styles/alidade_smooth_dark.json';

const COLOR_PALETTE = {
  primary: [0, 122, 255],      // Apple Blue
  success: [52, 199, 89],      // Apple Green
  warning: [255, 159, 10],     // Apple Orange
  danger: [255, 69, 58],       // Apple Red
  accent: [175, 82, 222],      // Apple Purple
  background: [242, 242, 247], // System Gray 6
  textPrimary: [28, 28, 30],   // Label
  textSecondary: [142, 142, 147] // Secondary Label
};

// Top 10 hubs
const airports = [
  { code: 'ATL', name: 'Hartsfield-Jackson Atlanta', city: 'Atlanta', state: 'GA', latitude: 33.6367, longitude: -84.4281 },
  { code: 'ORD', name: "O'Hare International", city: 'Chicago', state: 'IL', latitude: 41.9742, longitude: -87.9073 },
  { code: 'DFW', name: 'Dallas/Fort Worth', city: 'Dallas', state: 'TX', latitude: 32.8998, longitude: -97.0403 },
  { code: 'DEN', name: 'Denver International', city: 'Denver', state: 'CO', latitude: 39.8561, longitude: -104.6737 },
  { code: 'LAX', name: 'Los Angeles International', city: 'Los Angeles', state: 'CA', latitude: 33.9416, longitude: -118.4085 },
  { code: 'CLT', name: 'Charlotte Douglas', city: 'Charlotte', state: 'NC', latitude: 35.2144, longitude: -80.9473 },
  { code: 'LAS', name: 'Harry Reid International', city: 'Las Vegas', state: 'NV', latitude: 36.0840, longitude: -115.1537 },
  { code: 'PHX', name: 'Phoenix Sky Harbor', city: 'Phoenix', state: 'AZ', latitude: 33.4343, longitude: -112.0117 },
  { code: 'MIA', name: 'Miami International', city: 'Miami', state: 'FL', latitude: 25.7932, longitude: -80.2906 },
  { code: 'SEA', name: 'Seattle-Tacoma', city: 'Seattle', state: 'WA', latitude: 47.4502, longitude: -122.3088 }
];

const API_BASE_URL = 'http://localhost:8000';

// Utility functions
const formatNumber = (num) => {
  if (num === null || num === undefined) return '0';
  return new Intl.NumberFormat().format(Math.round(num));
};

const formatCurrency = (amount) => {
  if (amount === null || amount === undefined) return '$0';
  return new Intl.NumberFormat('en-US', { 
    style: 'currency', 
    currency: 'USD', 
    minimumFractionDigits: 0,
    maximumFractionDigits: 0 
  }).format(Math.round(amount));
};

const formatDecimal = (num, decimals = 1) => {
  if (num === null || num === undefined) return '0';
  return Number(num).toFixed(decimals);
};

const SimulationDashboard = () => {
  const [simulationType, setSimulationType] = useState('weather');
  const [isRunning, setIsRunning] = useState(false);
  const [results, setResults] = useState(null);
  const [selectedAirport, setSelectedAirport] = useState('ATL');
  const [lastUpdated, setLastUpdated] = useState(null);
  const [hoverInfo, setHoverInfo] = useState(null);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const [mapLoaded, setMapLoaded] = useState(false);
  
  const mapContainerRef = useRef(null);
  const [mapDimensions, setMapDimensions] = useState({ width: 0, height: 0 });

  // Weather simulation params
  const [weatherParams, setWeatherParams] = useState({
    precipitation: 10,
    wind_speed: 20,
    snow_depth: 5
  });

  // Fleet reallocation params
  const [fleetParams, setFleetParams] = useState({
    grounding_percent: 15,
    criteria: 'oldest_first',
    optimization_goal: 'minimize_pax_impact'
  });

  // Schedule optimization params
  const [scheduleParams, setScheduleParams] = useState({
    origin_airport: 'ATL',
    destination_airport: 'LAX',
    time_shift: 0
  });

  // View state for map
  const [viewState, setViewState] = useState({
    longitude: -98.5795,
    latitude: 39.8283,
    zoom: 3,
    pitch: 0,
    bearing: 0
  });

  // Update map dimensions
  useEffect(() => {
    const updateDimensions = () => {
      if (mapContainerRef.current) {
        const { width, height } = mapContainerRef.current.getBoundingClientRect();
        setMapDimensions({ width, height });
      }
    };

    updateDimensions();
    window.addEventListener('resize', updateDimensions);

    return () => window.removeEventListener('resize', updateDimensions);
  }, []);

  // Handle ESC key for full screen
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && isFullScreen) {
        setIsFullScreen(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isFullScreen]);

  // API calls (keep your existing API functions)
  const runWeatherSimulation = async () => {
    setIsRunning(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/simulations/weather`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          airport_code: selectedAirport,
          precipitation: weatherParams.precipitation,
          wind_speed: weatherParams.wind_speed,
          snow_depth: weatherParams.snow_depth
        })
      });
      
      if (!response.ok) throw new Error(`API error: ${response.status}`);
      const data = await response.json();
      setResults(data);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Weather simulation error:', error);
      alert(`Failed to run simulation: ${error.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  const runFleetSimulation = async () => {
    setIsRunning(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/simulations/fleet-reallocation`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          grounding_percent: fleetParams.grounding_percent,
          criteria: fleetParams.criteria,
          optimization_goal: fleetParams.optimization_goal
        })
      });
      
      if (!response.ok) throw new Error(`API error: ${response.status}`);
      const data = await response.json();
      setResults(data);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Fleet simulation error:', error);
      alert(`Failed to run simulation: ${error.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  const runScheduleSimulation = async () => {
    setIsRunning(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/simulations/schedule-optimization`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin_airport: scheduleParams.origin_airport,
          destination_airport: scheduleParams.destination_airport,
          time_shift: scheduleParams.time_shift
        })
      });
      
      if (!response.ok) throw new Error(`API error: ${response.status}`);
      const data = await response.json();
      setResults(data);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Schedule simulation error:', error);
      alert(`Failed to run simulation: ${error.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  const handleSimulationRun = () => {
    switch (simulationType) {
      case 'weather': runWeatherSimulation(); break;
      case 'fleet': runFleetSimulation(); break;
      case 'schedule': runScheduleSimulation(); break;
      default: runWeatherSimulation();
    }
  };

  // FIXED Map layers - Simplified and more reliable
  const mapLayers = useMemo(() => {
    if (!results) return [];

    const selectedAirportData = airports.find(a => a.code === selectedAirport);
    if (!selectedAirportData) return [];

    const layers = [];

    // Base airport layer
    layers.push(new ScatterplotLayer({
      id: 'base-airports',
      data: airports,
      getPosition: d => [d.longitude, d.latitude],
      getRadius: 1000,
      getFillColor: d => d.code === selectedAirport ? COLOR_PALETTE.primary : [255, 255, 255, 100],
      getLineColor: d => d.code === selectedAirport ? COLOR_PALETTE.primary : [200, 200, 200],
      getLineWidth: 2,
      radiusMinPixels: 4,
      radiusMaxPixels: 8,
      pickable: true,
      onHover: info => setHoverInfo(info)
    }));

    if (simulationType === 'weather' && results.affected_routes) {
      // Weather routes
      const routeData = results.affected_routes.slice(0, 20).map(route => {
        const origin = airports.find(a => a.code === route.origin_airport);
        const destination = airports.find(a => a.code === route.destination_airport);
        if (!origin || !destination) return null;
        
        return { 
          ...route, 
          sourcePosition: [origin.longitude, origin.latitude], 
          targetPosition: [destination.longitude, destination.latitude],
        };
      }).filter(Boolean);

      if (routeData.length > 0) {
        layers.push(new ArcLayer({
          id: 'weather-routes',
          data: routeData,
          getSourcePosition: d => d.sourcePosition,
          getTargetPosition: d => d.targetPosition,
          getSourceColor: COLOR_PALETTE.warning,
          getTargetColor: COLOR_PALETTE.warning,
          getWidth: 2,
          widthMinPixels: 1,
          widthMaxPixels: 4
        }));
      }

    } else if (simulationType === 'fleet' && results.cancellation_recommendations) {
      // Fleet routes
      const routeData = results.cancellation_recommendations.slice(0, 15).map(rec => {
        const origin = airports.find(a => a.code === rec.origin_airport);
        const destination = airports.find(a => a.code === rec.destination_airport);
        if (!origin || !destination) return null;
        return { 
          ...rec, 
          sourcePosition: [origin.longitude, origin.latitude], 
          targetPosition: [destination.longitude, destination.latitude] 
        };
      }).filter(Boolean);

      if (routeData.length > 0) {
        layers.push(new ArcLayer({
          id: 'fleet-routes',
          data: routeData,
          getSourcePosition: d => d.sourcePosition,
          getTargetPosition: d => d.targetPosition,
          getSourceColor: COLOR_PALETTE.danger,
          getTargetColor: COLOR_PALETTE.danger,
          getWidth: 2,
          widthMinPixels: 1,
          widthMaxPixels: 4
        }));
      }
    }

    return layers;
  }, [results, simulationType, selectedAirport]);

  // Apple-style tooltip
  const MapTooltip = ({ info }) => {
    if (!info || !info.object) return null;

    const airport = info.object;
    
    return (
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 5 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="bg-white/95 backdrop-blur-sm rounded-2xl shadow-lg p-4 border border-slate-200/60 max-w-xs pointer-events-none"
      >
        <div className="flex items-center gap-3 mb-3">
          <div className="p-2 bg-slate-100 rounded-xl">
            <MapPin className="w-4 h-4 text-slate-700" />
          </div>
          <div>
            <p className="font-semibold text-slate-900">{airport.code}</p>
            <p className="text-sm text-slate-600">{airport.name}</p>
          </div>
        </div>
        
        <div className="space-y-2">
          <div className="flex justify-between items-center">
            <span className="text-sm text-slate-500">Location</span>
            <span className="text-sm font-medium text-slate-900">
              {airport.city}, {airport.state}
            </span>
          </div>
        </div>
      </motion.div>
    );
  };

  // Impact Summary Components with Apple styling
  const renderWeatherResults = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Flights Affected</span>
        <span className="font-semibold text-slate-900">{formatNumber(results.impact_summary?.flights_affected)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Passengers</span>
        <span className="font-semibold text-slate-900">{formatNumber(results.impact_summary?.passengers_affected)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Delay Minutes</span>
        <span className="font-semibold text-red-500">{formatNumber(results.impact_summary?.total_delay_minutes)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Cost Impact</span>
        <span className="font-semibold text-red-500">{formatCurrency(results.impact_summary?.estimated_cost_usd)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Avg Delay Increase</span>
        <span className="font-semibold text-orange-500">+{formatDecimal(results.impact_summary?.avg_delay_increase)}min</span>
      </div>
    </div>
  );

  const renderFleetResults = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Flights Cancelled</span>
        <span className="font-semibold text-red-500">{formatNumber(results.impact_summary?.flights_cancelled)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Passengers Affected</span>
        <span className="font-semibold text-slate-900">{formatNumber(results.impact_summary?.passengers_affected)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Aircraft Grounded</span>
        <span className="font-semibold text-slate-900">{formatNumber(results.impact_summary?.grounded_aircraft_count)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Revenue Loss</span>
        <span className="font-semibold text-red-500">{formatCurrency(results.impact_summary?.revenue_loss_estimate)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Avg Aircraft Age</span>
        <span className="font-semibold text-slate-900">{formatDecimal(results.impact_summary?.average_aircraft_age_grounded)}yrs</span>
      </div>
    </div>
  );

  const renderScheduleResults = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Current Delay</span>
        <span className="font-semibold text-slate-900">{formatDecimal(results.current_schedule?.avg_delay)}min</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Proposed Delay</span>
        <span className="font-semibold text-green-500">{formatDecimal(results.recommended_schedule?.avg_delay)}min</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Delay Reduction</span>
        <span className="font-semibold text-green-500">-{formatDecimal(results.savings_analysis?.delay_reduction_minutes)}min</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className="text-slate-600">Annual Savings</span>
        <span className="font-semibold text-green-500">{formatCurrency(results.savings_analysis?.estimated_annual_savings)}</span>
      </div>
      {results.recommendation_metadata && (
        <div className="pt-3 border-t border-slate-200/60">
          <div className="text-xs text-slate-500">
            {results.recommendation_metadata.reason}
          </div>
        </div>
      )}
    </div>
  );

  // Control renderers with Apple styling
  const renderWeatherControls = () => (
    <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">Hub Airport</label>
        <select 
          value={selectedAirport} 
          onChange={(e) => setSelectedAirport(e.target.value)} 
          className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
        >
          {airports.map(airport => (
            <option key={airport.code} value={airport.code}>
              {airport.code} - {airport.name}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">
          Precipitation: <span className="text-blue-600">{weatherParams.precipitation}mm</span>
        </label>
        <input 
          type="range" 
          min="0" 
          max="50" 
          value={weatherParams.precipitation} 
          onChange={(e) => setWeatherParams(prev => ({ ...prev, precipitation: parseInt(e.target.value) }))} 
          className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">
          Wind Speed: <span className="text-blue-600">{weatherParams.wind_speed} km/h</span>
        </label>
        <input 
          type="range" 
          min="0" 
          max="80" 
          value={weatherParams.wind_speed} 
          onChange={(e) => setWeatherParams(prev => ({ ...prev, wind_speed: parseInt(e.target.value) }))} 
          className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">
          Snow Depth: <span className="text-blue-600">{weatherParams.snow_depth}mm</span>
        </label>
        <input 
          type="range" 
          min="0" 
          max="30" 
          value={weatherParams.snow_depth} 
          onChange={(e) => setWeatherParams(prev => ({ ...prev, snow_depth: parseInt(e.target.value) }))} 
          className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
        />
      </div>
    </motion.div>
  );

  const renderFleetControls = () => (
    <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">
          Aircraft to Ground: <span className="text-red-600">{fleetParams.grounding_percent}%</span>
        </label>
        <input 
          type="range" 
          min="5" 
          max="40" 
          value={fleetParams.grounding_percent} 
          onChange={(e) => setFleetParams(prev => ({ ...prev, grounding_percent: parseInt(e.target.value) }))} 
          className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">Grounding Criteria</label>
        <select 
          value={fleetParams.criteria} 
          onChange={(e) => setFleetParams(prev => ({ ...prev, criteria: e.target.value }))} 
          className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
        >
          <option value="oldest_first">Oldest Aircraft First</option>
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">Optimization Goal</label>
        <select 
          value={fleetParams.optimization_goal} 
          onChange={(e) => setFleetParams(prev => ({ ...prev, optimization_goal: e.target.value }))} 
          className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
        >
          <option value="minimize_pax_impact">Minimize Passenger Impact</option>
          <option value="max_revenue">Maximize Revenue</option>
          <option value="minimize_cost">Minimize Operational Cost</option>
        </select>
      </div>
    </motion.div>
  );

  const renderScheduleControls = () => (
    <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-3">Origin</label>
          <select 
            value={scheduleParams.origin_airport} 
            onChange={(e) => setScheduleParams(prev => ({ ...prev, origin_airport: e.target.value }))} 
            className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
          >
            {airports.map(airport => (
              <option key={airport.code} value={airport.code}>{airport.code}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-3">Destination</label>
          <select 
            value={scheduleParams.destination_airport} 
            onChange={(e) => setScheduleParams(prev => ({ ...prev, destination_airport: e.target.value }))} 
            className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
          >
            {airports.filter(a => a.code !== scheduleParams.origin_airport).map(airport => (
              <option key={airport.code} value={airport.code}>{airport.code}</option>
            ))}
          </select>
        </div>
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-3">
          Time Shift: <span className="text-blue-600">{scheduleParams.time_shift > 0 ? '+' : ''}{scheduleParams.time_shift}</span>
        </label>
        <input 
          type="range" 
          min="-2" 
          max="2" 
          value={scheduleParams.time_shift} 
          onChange={(e) => setScheduleParams(prev => ({ ...prev, time_shift: parseInt(e.target.value) }))} 
          className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
        />
      </div>
    </motion.div>
  );

  return (
    <div className={`min-h-screen bg-linear-to-br from-slate-50 to-slate-100 p-6 ${isFullScreen ? 'fixed inset-0 z-50' : ''}`}>
      <motion.div 
        initial={{ opacity: 0, y: 20 }} 
        animate={{ opacity: 1, y: 0 }} 
        className={`${isFullScreen ? 'h-full' : 'max-w-7xl mx-auto space-y-6'}`}
      >
        {/* Header */}
        {!isFullScreen && (
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Airline Operations Simulator</h1>
              <p className="text-slate-600 mt-1 text-sm">
                Real-time scenario analysis • 6.8M flight records
              </p>
            </div>
            {lastUpdated && (
              <div className="text-right">
                <div className="text-xs text-slate-500">
                  Last run: {lastUpdated.toLocaleTimeString()}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Simulation Controls */}
        {!isFullScreen && (
          <motion.div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="md:col-span-1">
                <label className="block text-sm font-medium text-slate-700 mb-3">Simulation Type</label>
                <select 
                  value={simulationType} 
                  onChange={(e) => { 
                    setSimulationType(e.target.value); 
                    setResults(null); 
                  }} 
                  className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-slate-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200"
                >
                  <option value="weather">Weather Disruption</option>
                  <option value="fleet">Fleet Reallocation</option>
                  <option value="schedule">Schedule Optimization</option>
                </select>
              </div>

              <div className="md:col-span-2">
                <AnimatePresence mode="wait">
                  {simulationType === 'weather' && renderWeatherControls()}
                  {simulationType === 'fleet' && renderFleetControls()}
                  {simulationType === 'schedule' && renderScheduleControls()}
                </AnimatePresence>
              </div>

              <div className="md:col-span-1 flex items-end">
                <button 
                  onClick={handleSimulationRun} 
                  disabled={isRunning}
                  className="w-full bg-blue-500 hover:bg-blue-600 disabled:bg-slate-400 text-white rounded-xl py-3 px-6 font-medium transition-all duration-200 flex items-center justify-center gap-2 text-sm shadow-sm hover:shadow-md disabled:shadow-none"
                >
                  {isRunning ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      Running...
                    </>
                  ) : (
                    <>
                      <Zap className="w-4 h-4" />
                      Run Simulation
                    </>
                  )}
                </button>
              </div>
            </div>
          </motion.div>
        )}

        {/* Results Area */}
        {results ? (
          <div className={`grid grid-cols-1 xl:grid-cols-4 gap-6 ${isFullScreen ? 'h-full' : ''}`}>
            {/* Map */}
            <div className={`${isFullScreen ? 'col-span-4' : 'xl:col-span-3'}`}>
                <motion.div 
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60 h-full flex flex-col"
                >
                    <div className="flex items-center justify-between mb-6">
                    <h3 className="text-xl font-semibold text-slate-900">Network Impact</h3>
                    <button
                        onClick={() => setIsFullScreen(!isFullScreen)}
                        className="flex items-center gap-2 p-2 bg-slate-100 hover:bg-slate-200 rounded-xl transition-colors duration-200"
                    >
                        {isFullScreen ? (
                        <Minimize2 className="w-4 h-4 text-slate-700" />
                        ) : (
                        <Maximize2 className="w-4 h-4 text-slate-700" />
                        )}
                    </button>
                    </div>
                    
                    <div 
                    ref={mapContainerRef}
                    className="flex-1 rounded-xl overflow-hidden border border-slate-200/80 bg-slate-50/50 relative" 
                    >
                    <DeckGL
                        key={`deckgl-${isFullScreen}`}
                        viewState={viewState}
                        onViewStateChange={({ viewState }) => setViewState(viewState)}
                        controller={true}
                        layers={mapLayers}
                        parameters={{
                        depthTest: false,
                        blend: true,
                        blendEquation: 1,
                        blendFunc: [770, 771, 1, 771]
                        }}
                    >
                        <Map 
                        key={`map-${isFullScreen}`}
                        mapStyle={MAP_STYLE}
                        reuseMaps={false}
                        onLoad={() => setMapLoaded(true)}
                        />
                    </DeckGL>
                    
                    {/* Tooltip */}
                    <div className="absolute top-4 left-4 pointer-events-none">
                        <AnimatePresence>
                        {hoverInfo && hoverInfo.object && (
                            <MapTooltip info={hoverInfo} />
                        )}
                        </AnimatePresence>
                    </div>
                    </div>
                </motion.div>
                </div>

            {/* Impact Summary */}
            {!isFullScreen && (
              <div className="xl:col-span-1">
                <motion.div 
                  initial={{ opacity: 0, x: 20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60 h-full"
                >
                  <h3 className="text-xl font-semibold text-slate-900 mb-6">Impact Summary</h3>
                  <AnimatePresence mode="wait">
                    {simulationType === 'weather' && renderWeatherResults()}
                    {simulationType === 'fleet' && renderFleetResults()}
                    {simulationType === 'schedule' && renderScheduleResults()}
                  </AnimatePresence>
                </motion.div>
              </div>
            )}
          </div>
        ) : (
          /* Empty State */
          !isFullScreen && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="bg-white rounded-2xl p-12 shadow-sm border border-slate-200/60 flex items-center justify-center"
            >
              <div className="text-center text-slate-400">
                <BarChart3 className="w-16 h-16 mx-auto mb-4" />
                <p className="font-semibold text-lg mb-2">Ready for Analysis</p>
                <p className="text-sm">Configure parameters and run simulation</p>
              </div>
            </motion.div>
          )
        )}
      </motion.div>
    </div>
  );
};

export default SimulationDashboard;