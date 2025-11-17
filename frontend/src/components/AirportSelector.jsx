import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, MapPin, Check, AlertCircle } from 'lucide-react';

const AirportSelector = ({ selectedAirport, onSelect }) => {
  const [airports, setAirports] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchAirports = async () => {
      try {
        setIsLoading(true);
        setError(null);
        const response = await fetch('/api/v1/weather/airports');
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success && data.data) {
          setAirports(data.data);
        } else {
          // If API structure is different, try to adapt
          setAirports(data.airports || data || []);
        }
      } catch (error) {
        console.error('Error fetching airports:', error);
        setError('Failed to load airports');
        // Fallback to sample data
        setAirports(getSampleAirports());
      } finally {
        setIsLoading(false);
      }
    };

    fetchAirports();
  }, []);

  // Sample airports as fallback
  const getSampleAirports = () => [
    {
      airport_code: 'JFK',
      airport_name: 'John F. Kennedy International Airport',
      city: 'New York',
      state: 'NY',
      latitude: 40.6413,
      longitude: -73.7781
    },
    {
      airport_code: 'LAX',
      airport_name: 'Los Angeles International Airport',
      city: 'Los Angeles',
      state: 'CA',
      latitude: 33.9416,
      longitude: -118.4085
    },
    {
      airport_code: 'ORD',
      airport_name: "O'Hare International Airport",
      city: 'Chicago',
      state: 'IL',
      latitude: 41.9742,
      longitude: -87.9073
    },
    {
      airport_code: 'DFW',
      airport_name: 'Dallas/Fort Worth International Airport',
      city: 'Dallas',
      state: 'TX',
      latitude: 32.8998,
      longitude: -97.0403
    },
    {
      airport_code: 'DEN',
      airport_name: 'Denver International Airport',
      city: 'Denver',
      state: 'CO',
      latitude: 39.8561,
      longitude: -104.6737
    }
  ];

  const filteredAirports = airports.filter(airport =>
    airport.airport_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    airport.airport_code?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    airport.city?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const selectedAirportData = airports.find(a => a.airport_code === selectedAirport);

  return (
    <div className="relative">
      <label className="block text-sm font-medium text-slate-700 mb-2">
        Select Airport
      </label>
      
      <div className="relative">
        <button
          onClick={() => setIsOpen(!isOpen)}
          className="w-full bg-white border border-slate-300 rounded-xl px-4 py-3 text-left focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          <div className="flex items-center justify-between">
            {selectedAirportData ? (
              <div className="flex items-center space-x-3">
                <MapPin className="w-4 h-4 text-slate-400" />
                <div className="text-left">
                  <p className="font-medium text-slate-900">
                    {selectedAirportData.airport_name}
                  </p>
                  <p className="text-sm text-slate-500">
                    {selectedAirportData.city}, {selectedAirportData.state} • {selectedAirportData.airport_code}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex items-center space-x-3">
                <Search className="w-4 h-4 text-slate-400" />
                <span className="text-slate-500">
                  {isLoading ? 'Loading airports...' : 'Search for an airport...'}
                </span>
              </div>
            )}
          </div>
        </button>

        <AnimatePresence>
          {isOpen && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 10 }}
              className="absolute z-10 w-full mt-1 bg-white rounded-xl shadow-2xl border border-slate-200 max-h-80 overflow-hidden"
            >
              <div className="p-3 border-b border-slate-200">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <input
                    type="text"
                    placeholder="Search airports..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 bg-slate-50 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    autoFocus
                  />
                </div>
              </div>

              <div className="overflow-y-auto max-h-60">
                {isLoading ? (
                  <div className="px-4 py-8 text-center text-slate-500">
                    Loading airports...
                  </div>
                ) : error ? (
                  <div className="px-4 py-8 text-center text-slate-500">
                    <AlertCircle className="w-8 h-8 mx-auto mb-2 text-slate-400" />
                    <p>{error}</p>
                    <p className="text-sm mt-1">Using sample data</p>
                  </div>
                ) : filteredAirports.length === 0 ? (
                  <div className="px-4 py-8 text-center text-slate-500">
                    No airports found
                  </div>
                ) : (
                  filteredAirports.map((airport) => (
                    <motion.button
                      key={airport.airport_code}
                      onClick={() => {
                        onSelect(airport.airport_code);
                        setIsOpen(false);
                        setSearchTerm('');
                      }}
                      className="w-full px-4 py-3 text-left hover:bg-slate-50 border-b border-slate-100 last:border-b-0 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-3">
                          <MapPin className="w-4 h-4 text-slate-400" />
                          <div className="text-left">
                            <p className="font-medium text-slate-900">
                              {airport.airport_name}
                            </p>
                            <p className="text-sm text-slate-500">
                              {airport.city}, {airport.state}
                            </p>
                          </div>
                        </div>
                        
                        <div className="flex items-center space-x-2">
                          <span className="text-xs font-mono bg-slate-100 text-slate-600 px-2 py-1 rounded">
                            {airport.airport_code}
                          </span>
                          {selectedAirport === airport.airport_code && (
                            <Check className="w-4 h-4 text-blue-500" />
                          )}
                        </div>
                      </div>
                    </motion.button>
                  ))
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
};

export default AirportSelector;