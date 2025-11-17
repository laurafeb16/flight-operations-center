import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import WeatherMap from './WeatherMap';
import ImpactSummary from './ImpactSummary';
import AirportSelector from './AirportSelector';
import WeatherControls from './WeatherControls';
import RouteDetails from './RouteDetails';
import { Play, Map, BarChart3, AlertTriangle } from 'lucide-react';

const WeatherSimulationDashboard = () => {
  const [simulationData, setSimulationData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedAirport, setSelectedAirport] = useState(null);
  const [weatherParams, setWeatherParams] = useState({
    precipitation: 0,
    wind_speed: 0,
    snow_depth: 0
  });
  const [activeView, setActiveView] = useState('map');

  const runSimulation = async () => {
    if (!selectedAirport) return;
    
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/simulations/weather', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          airport_code: selectedAirport,
          ...weatherParams
        })
      });
      
      const data = await response.json();
      setSimulationData(data);
    } catch (error) {
      console.error('Simulation error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <motion.header
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white border-b border-slate-200 px-6 py-4"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-linear-to-br from-blue-500 to-cyan-400 rounded-lg flex items-center justify-center">
              <Map className="w-4 h-4 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-semibold text-slate-900">
                Weather Impact Simulator
              </h1>
              <p className="text-slate-600 text-sm">
                Real-time disruption analysis and forecasting
              </p>
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={runSimulation}
              disabled={!selectedAirport || isLoading}
              className="flex items-center space-x-2 bg-linear-to-r from-blue-500 to-cyan-500 text-white px-6 py-2.5 rounded-xl font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Play className="w-4 h-4" />
              <span>{isLoading ? 'Running...' : 'Run Simulation'}</span>
            </motion.button>
          </div>
        </div>
      </motion.header>

      <div className="max-w-7xl mx-auto p-6">
        {/* Controls Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8"
        >
          <div className="lg:col-span-1 space-y-6">
            <AirportSelector
              selectedAirport={selectedAirport}
              onSelect={setSelectedAirport}
            />
            
            <WeatherControls
              params={weatherParams}
              onChange={setWeatherParams}
            />
          </div>

          {/* Impact Preview */}
          <div className="lg:col-span-2">
            <AnimatePresence>
              {simulationData ? (
                <ImpactSummary data={simulationData} />
              ) : (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="bg-white rounded-2xl p-8 shadow-card border border-slate-200 h-full flex items-center justify-center"
                >
                  <div className="text-center text-slate-500">
                    <BarChart3 className="w-12 h-12 mx-auto mb-4 text-slate-300" />
                    <p className="text-lg font-medium">Run simulation to see impact</p>
                    <p className="text-sm">Select an airport and adjust weather parameters</p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>

        {/* View Toggle */}
        <div className="flex justify-center mb-6">
          <div className="bg-white rounded-xl p-1 shadow-sm border border-slate-200">
            <div className="flex space-x-1">
              {['map', 'details'].map((view) => (
                <button
                  key={view}
                  onClick={() => setActiveView(view)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                    activeView === view
                      ? 'bg-blue-500 text-white shadow-sm'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {view === 'map' ? 'Map View' : 'Route Details'}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Main Visualization */}
        <motion.div
          key={activeView}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-white rounded-2xl shadow-card border border-slate-200 overflow-hidden"
        >
          <AnimatePresence mode="wait">
            {activeView === 'map' ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <WeatherMap 
                  simulationData={simulationData}
                  selectedAirport={selectedAirport}
                />
              </motion.div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="p-6"
              >
                <RouteDetails simulationData={simulationData} />
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </div>
  );
};

export default WeatherSimulationDashboard;