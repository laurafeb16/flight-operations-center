import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import DeckGL from '@deck.gl/react';
import { Map } from 'react-map-gl/maplibre';
import { ArcLayer, ScatterplotLayer } from '@deck.gl/layers';

const WeatherMap = ({ simulationData, selectedAirport }) => {
  const mapRef = useRef();

  // Remove the MAPBOX_STYLES import and define MapLibre styles directly
  const MAP_STYLES = {
    light: 'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json', // Free CartoDB style
    dark: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
    satellite: 'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json'
  };

  const getAirportData = () => {
    if (!simulationData || !selectedAirport) return [];
    
    return [{
      airport_code: selectedAirport,
      latitude: simulationData.airport_lat || 40.7128,
      longitude: simulationData.airport_lng || -74.0060,
      impact: simulationData.impact_summary?.avg_delay_increase || 0
    }];
  };

  const getRouteLayers = () => {
    if (!simulationData?.affected_routes) return [];
    
    const arcs = simulationData.affected_routes.map(route => ({
      source: [simulationData.airport_lng || -74.0060, simulationData.airport_lat || 40.7128],
      target: [route.dest_lng || -118.2437, route.dest_lat || 34.0522],
      value: route.projected_delay || 0
    }));

    return [
      new ArcLayer({
        id: 'arc-layer',
        data: arcs,
        getSourcePosition: d => d.source,
        getTargetPosition: d => d.target,
        getSourceColor: [0, 100, 255, 180],
        getTargetColor: [255, 100, 0, 180],
        getWidth: d => Math.max(1, (d.value / 60) * 8),
        widthScale: 1,
        widthMinPixels: 1,
        widthMaxPixels: 10
      })
    ];
  };

  const getAirportLayer = () => {
    const airportData = getAirportData();
    
    return new ScatterplotLayer({
      id: 'airport-layer',
      data: airportData,
      getPosition: d => [d.longitude, d.latitude],
      getRadius: d => Math.max(20, (d.impact || 0) * 2 + 20),
      getFillColor: d => {
        const impact = d.impact || 0;
        if (impact > 30) return [255, 50, 50, 200];
        if (impact > 15) return [255, 150, 50, 200];
        return [50, 150, 255, 200];
      },
      radiusMinPixels: 10,
      radiusMaxPixels: 60,
      stroked: true,
      getLineColor: [255, 255, 255, 200],
      lineWidthMinPixels: 2
    });
  };

  const layers = [...getRouteLayers(), getAirportLayer()];

  return (
    <div className="relative h-[600px] w-full">
      <DeckGL
        initialViewState={{
          longitude: -98.5833,
          latitude: 39.8333,
          zoom: 3,
          pitch: 0,
          bearing: 0
        }}
        controller={true}
        layers={layers}
      >
        <Map
          ref={mapRef}
          mapStyle={MAP_STYLES.light}
          // Remove the mapboxAccessToken prop entirely
        />
      </DeckGL>
      
      {/* Map Legend */}
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        className="absolute top-4 right-4 bg-white/90 backdrop-blur-sm rounded-xl p-4 shadow-lg border border-slate-200"
      >
        <h4 className="font-semibold text-slate-900 mb-3">Impact Severity</h4>
        <div className="space-y-2">
          <div className="flex items-center space-x-2">
            <div className="w-4 h-4 rounded-full bg-[#3296ff]" />
            <span className="text-sm text-slate-700">Low (&lt;15min)</span>
          </div>
          <div className="flex items-center space-x-2">
            <div className="w-4 h-4 rounded-full bg-[#ff9632]" />
            <span className="text-sm text-slate-700">Medium (15-30min)</span>
          </div>
          <div className="flex items-center space-x-2">
            <div className="w-4 h-4 rounded-full bg-[#ff3232]" />
            <span className="text-sm text-slate-700">High (&gt;30min)</span>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default WeatherMap;