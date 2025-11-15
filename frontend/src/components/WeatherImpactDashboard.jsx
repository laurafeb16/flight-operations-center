import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import WeatherCorrelationChart from './WeatherCorrelationChart';
import SeasonalPatternsHeatmap from './SeasonalPatternsHeatmap';
import WeatherSensitivityTable from './WeatherSensitivityTable';
import { CloudRain, Filter, X } from 'lucide-react';

const WeatherImpactDashboard = () => {
  const [correlationData, setCorrelationData] = useState([]);
  const [seasonalData, setSeasonalData] = useState([]);
  const [sensitivityData, setSensitivityData] = useState([]);
  const [airports, setAirports] = useState([]);
  const [regions, setRegions] = useState([]);
  const [selectedAirport, setSelectedAirport] = useState('');
  const [selectedRegion, setSelectedRegion] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedSensitivityAirport, setSelectedSensitivityAirport] = useState(null);

  useEffect(() => {
    fetchWeatherData();
  }, [selectedAirport, selectedRegion]);

  // Add this useEffect to fetch sensitivity data when selectedSensitivityAirport changes
  useEffect(() => {
    if (selectedSensitivityAirport !== null) {
      fetchSensitivityData();
    }
  }, [selectedSensitivityAirport]);

  const fetchWeatherData = async () => {
    try {
      setLoading(true);
      setError(null);
      const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

      const endpoints = [
        `${API_BASE}/api/v1/weather/correlation?weather_metric=prcp${selectedAirport ? `&airport_code=${selectedAirport}` : ''}`,
        `${API_BASE}/api/v1/weather/seasonal-patterns${selectedAirport ? `?airport_code=${selectedAirport}` : ''}${selectedRegion ? `${selectedAirport ? '&' : '?'}region=${selectedRegion}` : ''}`,
        `${API_BASE}/api/v1/weather/sensitivity?limit=20`,
        `${API_BASE}/api/v1/weather/airports`,
        `${API_BASE}/api/v1/weather/regions`
      ];

      const responses = await Promise.all(endpoints.map(url => fetch(url)));
      
      // Check for HTTP errors
      const errors = responses.filter(response => !response.ok);
      if (errors.length > 0) {
        throw new Error(`HTTP error! status: ${errors.map(r => `${r.status} (${r.url})`).join(', ')}`);
      }

      const [correlationRes, seasonalRes, sensitivityRes, airportsRes, regionsRes] = await Promise.all(
        responses.map(res => res.json())
      );

      // Check for API errors
      if (!correlationRes.success) console.error('Correlation API error:', correlationRes);
      if (!seasonalRes.success) console.error('Seasonal API error:', seasonalRes);
      if (!sensitivityRes.success) console.error('Sensitivity API error:', sensitivityRes);
      if (!airportsRes.success) console.error('Airports API error:', airportsRes);
      if (!regionsRes.success) console.error('Regions API error:', regionsRes);

      if (correlationRes.success) setCorrelationData(correlationRes.data || []);
      if (seasonalRes.success) setSeasonalData(seasonalRes.data || []);
      if (sensitivityRes.success) setSensitivityData(sensitivityRes.data || []);
      if (airportsRes.success) setAirports(airportsRes.data || []);
      if (regionsRes.success) setRegions(regionsRes.data || []);

    } catch (err) {
      console.error('Error fetching weather data:', err);
      setError(`Failed to load weather impact data: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // Add the fetchSensitivityData function
  const fetchSensitivityData = async () => {
    try {
      const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
      const url = selectedSensitivityAirport 
        ? `${API_BASE}/api/v1/weather/sensitivity?airport_code=${selectedSensitivityAirport}`
        : `${API_BASE}/api/v1/weather/sensitivity?limit=50`;
      
      const response = await fetch(url);
      const result = await response.json();
      
      if (result.success) {
        setSensitivityData(result.data);
      } else {
        console.error('Failed to fetch sensitivity data:', result.error);
      }
    } catch (err) {
      console.error('Error fetching sensitivity data:', err);
      setError('Failed to load sensitivity data');
    }
  };

  // Add this useEffect to debug the API responses
  useEffect(() => {
    console.log('Dashboard State:', {
      correlationData,
      seasonalData, 
      sensitivityData,
      airports,
      regions,
      selectedAirport,
      selectedRegion,
      selectedSensitivityAirport, // Add this to debug
      loading,
      error
    });
  }, [correlationData, seasonalData, sensitivityData, airports, regions, selectedAirport, selectedRegion, selectedSensitivityAirport, loading, error]);

  const clearFilters = () => {
    setSelectedAirport('');
    setSelectedRegion('');
    setSelectedSensitivityAirport(null); // Also clear sensitivity filter
  };

  if (loading) {
    return (
      <div className="min-h-[400px] flex items-center justify-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="text-center space-y-4"
        >
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
            className="w-12 h-12 border-3 border-primary-500 border-t-transparent rounded-full mx-auto"
          />
          <div className="space-y-2">
            <h3 className="font-semibold text-slate-900">Loading Weather Analysis</h3>
            <p className="text-slate-600 text-sm">Analyzing weather impact patterns...</p>
          </div>
        </motion.div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-[400px] flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="text-rose-500 text-5xl">⚠️</div>
          <h3 className="text-xl font-semibold text-slate-900">Weather Data Unavailable</h3>
          <p className="text-slate-600">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Header with Filters */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Weather Impact Analysis</h1>
          <p className="text-slate-600">Correlation between weather conditions and flight delays</p>
        </div>
        
        <div className="flex items-center gap-3">
          {/* Airport Filter */}
          <div className="relative">
            <select
              value={selectedAirport}
              onChange={(e) => setSelectedAirport(e.target.value)}
              className="pl-10 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent appearance-none bg-white"
            >
              <option value="">All Airports</option>
              {airports.map(airport => (
                <option key={airport.airport_code} value={airport.airport_code}>
                  {airport.airport_code} - {airport.airport_name}
                </option>
              ))}
            </select>
            <Filter className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
          </div>

          {/* Region Filter */}
          <div className="relative">
            <select
              value={selectedRegion}
              onChange={(e) => setSelectedRegion(e.target.value)}
              className="pl-10 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent appearance-none bg-white"
            >
              <option value="">All Regions</option>
              {regions.map(region => (
                <option key={region} value={region}>
                  {region}
                </option>
              ))}
            </select>
            <CloudRain className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
          </div>

          {/* Clear Filters */}
          {(selectedAirport || selectedRegion) && (
            <button
              onClick={clearFilters}
              className="flex items-center gap-2 px-3 py-2 text-slate-600 hover:text-slate-900 transition-colors"
            >
              <X className="w-4 h-4" />
              <span className="text-sm">Clear</span>
            </button>
          )}
        </div>
      </div>

      {/* Main Content Grid - Optimized Layout */}
      <div className="space-y-6">
        {/* First Row: Weather Correlation Chart - Full Width */}
        <div className="w-full">
          <WeatherCorrelationChart 
            selectedAirport={selectedAirport}
            selectedRegion={selectedRegion}
          />
        </div>

        {/* Second Row: Seasonal Patterns Heatmap - Full Width */}
        <div className="w-full">
          <SeasonalPatternsHeatmap 
            data={seasonalData}
            selectedAirport={selectedAirport}
          />
        </div>

        {/* Third Row: Weather Sensitivity Table - Full Width */}
        <div className="w-full">
          <WeatherSensitivityTable 
            data={sensitivityData}
            selectedSensitivityAirport={selectedSensitivityAirport}
            setSelectedSensitivityAirport={setSelectedSensitivityAirport}
          />
        </div>
      </div>

      {/* Data Summary */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm"
      >
        <div className="bg-slate-50 rounded-xl p-4 text-center">
          <div className="text-2xl font-bold text-slate-900">
            {new Set(correlationData.map(d => d.airport_code)).size}
          </div>
          <div className="text-slate-600">Airports Analyzed</div>
        </div>
        <div className="bg-slate-50 rounded-xl p-4 text-center">
          <div className="text-2xl font-bold text-slate-900">
            {new Set(seasonalData.map(d => d.weather_condition)).size}
          </div>
          <div className="text-slate-600">Weather Conditions</div>
        </div>
        <div className="bg-slate-50 rounded-xl p-4 text-center">
          <div className="text-2xl font-bold text-slate-900">
            {sensitivityData.length}
          </div>
          <div className="text-slate-600">Sensitivity Patterns</div>
        </div>
      </motion.div>
    </motion.div>
  );
};

export default WeatherImpactDashboard;