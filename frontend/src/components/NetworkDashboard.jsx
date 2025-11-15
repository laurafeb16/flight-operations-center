import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import NetworkMap from './NetworkMap';
import HubAnalysis from './HubAnalysis';
import RoutePerformance from './RoutePerformance';

const NetworkDashboard = () => {
  const [hubs, setHubs] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [airports, setAirports] = useState([]);
  const [selectedAirport, setSelectedAirport] = useState(null);
  const [selectedRoute, setSelectedRoute] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Fetch all network data on component mount
  useEffect(() => {
    const fetchNetworkData = async () => {
    try {
        setLoading(true);
        
        const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
        console.log('API Base URL:', API_BASE);
        
        const endpoints = [
        `${API_BASE}/api/v1/network/hubs?limit=10`,
        `${API_BASE}/api/v1/network/routes/top-delayed?limit=20`,
        `${API_BASE}/api/v1/network/airports`
        ];

        console.log('Fetching from endpoints:', endpoints);

        const responses = await Promise.all(endpoints.map(url => fetch(url)));
        
        // Debug each response
        responses.forEach((response, index) => {
        console.log(`Response ${index} status:`, response.status);
        console.log(`Response ${index} headers:`, Object.fromEntries(response.headers.entries()));
        console.log(`Response ${index} ok:`, response.ok);
        console.log(`Response ${index} url:`, endpoints[index]);
        });

        // Get response text first to see what we're getting
        const responseTexts = await Promise.all(
        responses.map(response => response.text())
        );

        responseTexts.forEach((text, index) => {
        console.log(`Response ${index} first 200 chars:`, text.substring(0, 200));
        console.log(`Response ${index} content type:`, responses[index].headers.get('content-type'));
        });

        // Check if any response is HTML (indicating an error page)
        const hasHtmlResponse = responseTexts.some(text => 
        text.trim().startsWith('<!DOCTYPE') || text.includes('<html')
        );

        if (hasHtmlResponse) {
        throw new Error('API returned HTML instead of JSON. Check CORS and API server.');
        }

        // Now parse as JSON
        const [hubsData, routesData, airportsData] = responseTexts.map(text => JSON.parse(text));

        if (hubsData.success) setHubs(hubsData.data);
        if (routesData.success) setRoutes(routesData.data);
        if (airportsData.success) setAirports(airportsData.data);

    } catch (err) {
        console.error('Error fetching network data:', err);
        setError(`API Error: ${err.message}. Check browser console for details.`);
    } finally {
        setLoading(false);
    }
    };

    fetchNetworkData();
  }, []);

  const handleHubSelect = (hub) => {
    setSelectedAirport(hub);
    setSelectedRoute(null);
  };

  const handleRouteSelect = (route) => {
    setSelectedRoute(route);
    setSelectedAirport(null);
  };

  const handleAirportSelect = (airport) => {
    setSelectedAirport(airport);
    setSelectedRoute(null);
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
            <h3 className="font-semibold text-slate-900">Loading Network Analysis</h3>
            <p className="text-slate-600 text-sm">Preparing network visualization...</p>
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
          <h3 className="text-xl font-semibold text-slate-900">Network Data Unavailable</h3>
          <p className="text-slate-600">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.5 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        
        
        {/* Selection Indicators */}
        <AnimatePresence>
          {(selectedAirport || selectedRoute) && (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="bg-primary-50 border border-primary-200 rounded-xl px-4 py-2"
            >
              <p className="text-sm font-medium text-primary-900">
                {selectedAirport 
                  ? `Selected: ${selectedAirport.airport_code}` 
                  : `Selected: ${selectedRoute?.origin_airport} → ${selectedRoute?.destination_airport}`
                }
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Main Content Grid */}
        <div className="space-y-6">
        {/* Map - Full width on its own row */}
        <div className="w-full">
            <NetworkMap
            airports={airports}
            routes={routes}
            selectedAirport={selectedAirport}
            onAirportSelect={handleAirportSelect}
            />
        </div>

        {/* Bottom Panels - Route Performance gets more space */}
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Hub Analysis - 2/5 width */}
        <div className="lg:col-span-2">
            <HubAnalysis
            hubs={hubs}
            selectedHub={selectedAirport}
            onHubSelect={handleHubSelect}
            />
        </div>

        {/* Route Performance - 3/5 width */}
        <div className="lg:col-span-3">
            <RoutePerformance
            routes={routes}
            selectedRoute={selectedRoute}
            onRouteSelect={handleRouteSelect}
            />
        </div>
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
          <div className="text-2xl font-bold text-slate-900">{airports.length}</div>
          <div className="text-slate-600">Airports</div>
        </div>
        <div className="bg-slate-50 rounded-xl p-4 text-center">
          <div className="text-2xl font-bold text-slate-900">{routes.length}</div>
          <div className="text-slate-600">Routes Analyzed</div>
        </div>
        <div className="bg-slate-50 rounded-xl p-4 text-center">
          <div className="text-2xl font-bold text-slate-900">{hubs.length}</div>
          <div className="text-slate-600">Major Hubs</div>
        </div>
      </motion.div>
    </motion.div>
  );
};

export default NetworkDashboard;