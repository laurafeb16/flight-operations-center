import React, { useState, useMemo, useCallback } from 'react';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer, ArcLayer } from '@deck.gl/layers';
import { Map } from 'react-map-gl/maplibre';
import { motion, AnimatePresence } from 'framer-motion';
import { MapPin, Plane, Navigation, Zap, Maximize2, Minimize2 } from 'lucide-react';
import { formatNumber } from '../utils/formatters';

// Apple-inspired design choices
const MAP_STYLE = 'https://tiles.stadiamaps.com/styles/alidade_smooth_dark.json';

const COLOR_PALETTE = {
  lowDelay: [52, 199, 89],     // Apple Green
  mediumDelay: [255, 159, 10], // Apple Orange
  highDelay: [255, 69, 58],    // Apple Red
  criticalDelay: [175, 82, 222], // Apple Purple
  selected: [0, 122, 255],     // Apple Blue
  background: [242, 242, 247], // System Gray 6
  textPrimary: [28, 28, 30],   // Label Color
  textSecondary: [142, 142, 147] // Secondary Label
};

const NetworkMap = ({ airports, routes, selectedAirport, onAirportSelect }) => {
  const [hoveredAirport, setHoveredAirport] = useState(null);
  const [hoveredRoute, setHoveredRoute] = useState(null);
  const [mapLoaded, setMapLoaded] = useState(false);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const [viewState, setViewState] = useState({
    longitude: -98.5795,
    latitude: 39.8283,
    zoom: 2.7, 
    pitch: 0,
    bearing: 0
  });

  // Toggle full screen mode
  const toggleFullScreen = useCallback(() => {
    setIsFullScreen(!isFullScreen);
  }, [isFullScreen]);

  // Handle ESC key to exit full screen
  React.useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && isFullScreen) {
        setIsFullScreen(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isFullScreen]);

  // Smart route filtering with Apple's "progressive disclosure" philosophy
  const filteredRoutes = useMemo(() => {
    if (!routes.length) return [];
    
    // Just take the first routes without any filtering
    const simpleRoutes = routes.slice(0, 50);
    console.log('Simple routes for testing:', simpleRoutes.length, simpleRoutes[0]);
    
    return simpleRoutes;
  }, [routes]);

  // Airport layer with refined Apple styling
  const airportLayer = useMemo(() => {
    if (!airports.length) return null;

    return new ScatterplotLayer({
      id: 'airports',
      data: airports,
      getPosition: d => [d.longitude, d.latitude],
      getRadius: d => {
        const baseSize = Math.max(5, Math.sqrt(d.total_flights) * 0.35);
        const zoom = viewState.zoom || 4;
        return zoom < 4.5 ? baseSize * 0.9 : baseSize;
      },
      getFillColor: d => {
        const delay = d.avg_arr_delay_min || 0;
        if (delay < 15) return COLOR_PALETTE.lowDelay;
        if (delay < 30) return COLOR_PALETTE.mediumDelay;
        if (delay < 45) return COLOR_PALETTE.highDelay;
        return COLOR_PALETTE.criticalDelay;
      },
      getLineColor: d => 
        selectedAirport?.airport_code === d.airport_code 
          ? COLOR_PALETTE.selected 
          : [255, 255, 255],
      getLineWidth: d => 
        selectedAirport?.airport_code === d.airport_code ? 4 : 2,
      radiusMinPixels: 5,
      radiusMaxPixels: 32,
      pickable: true,
      autoHighlight: false,
      highlightColor: [255, 255, 255, 80], // More subtle highlight
      onClick: ({ object }) => object && onAirportSelect(object),
      onHover: ({ object }) => setHoveredAirport(object || null),
      updateTriggers: {
        getFillColor: [selectedAirport],
        getLineColor: [selectedAirport],
        getRadius: [viewState.zoom]
      }
    });
  }, [airports, selectedAirport, onAirportSelect, viewState.zoom]);

  // Route layer with subtle Apple aesthetics
  const routeLayer = useMemo(() => {
  if (!filteredRoutes.length || !airports.length) return null;

  const routeData = filteredRoutes.map(route => {
    const origin = airports.find(a => a.airport_code === route.origin_airport);
    const destination = airports.find(a => a.airport_code === route.destination_airport);
    
    if (!origin || !destination) return null;

    return {
      ...route,
      sourcePosition: [origin.longitude, origin.latitude],
      targetPosition: [destination.longitude, destination.latitude]
    };
  }).filter(Boolean);

  return new ArcLayer({
    id: 'routes',
    data: routeData,
    getSourcePosition: d => d.sourcePosition,
    getTargetPosition: d => d.targetPosition,
    getSourceColor: d => {
      const delay = d.avg_arr_delay_min || 0;
      if (delay < 15) return [...COLOR_PALETTE.lowDelay, 220];     // Much more opaque
      if (delay < 30) return [...COLOR_PALETTE.mediumDelay, 220];
      if (delay < 45) return [...COLOR_PALETTE.highDelay, 220];
      return [...COLOR_PALETTE.criticalDelay, 220];
    },
    getTargetColor: d => {
      const delay = d.avg_arr_delay_min || 0;
      if (delay < 15) return [...COLOR_PALETTE.lowDelay, 220];
      if (delay < 30) return [...COLOR_PALETTE.mediumDelay, 220];
      if (delay < 45) return [...COLOR_PALETTE.highDelay, 220];
      return [...COLOR_PALETTE.criticalDelay, 220];
    },
    getWidth: d => {
      const baseWidth = Math.max(3, Math.log(d.total_flights) * 4); // Much thicker
      const zoom = viewState.zoom || 4;
      return zoom < 4.5 ? baseWidth * 0.9 : baseWidth;
    },
    widthMinPixels: 3,    // Much thicker minimum
    widthMaxPixels: 15,   // Much thicker maximum
    pickable: true,
    autoHighlight: false,
    onHover: ({ object }) => setHoveredRoute(object || null),
    updateTriggers: {
      getWidth: [viewState.zoom]
    }
  });
}, [filteredRoutes, airports, viewState.zoom]);

  const layers = [routeLayer, airportLayer].filter(Boolean);

  // Apple-style tooltips with more refined design
  const AirportTooltip = ({ airport }) => (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, y: 5 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95, y: 5 }}
      transition={{ type: "spring", damping: 25 }}
      className="bg-white/95 backdrop-blur-sm rounded-2xl shadow-lg p-4 border border-slate-200/60 max-w-xs"
    >
      <div className="flex items-center gap-3 mb-3">
        <div className="p-2 bg-slate-100 rounded-xl">
          <MapPin className="w-4 h-4 text-slate-700" />
        </div>
        <div>
          <p className="font-semibold text-slate-900">{airport.airport_code}</p>
          <p className="text-sm text-slate-600">{airport.airport_name}</p>
        </div>
      </div>
      
      <div className="space-y-2.5">
        <div className="flex justify-between items-center">
          <span className="text-sm text-slate-500">Location</span>
          <span className="text-sm font-medium text-slate-900">
            {airport.city}, {airport.state}
          </span>
        </div>
        
        <div className="flex justify-between items-center">
          <span className="text-sm text-slate-500">Total Flights</span>
          <span className="text-sm font-medium text-slate-900">
            {formatNumber(airport.total_flights)}
          </span>
        </div>
        
        <div className="flex justify-between items-center">
          <span className="text-sm text-slate-500">Avg Delay</span>
          <span className="text-sm font-medium text-red-500">
            {airport.avg_arr_delay_min?.toFixed(1)} min
          </span>
        </div>
        
        <div className="flex justify-between items-center">
          <span className="text-sm text-slate-500">On-Time</span>
          <span className="text-sm font-medium text-green-500">
            {airport.pct_on_time_arrivals?.toFixed(1)}%
          </span>
        </div>
      </div>
    </motion.div>
  );

  const RouteTooltip = ({ route }) => (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, y: 5 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95, y: 5 }}
      transition={{ type: "spring", damping: 25 }}
      className="bg-white/95 backdrop-blur-sm rounded-2xl shadow-lg p-4 border border-slate-200/60 max-w-sm"
    >
      <div className="flex items-center gap-3 mb-3">
        <div className="p-2 bg-slate-100 rounded-xl">
          <Navigation className="w-4 h-4 text-slate-700" />
        </div>
        <div>
          <p className="font-semibold text-slate-900">
            {route.origin_airport} → {route.destination_airport}
          </p>
          <p className="text-sm text-slate-600">{route.distance_miles} mi</p>
        </div>
      </div>
      
      <div className="space-y-2.5">
        <div className="flex justify-between items-center gap-8">
          <span className="text-sm text-slate-500">Flights</span>
          <span className="text-sm font-medium text-slate-900">
            {formatNumber(route.total_flights)}
          </span>
        </div>
        
        <div className="flex justify-between items-center gap-8">
          <span className="text-sm text-slate-500">Avg Delay</span>
          <span className="text-sm font-medium text-red-500">
            {route.avg_arr_delay_min?.toFixed(1)} min
          </span>
        </div>
        
        <div className="flex justify-between items-center gap-8">
          <span className="text-sm text-slate-500">On-Time</span>
          <span className="text-sm font-medium text-green-500">
            {route.on_time_percentage?.toFixed(1)}%
          </span>
        </div>
        
        <div className="flex justify-between items-center gap-8">
          <span className="text-sm text-slate-500">Weather Impact</span>
          <span className="text-sm font-medium text-orange-500">
            {route.weather_delay_contribution?.toFixed(1)}%
          </span>
        </div>
      </div>
    </motion.div>
  );

  const handleMapLoad = () => setMapLoaded(true);

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className={`bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60 flex flex-col ${
        isFullScreen 
          ? 'fixed inset-0 z-50 rounded-none p-4' 
          : 'relative'
      }`}
      style={{ 
        height: isFullScreen ? '100vh' : '720px' 
      }}
    >
      {/* Refined header with Apple typography */}
      <div className="flex items-center justify-between mb-6 shrink-0">
        <div>
          <h3 className="text-xl font-semibold text-slate-900">Network Analysis</h3>
          <p className="text-sm text-slate-500 mt-1">US flight network performance</p>
        </div>
        <div className="flex items-center gap-3 text-sm">
          <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-100 rounded-lg">
            <div className="w-2 h-2 bg-green-500 rounded-full"></div>
            <span className="text-slate-700">On Time</span>
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-100 rounded-lg">
            <div className="w-2 h-2 bg-purple-500 rounded-full"></div>
            <span className="text-slate-700">Delayed</span>
          </div>
          
          {/* Full Screen Button */}
          <button
            onClick={toggleFullScreen}
            className="flex items-center gap-2 p-2 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors duration-200"
            title={isFullScreen ? 'Exit Full Screen (ESC)' : 'Enter Full Screen'}
          >
            {isFullScreen ? (
              <Minimize2 className="w-4 h-4 text-slate-700" />
            ) : (
              <Maximize2 className="w-4 h-4 text-slate-700" />
            )}
            {/* Remove this span to hide the text */}
          </button>
        </div>
      </div>

      {/* Map container with subtle borders */}
      <div className="flex-1 min-h-0 rounded-xl overflow-hidden border border-slate-200/80 bg-slate-50/50 relative">
        <DeckGL
          viewState={viewState}
          onViewStateChange={({ viewState }) => setViewState(viewState)}
          controller={true}
          layers={layers}
          parameters={{
            depthTest: false,
          }}
          getTooltip={null} // Rely on custom tooltips for better design
        >
          <Map
            mapStyle={MAP_STYLE}
            attributionControl={true}
            onLoad={handleMapLoad}
          />
        </DeckGL>

        {/* Tooltip overlays */}
        <div className="absolute top-4 left-4 pointer-events-none">
          <AnimatePresence>
            {hoveredAirport && (
              <AirportTooltip airport={hoveredAirport} />
            )}
          </AnimatePresence>
        </div>

        <div className="absolute top-4 right-4 pointer-events-none">
          <AnimatePresence>
            {hoveredRoute && !hoveredAirport && (
              <RouteTooltip route={hoveredRoute} />
            )}
          </AnimatePresence>
        </div>

        {/* Subtle zoom indicator */}
        {viewState.zoom && (
          <div className="absolute bottom-4 left-4 bg-white/80 backdrop-blur-sm rounded-lg px-3 py-1.5 text-sm text-slate-600 border border-slate-200/60">
            Zoom: {viewState.zoom.toFixed(1)}
          </div>
        )}
      </div>

      {/* Refined legend - Hidden in full screen mode */}
      {!isFullScreen && (
        <div className="mt-4 p-4 bg-slate-50/80 rounded-xl border border-slate-200/60 shrink-0">
          <div className="grid grid-cols-3 gap-4 text-sm">
            <div className="text-center">
              <div className="w-3 h-3 bg-slate-600 rounded-full mx-auto mb-2"></div>
              <p className="font-medium text-slate-700">Airport Size</p>
              <p className="text-slate-500 text-xs">Flight volume</p>
            </div>
            <div className="text-center">
              <div className="w-4 h-0.5 bg-purple-500 mx-auto mb-2"></div>
              <p className="font-medium text-slate-700">Route Width</p>
              <p className="text-slate-500 text-xs">Flight volume</p>
            </div>
            <div className="text-center">
              <div className="flex gap-1 justify-center mb-2">
                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                <div className="w-2 h-2 bg-purple-500 rounded-full"></div>
              </div>
              <p className="font-medium text-slate-700">Colors</p>
              <p className="text-slate-500 text-xs">Delay severity</p>
            </div>
          </div>
        </div>
      )}
    </motion.div>
  );
};

export default NetworkMap;