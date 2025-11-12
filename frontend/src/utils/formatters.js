/**
 * Formats large numbers with K/M/B suffixes
 * @param {number} num - The number to format
 * @param {number} decimals - Number of decimal places (auto-adjusted based on size)
 * @returns {string} Formatted string
 */
export const formatNumber = (num, decimals = 1) => {
  if (typeof num !== 'number' || isNaN(num)) return '0';
  
  // Billions - use fewer decimals for cleaner display
  if (num >= 1000000000) {
    const value = num / 1000000000;
    // Use 1 decimal for values < 10B, 0 decimals for larger values
    const decimalPlaces = value < 10 ? 1 : 0;
    return `${value.toFixed(decimalPlaces)}B`;
  }
  
  // Millions
  if (num >= 1000000) {
    const value = num / 1000000;
    // Use 1 decimal for values < 10M, 0 decimals for larger values
    const decimalPlaces = value < 10 ? 1 : 0;
    return `${value.toFixed(decimalPlaces)}M`;
  }
  
  // Thousands
  if (num >= 1000) {
    const value = num / 1000;
    // Use 1 decimal for values < 10K, 0 decimals for larger values
    const decimalPlaces = value < 10 ? 1 : 0;
    return `${value.toFixed(decimalPlaces)}K`;
  }
  
  return num.toFixed(0);
};

/**
 * Formats currency values with K/M/B suffixes
 * @param {number} num - The amount to format
 * @param {number} decimals - Number of decimal places (auto-adjusted based on size)
 * @returns {string} Formatted currency string
 */
export const formatCurrency = (num, decimals = 1) => {
  if (typeof num !== 'number' || isNaN(num)) return '$0';
  
  // Billions
  if (num >= 1000000000) {
    const value = num / 1000000000;
    const decimalPlaces = value < 10 ? 1 : 0;
    return `$${value.toFixed(decimalPlaces)}B`;
  }
  
  // Millions
  if (num >= 1000000) {
    const value = num / 1000000;
    const decimalPlaces = value < 10 ? 1 : 0;
    return `$${value.toFixed(decimalPlaces)}M`;
  }
  
  // Thousands
  if (num >= 1000) {
    const value = num / 1000;
    return `$${value.toFixed(0)}K`;
  }
  
  return `$${Math.round(num).toLocaleString()}`;
};

/**
 * Calculates percentage change between two values
 * @param {number} current - Current value
 * @param {number} previous - Previous value
 * @returns {number|null} Percentage change or null if previous is 0
 */
export const calculateChange = (current, previous) => {
  if (typeof current !== 'number' || typeof previous !== 'number' || 
      isNaN(current) || isNaN(previous) || previous === 0) {
    return null;
  }
  return ((current - previous) / previous) * 100;
};

/**
 * Gets the label for a specific time period
 * @param {string} viewMode - The current view mode
 * @param {number} index - The period index
 * @param {number} year - The year (default: current year)
 * @returns {string} Human-readable period label
 */
export const getPeriodLabel = (viewMode, index, year = new Date().getFullYear()) => {
  switch(viewMode) {
    case 'daily': 
      return `Day ${index + 1}`;
    case 'weekly': 
      return `Week ${index + 1}`;
    case 'monthly': {
      const months = ['January', 'February', 'March', 'April', 'May', 'June', 
                     'July', 'August', 'September', 'October', 'November', 'December'];
      return months[index] || `Month ${index + 1}`;
    }
    case 'quarterly': 
      return `Q${index + 1} ${year}`;
    default: 
      return `Period ${index + 1}`;
  }
};

/**
 * Formats percentage values
 * @param {number} value - The percentage value
 * @param {number} decimals - Number of decimal places
 * @returns {string} Formatted percentage string
 */
export const formatPercentage = (value, decimals = 1) => {
  if (typeof value !== 'number' || isNaN(value)) return '0%';
  return `${value > 0 ? '+' : ''}${value.toFixed(decimals)}%`;
};