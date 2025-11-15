import React, { useState, useMemo, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { createPortal } from 'react-dom';
import { 
    ArrowUpDown, 
    AlertTriangle, 
    CloudRain, 
    Wind, 
    Snowflake, 
    Info,
    Search,
    X
} from 'lucide-react';

const metricExplanations = {
    airport_delay_multiplier: {
        title: "Delay Multiplier",
        description: "How much worse delays are compared to clear weather days. 2.0x means delays are twice as long as normal.",
        calculation: "Avg Delay During Condition / Avg Delay on Clear Days"
    },
    weather_impact_score: {
        title: "Weather Impact Score", 
        description: "Combined measure of weather severity and operational impact. Higher scores indicate more severe weather disruption.",
        calculation: "Weighted combination of precipitation, wind, and snow effects"
    },
    us_weather_risk_category: {
        title: "Risk Category",
        description: "Assessment of weather risk based on condition type and geographic vulnerability.",
        calculation: "Condition Severity + Regional Weather Patterns"
    }
};

const WeatherSensitivityTable = ({ 
    data, 
    viewType, 
    onAirportSelect, 
    selectedAirport,
    selectedSensitivityAirport,
    setSelectedSensitivityAirport
}) => {
    const [sortField, setSortField] = useState('weather_impact_score');
    const [sortDirection, setSortDirection] = useState('desc');
    const [showTooltip, setShowTooltip] = useState(null);
    const [triggerRect, setTriggerRect] = useState(null);

    const sortedData = useMemo(() => {
        if (!data) return [];
        
        return [...data].sort((a, b) => {
            let aVal = a[sortField];
            let bVal = b[sortField];
            
            if (aVal === undefined || aVal === null) aVal = sortField === 'weather_condition' ? '' : 0;
            if (bVal === undefined || bVal === null) bVal = sortField === 'weather_condition' ? '' : 0;
            
            if (sortField === 'weather_condition' || sortField === 'us_weather_risk_category' || sortField === 'airport_code') {
                if (sortDirection === 'desc') {
                    return bVal.toString().localeCompare(aVal.toString());
                }
                return aVal.toString().localeCompare(bVal.toString());
            }
            
            if (sortDirection === 'desc') {
                return (bVal || 0) - (aVal || 0);
            }
            return (aVal || 0) - (bVal || 0);
        });
    }, [data, sortField, sortDirection]);

    const handleSort = (field) => {
        if (sortField === field) {
            setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
        } else {
            setSortField(field);
            setSortDirection('desc');
        }
    };

    const handleRowClick = (airportCode) => {
        if (setSelectedSensitivityAirport) {
            setSelectedSensitivityAirport(airportCode);
        } else if (onAirportSelect) {
            onAirportSelect(airportCode);
        }
    };

    const handleClearFilter = () => {
        if (setSelectedSensitivityAirport) {
            setSelectedSensitivityAirport(null);
        } else if (onAirportSelect) {
            onAirportSelect(null);
        }
    };

    const SortIcon = ({ field }) => (
        <ArrowUpDown 
            className={`w-4 h-4 ${
                sortField === field ? 'text-blue-600' : 'text-slate-400'
            }`} 
        />
    );

    const getRiskColor = (risk) => {
        switch (risk) {
            case 'High Risk': return 'text-red-600 bg-red-50 border border-red-200';
            case 'Medium Risk': return 'text-orange-600 bg-orange-50 border border-orange-200';
            case 'Low Risk': return 'text-green-600 bg-green-50 border border-green-200';
            default: return 'text-slate-600 bg-slate-50 border border-slate-200';
        }
    };

    const getMultiplierColor = (multiplier) => {
        if (multiplier >= 3) return 'text-red-600 bg-red-50';
        if (multiplier >= 2) return 'text-orange-600 bg-orange-50';
        if (multiplier >= 1.5) return 'text-yellow-600 bg-yellow-50';
        return 'text-green-600 bg-green-50';
    };

    // Portal Tooltip Component
    const PortalTooltip = () => {
        if (!showTooltip || !triggerRect) return null;

        // Calculate position with viewport boundaries
        const viewportHeight = window.innerHeight;
        const viewportWidth = window.innerWidth;
        
        let top = triggerRect.bottom + 8;
        let left = triggerRect.left;
        
        // Adjust if tooltip would go off bottom of screen
        const tooltipHeight = 200;
        if (top + tooltipHeight > viewportHeight - 20) {
            top = triggerRect.top - tooltipHeight - 8;
        }
        
        // Adjust if tooltip would go off right of screen
        const tooltipWidth = 320;
        if (left + tooltipWidth > viewportWidth - 20) {
            left = viewportWidth - tooltipWidth - 20;
        }

        return createPortal(
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 10 }}
                className="fixed z-9999 w-80 p-4 bg-white rounded-2xl shadow-xl border border-slate-200/80 backdrop-blur-sm"
                style={{
                    left: `${left}px`,
                    top: `${top}px`
                }}
            >
                <h4 className="font-semibold text-slate-900 text-sm mb-2">
                    {metricExplanations[showTooltip]?.title || 'Metric Information'}
                </h4>
                <p className="text-slate-600 text-sm mb-3">
                    {metricExplanations[showTooltip]?.description || 'No description available.'}
                </p>
                <div className="bg-slate-50 rounded-lg p-3">
                    <p className="text-xs text-slate-500 font-medium">Calculation:</p>
                    <p className="text-xs text-slate-600 mt-1">
                        {metricExplanations[showTooltip]?.calculation || 'Calculation method not specified.'}
                    </p>
                </div>
            </motion.div>,
            document.body
        );
    };

    // Simplified MetricTooltip Component
    const MetricTooltip = ({ metric, children }) => {
        const elementRef = useRef(null);

        const handleMouseEnter = (e) => {
            e.stopPropagation();
            console.log('Mouse enter:', metric);
            if (elementRef.current) {
                const rect = elementRef.current.getBoundingClientRect();
                console.log('Trigger rect:', rect);
                setTriggerRect(rect);
                setShowTooltip(metric);
            }
        };

        const handleMouseLeave = (e) => {
            e.stopPropagation();
            console.log('Mouse leave:', metric);
            setShowTooltip(null);
            setTriggerRect(null);
        };

        console.log('Tooltip state:', { showTooltip, metric, triggerRect });

        return (
            <div 
                ref={elementRef}
                className="relative inline-flex items-center"
                onMouseEnter={handleMouseEnter}
                onMouseLeave={handleMouseLeave}
            >
                {children}
                <Info className="w-4 h-4 text-slate-400 ml-1 cursor-help hover:text-slate-600 transition-colors" />
            </div>
        );
    };

    const activeAirportFilter = selectedSensitivityAirport || selectedAirport;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60"
        >
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h3 className="text-lg font-semibold text-slate-900">
                        Weather Sensitivity Analysis
                    </h3>
                    <p className="text-sm text-slate-500 mt-1">
                        {activeAirportFilter 
                            ? `All weather conditions for ${activeAirportFilter}`
                            : 'Most impactful weather condition per airport'
                        }
                    </p>
                </div>
                
                {activeAirportFilter && (
                    <button
                        onClick={handleClearFilter}
                        className="flex items-center gap-2 px-3 py-2 text-sm text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition-colors"
                    >
                        <X className="w-4 h-4" />
                        Clear Filter
                    </button>
                )}
            </div>

            {/* Table */}
            <div className="overflow-hidden">
                <table className="w-full">
                    <thead>
                        <tr className="border-b border-slate-200">
                            <th 
                                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                                onClick={() => handleSort('airport_code')}
                            >
                                <div className="flex items-center gap-2">
                                    Airport
                                    <SortIcon field="airport_code" />
                                </div>
                            </th>
                            <th 
                                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                                onClick={() => handleSort('weather_condition')}
                            >
                                <div className="flex items-center gap-2">
                                    Condition
                                    <SortIcon field="weather_condition" />
                                </div>
                            </th>
                            <th 
                                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                                onClick={() => handleSort('airport_delay_multiplier')}
                            >
                                <MetricTooltip metric="airport_delay_multiplier">
                                    <div className="flex items-center gap-2">
                                        Delay Multiplier
                                        <SortIcon field="airport_delay_multiplier" />
                                    </div>
                                </MetricTooltip>
                            </th>
                            <th 
                                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                                onClick={() => handleSort('weather_impact_score')}
                            >
                                <MetricTooltip metric="weather_impact_score">
                                    <div className="flex items-center gap-2">
                                        Impact Score
                                        <SortIcon field="weather_impact_score" />
                                    </div>
                                </MetricTooltip>
                            </th>
                            <th 
                                className="text-left py-3 px-4 text-sm font-medium text-slate-700 cursor-pointer hover:bg-slate-50 transition-colors"
                                onClick={() => handleSort('us_weather_risk_category')}
                            >
                                <MetricTooltip metric="us_weather_risk_category">
                                    <div className="flex items-center gap-2">
                                        Risk Level
                                        <SortIcon field="us_weather_risk_category" />
                                    </div>
                                </MetricTooltip>
                            </th>
                        </tr>
                    </thead>
                    <tbody>
                        <AnimatePresence>
                            {sortedData.map((item, index) => (
                                <motion.tr
                                    key={`${item.airport_code}-${item.weather_condition}-${index}`}
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    exit={{ opacity: 0 }}
                                    transition={{ delay: index * 0.02 }}
                                    className="border-b border-slate-100 hover:bg-slate-50 transition-colors group cursor-pointer"
                                    onClick={() => !activeAirportFilter && handleRowClick(item.airport_code)}
                                >
                                    <td className="py-3 px-4">
                                        <div>
                                            <div className="font-semibold text-slate-900 group-hover:text-blue-600 transition-colors">
                                                {item.airport_code}
                                            </div>
                                            <div className="text-xs text-slate-500">
                                                {item.city}, {item.state}
                                            </div>
                                        </div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <div className="flex items-center gap-2">
                                            {item.weather_condition?.includes('Rain') && <CloudRain className="w-4 h-4 text-blue-500" />}
                                            {item.weather_condition?.includes('Wind') && <Wind className="w-4 h-4 text-purple-500" />}
                                            {item.weather_condition?.includes('Snow') && <Snowflake className="w-4 h-4 text-cyan-500" />}
                                            <span className="text-sm font-medium text-slate-900">
                                                {item.weather_condition}
                                            </span>
                                        </div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <span className={`inline-flex items-center justify-center px-2 py-1 rounded-full text-sm font-bold ${getMultiplierColor(item.airport_delay_multiplier)}`}>
                                            {item.airport_delay_multiplier?.toFixed(1)}x
                                        </span>
                                    </td>
                                    <td className="py-3 px-4">
                                        <div className="text-sm font-medium text-slate-900">
                                            {item.weather_impact_score?.toFixed(2)}
                                        </div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium ${getRiskColor(item.us_weather_risk_category)}`}>
                                            <AlertTriangle className="w-3 h-3" />
                                            {item.us_weather_risk_category}
                                        </span>
                                    </td>
                                </motion.tr>
                            ))}
                        </AnimatePresence>
                    </tbody>
                </table>

                {(!sortedData || sortedData.length === 0) && (
                    <div className="text-center py-12 text-slate-500">
                        <CloudRain className="w-16 h-16 mx-auto mb-4 opacity-50" />
                        <p className="text-lg font-medium mb-2">No weather sensitivity data available</p>
                        <p className="text-sm">Try adjusting the filters or select a different airport</p>
                    </div>
                )}
            </div>

            {/* Single Portal Tooltip */}
            <PortalTooltip />
        </motion.div>
    );
};

export default WeatherSensitivityTable;