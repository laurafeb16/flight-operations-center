import React from 'react';
import { motion } from 'framer-motion';
import { Cloud, Wind, Snowflake } from 'lucide-react';

const WeatherControls = ({ params, onChange }) => {
  const controls = [
    {
      icon: Cloud,
      label: 'Precipitation',
      unit: 'mm',
      key: 'precipitation',
      min: 0,
      max: 50,
      step: 0.1
    },
    {
      icon: Wind,
      label: 'Wind Speed',
      unit: 'km/h',
      key: 'wind_speed',
      min: 0,
      max: 100,
      step: 1
    },
    {
      icon: Snowflake,
      label: 'Snow Depth',
      unit: 'mm',
      key: 'snow_depth',
      min: 0,
      max: 200,
      step: 1
    }
  ];

  const handleChange = (key, value) => {
    onChange(prev => ({
      ...prev,
      [key]: parseFloat(value)
    }));
  };

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-slate-900 mb-4">
          Weather Parameters
        </h3>
        
        <div className="space-y-4">
          {controls.map((control, index) => (
            <motion.div
              key={control.key}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.1 }}
              className="bg-white rounded-xl p-4 shadow-sm border border-slate-200"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center space-x-2">
                  <div className="p-2 bg-blue-50 rounded-lg">
                    <control.icon className="w-4 h-4 text-blue-500" />
                  </div>
                  <span className="font-medium text-slate-700">{control.label}</span>
                </div>
                <span className="text-lg font-bold text-slate-900">
                  {params[control.key]} {control.unit}
                </span>
              </div>

              <input
                type="range"
                min={control.min}
                max={control.max}
                step={control.step}
                value={params[control.key]}
                onChange={(e) => handleChange(control.key, e.target.value)}
                className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer slider"
              />
              
              <div className="flex justify-between text-xs text-slate-500 mt-2">
                <span>{control.min} {control.unit}</span>
                <span>{control.max} {control.unit}</span>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default WeatherControls;