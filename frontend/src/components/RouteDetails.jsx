import React from 'react';
import { motion } from 'framer-motion';
import { Plane, Clock, Users, TrendingUp } from 'lucide-react';

const RouteDetails = ({ simulationData }) => {
  if (!simulationData?.affected_routes) {
    return (
      <div className="text-center py-12 text-slate-500">
        <Plane className="w-12 h-12 mx-auto mb-4 text-slate-300" />
        <p>No route data available. Run a simulation to see affected routes.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h3 className="text-xl font-semibold text-slate-900 mb-6">
        Affected Routes ({simulationData.affected_routes.length})
      </h3>
      
      <div className="space-y-3">
        {simulationData.affected_routes.map((route, index) => (
          <motion.div
            key={route.route_id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
            className="bg-slate-50 rounded-xl p-4 border border-slate-200 hover:border-blue-300 transition-colors"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-4">
                <div className="flex items-center space-x-2">
                  <div className="w-8 h-8 bg-white rounded-lg flex items-center justify-center border border-slate-200">
                    <Plane className="w-4 h-4 text-slate-600" />
                  </div>
                  <div>
                    <p className="font-semibold text-slate-900">
                      {route.origin_airport} → {route.destination_airport}
                    </p>
                    <p className="text-sm text-slate-600">
                      {route.total_flights} flights • {route.avg_flights_per_day || 'N/A'} daily
                    </p>
                  </div>
                </div>
              </div>

              <div className="flex items-center space-x-6">
                <div className="text-center">
                  <div className="flex items-center space-x-1 text-sm text-slate-600">
                    <Clock className="w-4 h-4" />
                    <span>Current Delay</span>
                  </div>
                  <p className="font-semibold text-slate-900">
                    {route.current_avg_delay || 0}min
                  </p>
                </div>

                <div className="text-center">
                  <div className="flex items-center space-x-1 text-sm text-slate-600">
                    <TrendingUp className="w-4 h-4" />
                    <span>Projected</span>
                  </div>
                  <p className="font-semibold text-red-500">
                    +{route.projected_delay || 0}min
                  </p>
                </div>

                <div className="text-center">
                  <div className="flex items-center space-x-1 text-sm text-slate-600">
                    <Users className="w-4 h-4" />
                    <span>Passengers</span>
                  </div>
                  <p className="font-semibold text-slate-900">
                    {route.estimated_passengers_per_flight || 150}
                  </p>
                </div>
              </div>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
};

export default RouteDetails;