import React, { useMemo, useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { createPortal } from 'react-dom';
import { Info } from 'lucide-react';

const metricExplanations = {
    weather_condition: {
        title: "Weather Condition Classification",
        description: "Categorized weather conditions based on precipitation, wind speed, and visibility metrics.",
        calculation: "Snow: snow > 0mm | Severe Rain: prcp > 25mm | Heavy Rain: prcp 10-25mm | Moderate Rain: prcp 2-10mm | Light Rain: prcp 0.1-2mm | Windy: wspd 20-40 km/h | High Wind: wspd ≥40 km/h | Low Visibility: fog conditions"
    },
    seasonal_patterns: {
        title: "Seasonal Patterns Analysis",
        description: "Shows how weather-related delays vary by month, helping identify seasonal vulnerabilities.",
        calculation: "Average delays aggregated by month and weather condition across all available data"
    },
    avg_delay_min: {
        title: "Average Delay Minutes",
        description: "The average arrival delay in minutes for flights departing during this weather condition and month.",
        calculation: "SUM(arr_delay_min) / COUNT(*) for matching flights"
    }
};

const SeasonalPatternsHeatmap = ({ data, selectedAirport }) => {
    const [showTooltip, setShowTooltip] = useState(null);
    const [triggerRect, setTriggerRect] = useState(null);

    const heatmapData = useMemo(() => {
        if (!data) return [];
        
        const months = Array.from({ length: 12 }, (_, i) => i + 1);
        const conditions = [...new Set(data.map(item => item.weather_condition))].sort();
        
        return months.map(month => {
            const monthData = { month };
            conditions.forEach(condition => {
                const matchingData = data.find(
                    item => item.month === month && item.weather_condition === condition
                );
                monthData[condition] = matchingData?.avg_delay_min || 0;
            });
            return monthData;
        });
    }, [data]);

    const conditions = useMemo(() => {
        if (!data) return [];
        return [...new Set(data.map(item => item.weather_condition))].sort();
    }, [data]);

    // Portal Tooltip Component
    const PortalTooltip = () => {
        if (!showTooltip || !triggerRect) return null;

        const viewportHeight = window.innerHeight;
        const viewportWidth = window.innerWidth;
        
        let top = triggerRect.bottom + 8;
        let left = triggerRect.left;
        
        const tooltipHeight = 200;
        if (top + tooltipHeight > viewportHeight - 20) {
            top = triggerRect.top - tooltipHeight - 8;
        }
        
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

    // MetricTooltip Component
    const MetricTooltip = ({ metric, children }) => {
        const elementRef = useRef(null);

        const handleMouseEnter = (e) => {
            e.stopPropagation();
            if (elementRef.current) {
                const rect = elementRef.current.getBoundingClientRect();
                setTriggerRect(rect);
                setShowTooltip(metric);
            }
        };

        const handleMouseLeave = (e) => {
            e.stopPropagation();
            setShowTooltip(null);
            setTriggerRect(null);
        };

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

    const getDelayColor = (delay) => {
        if (delay === 0) return '#f8fafc';
        if (delay < 15) return '#dcfce7';
        if (delay < 30) return '#fef9c3';
        if (delay < 45) return '#fed7aa';
        return '#fecaca';
    };

    const getDelayTextColor = (delay) => {
        if (delay === 0) return '#cbd5e1';
        if (delay < 15) return '#16a34a';
        if (delay < 30) return '#ca8a04';
        if (delay < 45) return '#ea580c';
        return '#dc2626';
    };

    const getMonthName = (month) => {
        const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        return months[month - 1];
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200/60"
        >
            {/* Header with Tooltip */}
            <div className="flex items-center justify-between mb-6">
                <MetricTooltip metric="seasonal_patterns">
                    <div>
                        <h3 className="text-lg font-semibold text-slate-900">
                            Seasonal Weather Patterns
                        </h3>
                        <p className="text-sm text-slate-500 mt-1">
                            Average delay by month and weather condition
                        </p>
                    </div>
                </MetricTooltip>
            </div>

            <div className="overflow-x-auto">
                <table className="w-full">
                    <thead>
                        <tr>
                            <th className="text-left py-3 px-2 text-sm font-medium text-slate-700 w-20 sticky left-0 bg-white z-10">
                                Month
                            </th>
                            {conditions.map(condition => (
                                <th 
                                    key={condition}
                                    className="text-center py-3 px-2 text-sm font-medium text-slate-700 min-w-32"
                                >
                                    <MetricTooltip metric="weather_condition">
                                        <div className="truncate" title={condition}>
                                            {condition}
                                        </div>
                                    </MetricTooltip>
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {heatmapData.map((monthData) => (
                            <tr key={monthData.month} className="border-b border-slate-100 last:border-b-0">
                                <td className="py-3 px-2 text-sm font-medium text-slate-900 sticky left-0 bg-white z-10">
                                    {getMonthName(monthData.month)}
                                </td>
                                {conditions.map(condition => {
                                    const delay = monthData[condition];
                                    return (
                                        <td 
                                            key={condition}
                                            className="py-3 px-2 text-center"
                                            style={{ backgroundColor: getDelayColor(delay) }}
                                        >
                                            <span 
                                                className="text-sm font-medium px-2 py-1 rounded-lg"
                                                style={{ color: getDelayTextColor(delay) }}
                                            >
                                                {delay > 0 ? delay.toFixed(0) : '-'} min
                                            </span>
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* Legend with Average Delay Tooltip */}
            <div className="mt-4 p-4 bg-slate-50/80 rounded-xl border border-slate-200/60">
                <div className="flex items-center justify-center">
                    <div className="flex items-center gap-6">
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 bg-green-100 rounded"></div>
                            <span className="text-slate-700">Low Delay (&lt;15min)</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 bg-yellow-100 rounded"></div>
                            <span className="text-slate-700">Moderate (15-30min)</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 bg-red-100 rounded"></div>
                            <span className="text-slate-700">High (&gt;30min)</span>
                        </div>
                    </div>
                    
                    {/* Average Delay Tooltip in Legend Area */}
                    <MetricTooltip metric="avg_delay_min">
                        <div className="flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900 transition-colors cursor-help">
                        </div>
                    </MetricTooltip>
                </div>
            </div>

            {/* Single Portal Tooltip */}
            <PortalTooltip />
        </motion.div>
    );
};

export default SeasonalPatternsHeatmap;