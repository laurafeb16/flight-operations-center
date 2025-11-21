from fastapi import FastAPI, HTTPException, Query, Path
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from typing import Optional, Dict, List
from datetime import date, datetime
from dotenv import load_dotenv
import decimal
import os
import json
from scipy.stats import pearsonr
import numpy as np

# ============================================================================
# CONFIGURATION
# ============================================================================

load_dotenv(dotenv_path='../.env')

DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://user:334529@localhost:5432/flight_operations'
)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False
)

# ============================================================================
# FASTAPI APP SETUP
# ============================================================================

app = FastAPI(
    title="Flight Operations Dashboard API",
    description="Optimized API for Executive Dashboard",
    version="2.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def determine_time_dimension(start_date: date, end_date: date) -> str:
    """
    Determine appropriate time dimension based on date range
    
    Args:
        start_date: Start date of the range
        end_date: End date of the range
    
    Returns:
        str: 'daily', 'weekly', or 'monthly'
    """
    day_diff = (end_date - start_date).days
    
    if day_diff <= 7:
        return 'daily'
    elif day_diff <= 90:
        return 'weekly'
    else:
        return 'monthly'

def serialize_dates(data: List[Dict]) -> List[Dict]:
    """Convert date objects to ISO format strings for JSON serialization"""
    for row in data:
        for key, value in row.items():
            if isinstance(value, (date, datetime)):
                row[key] = value.isoformat()
    return data

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/")
def root():
    """API root endpoint"""
    return {
        "service": "Flight Operations Dashboard API",
        "version": "2.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "kpis": "/api/v1/kpis",
            "total_year": "/api/v1/kpis/total",
            "specific_period": "/api/v1/kpis/{time_dimension}/{period_index}"
        }
    }

@app.get("/health")
def health_check():
    """Health check with database connectivity test"""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=503, 
            detail=f"Database connection failed: {str(e)}"
        )

# ============================================================================
# EXECUTIVE DASHBOARD ENDPOINTS
# ============================================================================

@app.get("/api/v1/kpis/total")
def get_total_year_kpis():
    """
    Get aggregated KPIs for the entire year 2023
    
    Returns:
        Single aggregated record with all KPIs for the full year
    """
    try:
        # Aggregate all daily records for 2023
        query = text("""
            SELECT 
                'total' as time_dimension,
                '2023' as time_period,
                '2023-01-01'::date as period_start_date,
                '2023-12-31'::date as period_end_date,
                SUM(total_flights) as total_flights,
                COUNT(DISTINCT time_period) as total_periods,
                SUM(total_cancellations) as total_cancellations,
                ROUND(AVG(cancellation_rate)::numeric, 2) as cancellation_rate,
                ROUND(AVG(avg_arrival_delay_min)::numeric, 2) as avg_arrival_delay_min,
                ROUND(AVG(on_time_pct)::numeric, 2) as on_time_pct,
                SUM(total_delay_cost_usd) as total_delay_cost_usd,
                ROUND(AVG(avg_delay_cost_per_flight)::numeric, 2) as avg_delay_cost_per_flight,
                SUM(total_carrier_delay_min) as total_carrier_delay_min,
                SUM(total_weather_delay_min) as total_weather_delay_min,
                SUM(total_nas_delay_min) as total_nas_delay_min,
                SUM(total_security_delay_min) as total_security_delay_min,
                SUM(total_last_aircraft_delay_min) as total_last_aircraft_delay_min
            FROM gold_kpis
            WHERE time_dimension = 'daily'
            AND period_start_date >= '2023-01-01'
            AND period_end_date <= '2023-12-31'
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query)
            row = result.fetchone()
            
            if not row:
                raise HTTPException(
                    status_code=404, 
                    detail="No data available for 2023"
                )
            
            data = dict(row._mapping)
            
            # Serialize dates
            data['period_start_date'] = data['period_start_date'].isoformat()
            data['period_end_date'] = data['period_end_date'].isoformat()
            
            return {
                "success": True,
                "data": data
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error calculating total year KPIs: {str(e)}"
        )

@app.get("/api/v1/kpis/{time_dimension}")
def get_kpis_by_dimension(
    time_dimension: str = Path(..., regex="^(daily|weekly|monthly|quarterly)$")
):
    """
    Get all KPI records for a specific time dimension
    
    Args:
        time_dimension: One of 'daily', 'weekly', 'monthly', or 'quarterly'
    
    Returns:
        List of all records for that time dimension, ordered chronologically
    """
    try:
        query = text("""
            SELECT * FROM gold_kpis
            WHERE time_dimension = :time_dimension
            ORDER BY period_start_date
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query, {'time_dimension': time_dimension})
            data = [dict(row._mapping) for row in result.fetchall()]
            
            if not data:
                raise HTTPException(
                    status_code=404,
                    detail=f"No data found for time dimension: {time_dimension}"
                )
            
            # Serialize dates
            data = serialize_dates(data)
            
            return {
                "success": True,
                "time_dimension": time_dimension,
                "count": len(data),
                "data": data
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching KPIs: {str(e)}"
        )

@app.get("/api/v1/kpis/{time_dimension}/{period_index}")
def get_specific_period_kpi(
    time_dimension: str = Path(..., regex="^(daily|weekly|monthly|quarterly)$"),
    period_index: int = Path(..., ge=0, description="Zero-based period index")
):
    """
    Get KPI data for a specific period with comparison to previous period
    
    Args:
        time_dimension: 'daily', 'weekly', 'monthly', or 'quarterly'
        period_index: Zero-based index (0 = first period, 1 = second, etc.)
    
    Returns:
        Current period data and previous period data (if exists)
    """
    try:
        # Get current period
        current_query = text("""
            SELECT * FROM gold_kpis
            WHERE time_dimension = :time_dimension
            ORDER BY period_start_date
            LIMIT 1 OFFSET :offset
        """)
        
        with engine.connect() as conn:
            result = conn.execute(
                current_query, 
                {
                    'time_dimension': time_dimension,
                    'offset': period_index
                }
            )
            current = result.fetchone()
            
            if not current:
                raise HTTPException(
                    status_code=404,
                    detail=f"Period index {period_index} not found for {time_dimension}"
                )
            
            current_data = dict(current._mapping)
            
            # Get previous period if not the first one
            previous_data = None
            if period_index > 0:
                result = conn.execute(
                    current_query,
                    {
                        'time_dimension': time_dimension,
                        'offset': period_index - 1
                    }
                )
                previous = result.fetchone()
                if previous:
                    previous_data = dict(previous._mapping)
            
            # Serialize dates
            current_data = serialize_dates([current_data])[0]
            if previous_data:
                previous_data = serialize_dates([previous_data])[0]
            
            return {
                "success": True,
                "time_dimension": time_dimension,
                "period_index": period_index,
                "current": current_data,
                "previous": previous_data,
                "has_comparison": previous_data is not None
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching specific period: {str(e)}"
        )

@app.get("/api/v1/kpis/range")
def get_kpis_date_range(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)")
):
    """
    Get KPIs for a specific date range (auto-determines best time dimension)
    
    Args:
        start_date: Start of the range
        end_date: End of the range
    
    Returns:
        KPI data at appropriate granularity for the date range
    """
    try:
        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail="start_date cannot be after end_date"
            )
        
        # Determine appropriate time dimension
        time_dimension = determine_time_dimension(start_date, end_date)
        
        query = text("""
            SELECT * FROM gold_kpis
            WHERE time_dimension = :time_dimension
            AND period_start_date >= :start_date
            AND period_end_date <= :end_date
            ORDER BY period_start_date
        """)
        
        with engine.connect() as conn:
            result = conn.execute(
                query,
                {
                    'time_dimension': time_dimension,
                    'start_date': start_date,
                    'end_date': end_date
                }
            )
            data = [dict(row._mapping) for row in result.fetchall()]
            
            # Serialize dates
            data = serialize_dates(data)
            
            return {
                "success": True,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "time_dimension": time_dimension,
                "count": len(data),
                "data": data
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching date range: {str(e)}"
        )

@app.get("/api/v1/airports/top-delay-cost/{view_mode}/{period_index}")
def get_top_airports_by_period(view_mode: str, period_index: int):
    """
    Get top airports by delay cost for specific time period
    """
    try:
        # Map period index to actual time_period values
        period_mapping = {
            'daily': f"2023-{period_index + 1:02d}-{min(period_index + 1, 28):02d}",  # Simplified
            'weekly': f"2023-W{period_index + 1:02d}",
            'monthly': f"2023-{period_index + 1:02d}",
            'quarterly': f"2023-Q{period_index + 1}",
            'total': 'all-time'
        }
        
        time_period = period_mapping.get(view_mode, 'all-time')
        
        query = text("""
            SELECT 
                airport_code,
                airport_name,
                city,
                state,
                total_flights,
                avg_dep_delay_min,
                avg_arr_delay_min,
                pct_on_time_departures,
                pct_on_time_arrivals,
                cancellation_rate,
                total_delay_cost_usd,
                avg_delay_cost_per_flight,
                avg_carrier_delay,
                avg_weather_delay,
                avg_nas_delay,
                avg_security_delay,
                avg_last_aircraft_delay
            FROM gold_airport_kpis
            WHERE time_dimension = :view_mode 
            AND time_period = :time_period
            AND total_delay_cost_usd IS NOT NULL
            ORDER BY total_delay_cost_usd DESC
            LIMIT 10
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query, {
                'view_mode': view_mode,
                'time_period': time_period
            })
            rows = result.fetchall()
            
            airports = []
            for row in rows:
                airport_data = dict(row._mapping)
                # Convert numeric types
                for key, value in airport_data.items():
                    if hasattr(value, 'isoformat'):
                        airport_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            airport_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                airports.append(airport_data)
            
            return {"success": True, "data": airports}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching period airport data: {str(e)}")

@app.get("/api/v1/airports/top-delay-cost")
def get_top_airports_total():
    """
    Get top airports by total delay cost for entire 2023
    """
    try:
        query = text("""
            SELECT 
                airport_code,
                airport_name,
                city,
                state,
                total_flights,
                avg_dep_delay_min,
                avg_arr_delay_min,
                pct_on_time_departures,
                pct_on_time_arrivals,
                cancellation_rate,
                total_delay_cost_usd,
                avg_delay_cost_per_flight,
                avg_carrier_delay,
                avg_weather_delay,
                avg_nas_delay,
                avg_security_delay,
                avg_last_aircraft_delay
            FROM gold_airport_kpis
            WHERE time_dimension = 'total'
            AND total_delay_cost_usd IS NOT NULL
            ORDER BY total_delay_cost_usd DESC
            LIMIT 10
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query)
            rows = result.fetchall()
            
            airports = []
            for row in rows:
                airport_data = dict(row._mapping)
                # Convert numeric types
                for key, value in airport_data.items():
                    if hasattr(value, 'isoformat'):
                        airport_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            airport_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                airports.append(airport_data)
            
            return {"success": True, "data": airports}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching airport data: {str(e)}")
    
@app.get("/api/v1/network/hubs")
def get_top_hubs(limit: int = Query(10)):
    """
    Get top hub airports by centrality
    """
    try:
        query = text("""
            SELECT
                airport_code,
                airport_name,
                city,
                state,
                connection_capacity,
                hub_centrality_score,  
                delay_rank,
                total_flights,
                avg_arr_delay_min
            FROM gold_airport_metrics
            ORDER BY hub_centrality_score DESC  
            LIMIT :limit
        """)

        with engine.connect() as conn:
            result = conn.execute(query, {'limit': limit})  # ← Pass parameter!
            rows = result.fetchall()
            
            hubs = []
            for row in rows:
                hub_data = dict(row._mapping)
                # Your type conversion is good!
                for key, value in hub_data.items():
                    if hasattr(value, 'isoformat'):
                        hub_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            hub_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                hubs.append(hub_data)
            
            return {"success": True, "data": hubs}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching hub data: {str(e)}")

@app.get("/api/v1/network/routes/top-delayed")
def get_top_delayed_routes(limit: int = Query(20)):
    """
    Get most delayed routes
    """
    try:
        query = text("""
            SELECT
                route_id,
                origin_airport,
                destination_airport,
                total_flights,
                distance_miles,
                avg_dep_delay_min,
                avg_arr_delay_min,
                weather_delay_contribution,
                on_time_percentage,
                route_category,  
                most_common_airline
            FROM gold_airport_network
            WHERE avg_arr_delay_min IS NOT NULL 
            ORDER BY avg_arr_delay_min DESC 
            LIMIT :limit
        """)

        with engine.connect() as conn:
            result = conn.execute(query, {'limit': limit})
            rows = result.fetchall()
            
            routes_delay = []
            for row in rows:
                route_data = dict(row._mapping)
                # Convert numeric types
                for key, value in route_data.items():
                    if hasattr(value, 'isoformat'):
                        route_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            route_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                routes_delay.append(route_data)
            
            return {"success": True, "data": routes_delay}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching route delay data: {str(e)}")
    
@app.get("/api/v1/network/airports")
def get_network_airports():
    """
    Get all airports with coordinates and metrics for map visualization
    """
    try:
        query = text("""
            SELECT
                airport_code,
                airport_name,
                latitude,
                longitude,
                total_flights,
                city,
                state,
                connection_capacity,
                hub_centrality_score,  
                delay_rank,
                avg_arr_delay_min,
                pct_on_time_arrivals
            FROM gold_airport_metrics
            WHERE latitude IS NOT NULL 
            AND longitude IS NOT NULL  
        """)

        with engine.connect() as conn:
            result = conn.execute(query)
            rows = result.fetchall()
            
            airports = []
            for row in rows:
                airport_data = dict(row._mapping)
                # Your type conversion is good!
                for key, value in airport_data.items():
                    if hasattr(value, 'isoformat'):
                        airport_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            airport_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                airports.append(airport_data)
            
            return {"success": True, "data": airports}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching network airports: {str(e)}")

@app.get("/api/v1/network/routes")
def get_network_routes(airline: str = Query(None)):
    """
    Get route data for arc visualization
    """
    try:
        # Start with base query
        query_str = """
            SELECT
                route_id,
                origin_airport,
                destination_airport,
                route_category,  
                total_flights,
                distance_miles,
                avg_dep_delay_min,
                avg_arr_delay_min,
                weather_delay_contribution,
                on_time_percentage,
                most_common_airline
            FROM gold_airport_network
            WHERE 1=1
        """
        
        params = {}
        
        # Add airline filter if provided
        if airline:
            query_str += " AND most_common_airline = :airline"
            params['airline'] = airline
            
        # Limit to top routes by volume for performance
        query_str += " ORDER BY total_flights DESC LIMIT 200"
        
        query = text(query_str)

        with engine.connect() as conn:
            result = conn.execute(query, params)
            rows = result.fetchall()
            
            routes = []
            for row in rows:
                route_data = dict(row._mapping)
                # Convert numeric types
                for key, value in route_data.items():
                    if hasattr(value, 'isoformat'):
                        route_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            route_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                routes.append(route_data)
            
            return {"success": True, "data": routes}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching network routes: {str(e)}")
    
# ============================================================================
# WEATHER IMPACT ANALYSIS ENDPOINTS
# ============================================================================

@app.get("/api/v1/weather/correlation")
def get_weather_correlation(
    weather_metric: str = Query("prcp", description="Weather metric: prcp, wspd, or snow"),
    airport_code: str = Query(None, description="Filter by specific airport"),
    region: str = Query(None, description="Filter by region")  # ADD THIS PARAMETER
):
    try:
        metric_mapping = {
            "prcp": "avg_prcp", 
            "wspd": "avg_wspd",
            "snow": "avg_snow"
        }
        
        db_metric = metric_mapping.get(weather_metric, "avg_prcp")
        
        if db_metric not in ["avg_prcp", "avg_wspd", "avg_snow"]:
            raise HTTPException(status_code=400, detail=f"Invalid weather metric: {weather_metric}")
        
        # Build query
        base_query = """
            WITH scatter_data AS (
                SELECT 
                    dep_airport_code as airport_code,
                    airport_name,
                    city,
                    state,
                    region,
                    month,
                    season,
                    total_flights,
                    ROUND({metric}::numeric, 2) as weather_value,  
                    ROUND(avg_delay_min::numeric, 2) as avg_delay   
                FROM gold_weather_correlation
                WHERE {metric} IS NOT NULL 
                AND avg_delay_min IS NOT NULL
                AND total_flights > 10
        """.format(metric=db_metric)

        # Add snow threshold filter
        if weather_metric == "snow":
            base_query += " AND avg_snow > 5"  # Only months with at least 5mm snow

        params = {}
        if airport_code:
            base_query += " AND dep_airport_code = :airport_code"
            params['airport_code'] = airport_code

        if region:
            base_query += " AND region = :region"
            params['region'] = region
            
        full_query = base_query + """
            ),
            correlation_calc AS (
                SELECT 
                    CORR(weather_value, avg_delay) as correlation,
                    COUNT(*) as sample_size
                FROM scatter_data
            )
            SELECT 
                sd.*,
                cc.correlation,
                cc.sample_size
            FROM scatter_data sd
            CROSS JOIN correlation_calc cc
            ORDER BY sd.total_flights DESC 
            LIMIT 1000
        """
        
        query = text(full_query)

        with engine.connect() as conn:
            result = conn.execute(query, params)
            rows = result.fetchall()
            
            if not rows:
                return {
                    "success": True, 
                    "data": [],
                    "correlation": 0,
                    "sample_size": 0
                }
            
            data = []
            correlation = 0
            sample_size = 0
            
            for i, row in enumerate(rows):
                row_data = dict(row._mapping)
                
                if i == 0:
                    correlation = float(row_data.get('correlation', 0)) if row_data.get('correlation') is not None else 0
                    sample_size = int(row_data.get('sample_size', 0))
                
                clean_data = {k: v for k, v in row_data.items() if k not in ['correlation', 'sample_size']}
                data.append(clean_data)
            
            return {
                "success": True, 
                "data": data,
                "correlation": round(correlation, 3),
                "sample_size": sample_size
            }
            
    except Exception as e:
        print(f"Error in weather correlation endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/v1/weather/sensitivity")
def get_weather_sensitivity(
    airport_code: str = Query(None, description="Filter by specific airport"),
    min_flights: int = Query(100, description="Minimum flights for reliability"),
    limit: int = Query(50, description="Number of airports to return")
):
    """
    Get weather sensitivity data - top condition per airport or all conditions for specific airport
    """
    try:
        if airport_code:
            # Specific airport: show all conditions aggregated by month
            query = text("""
                SELECT 
                    w.dep_airport_code as airport_code,
                    a.airport_name,
                    a.city,
                    a.state,
                    w.us_region,
                    w.weather_condition,
                    
                    -- Averages across months
                    AVG(w.avg_delay_min) as avg_delay_min,
                    AVG(w.avg_abs_delay_min) as avg_abs_delay_min,
                    AVG(w.airport_delay_multiplier) as airport_delay_multiplier,
                    AVG(w.regional_delay_multiplier) as regional_delay_multiplier,
                    SUM(w.total_flights) as total_flights,
                    AVG(w.weather_impact_score) as weather_impact_score,
                    
                    -- Most common risk category
                    MODE() WITHIN GROUP (ORDER BY w.us_weather_risk_category) as us_weather_risk_category,
                    
                    -- Average sensitivities
                    AVG(w.prcp_sensitivity_min_per_mm) as prcp_sensitivity_min_per_mm,
                    AVG(w.wind_sensitivity_min_per_kmh) as wind_sensitivity_min_per_kmh,
                    AVG(w.snow_sensitivity_min_per_mm) as snow_sensitivity_min_per_mm,
                    
                    -- Data confidence
                    CASE 
                        WHEN SUM(w.total_flights) >= 1000 THEN 'High'
                        WHEN SUM(w.total_flights) >= 500 THEN 'Medium' 
                        ELSE 'Low'
                    END as data_confidence_score

                FROM gold_weather_impact_analysis w
                LEFT JOIN gold_airport_metrics a ON w.dep_airport_code = a.airport_code
                WHERE w.dep_airport_code = :airport_code
                AND w.weather_condition != 'Clear'
                AND w.airport_delay_multiplier IS NOT NULL
                GROUP BY w.dep_airport_code, a.airport_name, a.city, a.state, w.us_region, w.weather_condition
                HAVING SUM(w.total_flights) >= :min_flights
                ORDER BY AVG(w.weather_impact_score) DESC, SUM(w.total_flights) DESC
            """)
            params = {'airport_code': airport_code, 'min_flights': min_flights}
        else:
            # General view: top condition per airport
            query = text("""
                WITH ranked_conditions AS (
                    SELECT 
                        w.dep_airport_code,
                        w.weather_condition,
                        w.us_region,
                        AVG(w.avg_delay_min) as avg_delay_min,
                        AVG(w.avg_abs_delay_min) as avg_abs_delay_min,
                        AVG(w.airport_delay_multiplier) as airport_delay_multiplier,
                        AVG(w.regional_delay_multiplier) as regional_delay_multiplier,
                        AVG(w.weather_impact_score) as weather_impact_score,
                        MODE() WITHIN GROUP (ORDER BY w.us_weather_risk_category) as us_weather_risk_category,
                        SUM(w.total_flights) as total_flights,
                        ROW_NUMBER() OVER (
                            PARTITION BY w.dep_airport_code 
                            ORDER BY AVG(w.weather_impact_score) DESC
                        ) as rank
                    FROM gold_weather_impact_analysis w
                    WHERE w.weather_condition != 'Clear'
                    AND w.airport_delay_multiplier IS NOT NULL
                    GROUP BY w.dep_airport_code, w.weather_condition, w.us_region
                    HAVING SUM(w.total_flights) >= :min_flights
                )
                SELECT 
                    rc.dep_airport_code as airport_code,
                    a.airport_name,
                    a.city,
                    a.state,
                    rc.us_region,
                    rc.weather_condition,
                    rc.avg_delay_min,
                    rc.avg_abs_delay_min,
                    rc.airport_delay_multiplier,
                    rc.regional_delay_multiplier,
                    rc.weather_impact_score,
                    rc.us_weather_risk_category,
                    rc.total_flights
                FROM ranked_conditions rc
                LEFT JOIN gold_airport_metrics a ON rc.dep_airport_code = a.airport_code
                WHERE rc.rank = 1
                ORDER BY rc.weather_impact_score DESC, rc.total_flights DESC
                LIMIT :limit
            """)
            params = {'min_flights': min_flights, 'limit': limit}

        with engine.connect() as conn:
            result = conn.execute(query, params)
            rows = result.fetchall()
            
            data = []
            for row in rows:
                row_data = dict(row._mapping)
                # Convert numeric types
                for key, value in row_data.items():
                    if hasattr(value, 'isoformat'):
                        row_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            row_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                data.append(row_data)
            
            return {
                "success": True, 
                "data": data,
                "view_type": "airport_detail" if airport_code else "top_conditions"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching weather sensitivity: {str(e)}")

@app.get("/api/v1/weather/seasonal-patterns")
def get_seasonal_patterns(
    airport_code: str = Query(None, description="Filter by specific airport"),
    region: str = Query(None, description="Filter by US region")
):
    """
    Get seasonal weather patterns for heatmap
    """
    try:
        query_str = """
            SELECT 
                w.dep_airport_code as airport_code,
                a.airport_name,
                a.city,
                a.state,
                w.month,
                w.weather_condition,
                w.avg_delay_min,
                w.total_flights,
                w.regional_delay_multiplier,
                w.airport_delay_multiplier,
                w.us_region
            FROM gold_weather_impact_analysis w
            LEFT JOIN gold_airport_metrics a ON w.dep_airport_code = a.airport_code
            WHERE w.month IS NOT NULL 
            AND w.weather_condition IS NOT NULL
            AND w.avg_delay_min IS NOT NULL
        """
        
        params = {}
        
        if airport_code:
            query_str += " AND w.dep_airport_code = :airport_code"
            params['airport_code'] = airport_code
            
        if region:
            query_str += " AND w.us_region = :region"
            params['region'] = region
            
        query_str += " ORDER BY w.month, w.weather_condition"
        
        query = text(query_str)

        with engine.connect() as conn:
            result = conn.execute(query, params)
            rows = result.fetchall()
            
            data = []
            for row in rows:
                row_data = dict(row._mapping)
                # Convert numeric types
                for key, value in row_data.items():
                    if hasattr(value, 'isoformat'):
                        row_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            row_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                data.append(row_data)
            
            return {"success": True, "data": data}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching seasonal patterns: {str(e)}")

@app.get("/api/v1/weather/airports")
def get_weather_airports():
    """
    Get list of airports available for weather analysis
    """
    try:
        query = text("""
            SELECT DISTINCT
                w.dep_airport_code as airport_code,
                a.airport_name,
                a.city,
                a.state,
                w.us_region
            FROM gold_weather_impact_analysis w
            LEFT JOIN gold_airport_metrics a ON w.dep_airport_code = a.airport_code
            WHERE a.airport_name IS NOT NULL
            ORDER BY a.airport_name
        """)

        with engine.connect() as conn:
            result = conn.execute(query)
            rows = result.fetchall()
            
            airports = []
            for row in rows:
                airport_data = dict(row._mapping)
                airports.append(airport_data)
            
            return {"success": True, "data": airports}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching weather airports: {str(e)}")

@app.get("/api/v1/weather/regions")
def get_weather_regions():
    """
    Get list of US regions available for weather analysis
    """
    try:
        query = text("""
            SELECT DISTINCT
                us_region
            FROM gold_weather_impact_analysis
            WHERE us_region IS NOT NULL
            ORDER BY us_region
        """)

        with engine.connect() as conn:
            result = conn.execute(query)
            rows = result.fetchall()
            
            regions = [row[0] for row in rows]
            
            return {"success": True, "data": regions}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching weather regions: {str(e)}")

# ============================================================================
# SIMULATION ENDPOINTS
# ============================================================================

@app.post("/api/v1/simulations/weather")
def run_weather_simulation(simulation_params: dict):
    """
    Weather Disruption Simulator - Using time categories instead of hours
    """
    try:
        airport_code = simulation_params.get('airport_code')
        precipitation = simulation_params.get('precipitation', 0)
        wind_speed = simulation_params.get('wind_speed', 0)
        snow_depth = simulation_params.get('snow_depth', 0)
        
        # 1. Get weather sensitivity for the airport
        sensitivity_query = text("""
            SELECT 
                prcp_sensitivity_min_per_mm,
                wind_sensitivity_min_per_kmh, 
                snow_sensitivity_min_per_mm,
                airport_baseline_delay,
                regional_delay_multiplier,
                data_confidence_score,
                most_common_time_category
            FROM gold_weather_impact_analysis
            WHERE dep_airport_code = :airport_code
            AND weather_condition != 'Clear'
            ORDER BY total_flights DESC
            LIMIT 1
        """)
        
        with engine.connect() as conn:
            sensitivity_result = conn.execute(
                sensitivity_query, 
                {'airport_code': airport_code}
            )
            sensitivity_data = sensitivity_result.fetchone()
            
            if not sensitivity_data:
                raise HTTPException(404, "No weather sensitivity data for this airport")
            
            sensitivity = dict(sensitivity_data._mapping)
            
            # FIX: Handle None values in sensitivity coefficients
            prcp_coef = sensitivity.get('prcp_sensitivity_min_per_mm') or 0
            wind_coef = sensitivity.get('wind_sensitivity_min_per_kmh') or 0
            snow_coef = sensitivity.get('snow_sensitivity_min_per_mm') or 0
            
            # 2. Calculate delay impact using sensitivity coefficients
            delay_impact = (
                precipitation * prcp_coef +
                wind_speed * wind_coef +
                snow_depth * snow_coef
            )
            
            baseline_delay = sensitivity.get('airport_baseline_delay', 15) or 15
            projected_delay = baseline_delay + delay_impact
            
            # 3. Get routes from this airport (direct flights only - no connections)
            routes_query = text("""
                SELECT 
                    route_id,
                    origin_airport,
                    destination_airport, 
                    total_flights,
                    avg_arr_delay_min as current_avg_delay,
                    :projected_delay as projected_delay,
                    weather_delay_contribution,
                    cascade_risk_score,
                    avg_flights_per_day,
                    -- Estimate passengers based on aircraft model from flight operations
                    (SELECT AVG(estimated_passengers) 
                     FROM gold_flight_operations 
                     WHERE dep_airport_code = origin_airport 
                     AND arr_airport_code = destination_airport
                     LIMIT 1000) as estimated_passengers_per_flight
                FROM gold_airport_network  
                WHERE origin_airport = :airport_code
                ORDER BY total_flights DESC
                LIMIT 100
            """)
            
            routes_result = conn.execute(
                routes_query,
                {
                    'airport_code': airport_code,
                    'projected_delay': projected_delay
                }
            )
            affected_routes = [dict(row._mapping) for row in routes_result.fetchall()]
            
            # 4. Calculate total impact
            total_flights_affected = sum(route['total_flights'] for route in affected_routes)
            
            # Use average passengers where available, fallback to 150
            total_passengers_affected = 0
            for route in affected_routes:
                passengers = route.get('estimated_passengers_per_flight', 150)
                if passengers is None:
                    passengers = 150
                total_passengers_affected += route['total_flights'] * passengers
                
            total_delay_minutes = total_flights_affected * delay_impact
            estimated_cost = total_delay_minutes * 50  # $50 per delay minute
            
            return {
                "success": True,
                "simulation_type": "weather",
                "parameters": simulation_params,
                "impact_summary": {
                    "flights_affected": total_flights_affected,
                    "passengers_affected": int(total_passengers_affected),
                    "total_delay_minutes": int(total_delay_minutes),
                    "estimated_cost_usd": int(estimated_cost),
                    "avg_delay_increase": round(delay_impact, 1),
                    "projected_avg_delay": round(projected_delay, 1),
                    "most_affected_time": sensitivity.get('most_common_time_category', 'Unknown')
                },
                "affected_routes": affected_routes,
                "sensitivity_coefficients": {
                    "precipitation": sensitivity.get('prcp_sensitivity_min_per_mm'),
                    "wind_speed": sensitivity.get('wind_sensitivity_min_per_kmh'),
                    "snow": sensitivity.get('snow_sensitivity_min_per_mm')
                }
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Weather simulation error: {str(e)}")

@app.post("/api/v1/simulations/fleet-reallocation")
def run_fleet_reallocation(simulation_params: dict):
    """
    Fleet Reallocation Simulator - Using aircraft age and route data
    """
    try:
        grounding_percent = simulation_params.get('grounding_percent', 10)
        criteria = simulation_params.get('criteria', 'oldest_first')
        optimization_goal = simulation_params.get('optimization_goal', 'minimize_pax_impact')
        
        with engine.connect() as conn:
            # 1. Get aircraft to ground based on criteria
            if criteria == 'oldest_first':
                aircraft_query = text("""
                    SELECT DISTINCT tail_number, aircraft_age, aircraft_model
                    FROM gold_flight_operations 
                    WHERE aircraft_age IS NOT NULL
                    AND tail_number IS NOT NULL
                    ORDER BY aircraft_age DESC
                    LIMIT :limit
                """)
                
                count_result = conn.execute(text("""
                    SELECT COUNT(DISTINCT tail_number) as total_aircraft
                    FROM gold_flight_operations 
                    WHERE tail_number IS NOT NULL
                """))
                total_aircraft = count_result.fetchone()[0] or 1000
                aircraft_limit = max(1, int(total_aircraft * grounding_percent / 100))
                
                aircraft_result = conn.execute(
                    aircraft_query,
                    {'limit': aircraft_limit}
                )
                grounded_aircraft = [dict(row._mapping) for row in aircraft_result.fetchall()]
            
            # FIX: Handle empty aircraft list
            if not grounded_aircraft:
                return {
                    "success": True,
                    "simulation_type": "fleet_reallocation", 
                    "parameters": simulation_params,
                    "impact_summary": {
                        "flights_cancelled": 0,
                        "passengers_affected": 0,
                        "grounded_aircraft_count": 0,
                        "revenue_loss_estimate": 0,
                        "average_aircraft_age_grounded": 0
                    },
                    "cancellation_recommendations": [],
                    "grounded_aircraft": []
                }
            
            # 2. Find routes operated by these aircraft
            # FIX: Use proper parameter binding for IN clause
            tail_numbers = [ac['tail_number'] for ac in grounded_aircraft]
            placeholders = ', '.join([f':tail_{i}' for i in range(len(tail_numbers))])
            
            routes_query = text(f"""
                SELECT 
                    f.dep_airport_code as origin_airport,
                    f.arr_airport_code as destination_airport,
                    COUNT(*) as flights_affected,
                    AVG(f.estimated_passengers) as avg_passengers,
                    AVG(f.distance_miles) as avg_distance,
                    f.airline,
                    (SELECT avg_arr_delay_min 
                     FROM gold_airport_network 
                     WHERE origin_airport = f.dep_airport_code 
                     AND destination_airport = f.arr_airport_code
                     LIMIT 1) as route_avg_delay
                FROM gold_flight_operations f
                WHERE f.tail_number IN ({placeholders})
                GROUP BY f.dep_airport_code, f.arr_airport_code, f.airline
                HAVING COUNT(*) > 0
            """)
            
            # Create parameters dict
            params = {f'tail_{i}': tail_num for i, tail_num in enumerate(tail_numbers)}
            routes_result = conn.execute(routes_query, params)
            affected_routes = [dict(row._mapping) for row in routes_result.fetchall()]
            
            # 3. Apply optimization logic
            if optimization_goal == 'minimize_pax_impact':
                # Cancel routes with fewest passengers first
                affected_routes.sort(key=lambda x: x.get('avg_passengers', 0) or 0)
            elif optimization_goal == 'max_revenue':
                # Cancel shorter, less frequent routes first (proxy for revenue)
                affected_routes.sort(key=lambda x: x.get('avg_distance', 0) or 0)
            else:  # minimize_cost or default
                # Cancel most delayed routes first
                affected_routes.sort(key=lambda x: x.get('route_avg_delay', 0) or 0, reverse=True)
                
            # 4. Calculate impact
            total_flights_cancelled = sum(route['flights_affected'] for route in affected_routes)
            total_passengers_affected = sum(
                route['flights_affected'] * (route.get('avg_passengers', 0) or 150) 
                for route in affected_routes
            )
            
            return {
                "success": True,
                "simulation_type": "fleet_reallocation", 
                "parameters": simulation_params,
                "impact_summary": {
                    "flights_cancelled": total_flights_cancelled,
                    "passengers_affected": int(total_passengers_affected),
                    "grounded_aircraft_count": len(grounded_aircraft),
                    "revenue_loss_estimate": int(total_passengers_affected * 200),  # $200 avg fare
                    "average_aircraft_age_grounded": sum(ac['aircraft_age'] for ac in grounded_aircraft) / len(grounded_aircraft) if grounded_aircraft else 0
                },
                "cancellation_recommendations": affected_routes[:50],  # Top 50 only
                "grounded_aircraft": grounded_aircraft
            }
            
    except Exception as e:
        raise HTTPException(500, f"Fleet reallocation error: {str(e)}")

@app.post("/api/v1/simulations/schedule-optimization")  
def run_schedule_optimization(simulation_params: dict):
    """
    Schedule Optimization Simulator - Using time categories
    """
    try:
        origin_airport = simulation_params.get('origin_airport')
        destination_airport = simulation_params.get('destination_airport')
        time_shift = simulation_params.get('time_shift', 0)
        
        if not origin_airport or not destination_airport:
            raise HTTPException(400, "Both origin_airport and destination_airport are required")
        
        with engine.connect() as conn:
            time_performance_query = text("""
                SELECT 
                    dep_time_category,
                    COUNT(*) as total_flights,
                    AVG(arr_delay_min) as avg_delay,
                    AVG(dep_delay_min) as avg_dep_delay,
                    AVG(estimated_passengers) as avg_passengers,
                    SUM(CASE WHEN arr_delay_min > 15 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as pct_delayed
                FROM gold_flight_operations
                WHERE dep_airport_code = :origin_airport
                AND arr_airport_code = :destination_airport
                AND dep_time_category IS NOT NULL
                GROUP BY dep_time_category, dep_time_category_numeric
                ORDER BY dep_time_category_numeric
            """)
            
            time_result = conn.execute(
                time_performance_query, 
                {
                    'origin_airport': origin_airport, 
                    'destination_airport': destination_airport
                }
            )
            time_performance = [dict(row._mapping) for row in time_result.fetchall()]
            
            if not time_performance:
                raise HTTPException(404, "No performance data for this route")
                
            # Map time categories to numeric values for shifting
            time_category_order = ['Morning', 'Afternoon', 'Evening', 'Night']
            current_category = time_performance[0]['dep_time_category']
            
            # Find the busiest time category for this route
            busiest_category = max(time_performance, key=lambda x: float(x['total_flights']))
            current_category = busiest_category['dep_time_category']
            current_performance = busiest_category
            
            # SMART RECOMMENDATION LOGIC
            def get_recommended_shift(current_category, time_performance):
                categories = ['Morning', 'Afternoon', 'Evening', 'Night']
                current_idx = categories.index(current_category)
                
                current_delay = float(next((cat['avg_delay'] for cat in time_performance if cat['dep_time_category'] == current_category), 0))
                current_flights = float(next((cat['total_flights'] for cat in time_performance if cat['dep_time_category'] == current_category), 0))
                
                # EXPLICITLY check each category
                viable_options = []
                
                for cat in time_performance:
                    if cat['dep_time_category'] == current_category:
                        continue
                        
                    cat_delay = float(cat['avg_delay'])
                    cat_flights = float(cat['total_flights'])
                    meets_volume = cat_flights >= (current_flights * 0.3)
                    is_better = cat_delay < current_delay
                    
                    if is_better and meets_volume:
                        viable_options.append(cat)
                
                print(f"DEBUG: Current: {current_category} ({current_delay}min, {current_flights} flights)")
                for cat in time_performance:
                    cat_delay = float(cat['avg_delay'])
                    cat_flights = float(cat['total_flights'])
                    meets_volume = cat_flights >= (current_flights * 0.3)
                    is_better = cat_delay < current_delay
                    print(f"DEBUG: {cat['dep_time_category']} - Delay: {cat_delay}min, Flights: {cat_flights}, Better: {is_better}, MeetsVolume: {meets_volume}")
                
                if not viable_options:
                    return 0, current_category
                
                best_category = min(viable_options, key=lambda x: float(x['avg_delay']))
                best_idx = categories.index(best_category['dep_time_category'])
                recommended_shift = best_idx - current_idx
                
                return recommended_shift, best_category['dep_time_category']
            
            # If no specific time_shift provided, use smart recommendation
            smart_shift = 0
            smart_category = current_category
            if time_shift == 0:
                smart_shift, smart_category = get_recommended_shift(current_category, time_performance)
                time_shift = smart_shift
                proposed_category = smart_category
            else:
                # Use the manual shift provided by user
                current_index = time_category_order.index(current_category) if current_category in time_category_order else 0
                proposed_index = max(0, min(3, current_index + time_shift))
                proposed_category = time_category_order[proposed_index]
            
            # Find performance for proposed category
            proposed_performance = next(
                (item for item in time_performance if item['dep_time_category'] == proposed_category),
                current_performance
            )
            
            # Convert all values to float for calculations
            current_delay = float(current_performance.get('avg_delay') or 0)
            proposed_delay = float(proposed_performance.get('avg_delay') or 0)
            time_savings = current_delay - proposed_delay
            
            avg_passengers = float(current_performance.get('avg_passengers', 150) or 150)
            flights_per_day = float(current_performance.get('total_flights', 1) or 1) / 365
            
            cost_savings_per_flight = time_savings * avg_passengers * 50.0
            
            # Improvement percentage calculation
            if current_delay > 0 and time_savings > 0:
                improvement_pct = (time_savings / current_delay * 100)
            elif current_delay < 0 and time_savings > 0:
                improvement_pct = (abs(time_savings) / abs(current_delay) * 100)
            else:
                improvement_pct = 0
            
            # Add recommendation metadata
            recommendation_metadata = {}
            if time_shift == smart_shift and time_shift != 0:
                recommendation_metadata = {
                    "recommendation_type": "auto_generated",
                    "reason": f"Moving from {current_category} to {proposed_category} reduces delays by {abs(time_savings):.1f} minutes"
                }
            elif time_shift == 0:
                recommendation_metadata = {
                    "recommendation_type": "no_change_recommended",
                    "reason": f"Current {current_category} schedule is optimal"
                }
            else:
                recommendation_metadata = {
                    "recommendation_type": "user_specified",
                    "user_shift": time_shift
                }
            
            # CALCULATE ROUTE INSIGHTS
            best_overall = min(time_performance, key=lambda x: float(x['avg_delay']))
            worst_overall = max(time_performance, key=lambda x: float(x['avg_delay']))

            # Calculate delay variation (range)
            delays = [float(cat['avg_delay']) for cat in time_performance]
            delay_range = max(delays) - min(delays)

            # Determine delay variation level
            if delay_range > 20:
                delay_variation = "Very High"
            elif delay_range > 10:
                delay_variation = "High" 
            elif delay_range > 5:
                delay_variation = "Medium"
            else:
                delay_variation = "Low"

            # IMPROVED: Better optimization opportunity calculation
            current_flights = float(current_performance.get('total_flights', 0))
            best_viable = min([cat for cat in time_performance if float(cat['total_flights']) >= current_flights * 0.3], 
                            key=lambda x: float(x['avg_delay']))
            best_viable_improvement = current_delay - float(best_viable['avg_delay'])

            if best_viable_improvement > 10:
                optimization_opportunity = "High"
            elif best_viable_improvement > 5:
                optimization_opportunity = "Medium" 
            elif best_viable_improvement > 2:
                optimization_opportunity = "Low"
            else:
                optimization_opportunity = "Minimal"

            route_insights = {
                "best_overall_category": best_overall['dep_time_category'],
                "best_viable_category": best_viable['dep_time_category'],
                "worst_category": worst_overall['dep_time_category'],
                "delay_variation": delay_variation,
                "delay_range_minutes": round(delay_range, 1),
                "optimization_opportunity": optimization_opportunity,
                "best_possible_delay": round(float(best_overall['avg_delay']), 1),
                "best_viable_delay": round(float(best_viable['avg_delay']), 1),
                "current_delay": round(current_delay, 1),
                "max_viable_improvement": round(best_viable_improvement, 1)
            }
            
            return {
                "success": True,
                "simulation_type": "schedule_optimization",
                "parameters": simulation_params,
                "current_schedule": {
                    "time_category": current_category,
                    "avg_delay": round(current_delay, 1),
                    "pct_delayed": round(float(current_performance.get('pct_delayed', 0) or 0), 1),
                    "total_flights": int(current_performance.get('total_flights', 0) or 0)
                },
                "recommended_schedule": {
                    "time_category": proposed_category,
                    "avg_delay": round(proposed_delay, 1),
                    "pct_delayed": round(float(proposed_performance.get('pct_delayed', 0) or 0), 1),
                    "total_flights": int(proposed_performance.get('total_flights', 0) or 0)
                },
                "savings_analysis": {
                    "delay_reduction_minutes": round(time_savings, 1),
                    "cost_savings_per_flight": round(cost_savings_per_flight, 2),
                    "estimated_annual_savings": round(cost_savings_per_flight * flights_per_day * 365.0, 2),
                    "improvement_percentage": round(improvement_pct, 1)
                },
                "recommendation_metadata": recommendation_metadata,
                "route_insights": route_insights,
                "all_time_performance": [
                    {
                        **item,
                        "avg_delay": float(item.get('avg_delay') or 0),
                        "avg_passengers": float(item.get('avg_passengers') or 150),
                        "pct_delayed": float(item.get('pct_delayed') or 0)
                    }
                    for item in time_performance
                ]
            }
            
    except Exception as e:
        raise HTTPException(500, f"Schedule optimization error: {str(e)}")


# ============================================================================
# METADATA ENDPOINT
# ============================================================================

@app.get("/api/v1/metadata")
def get_metadata():
    """
    Get metadata about available data
    
    Returns counts and date ranges for each time dimension
    """
    try:
        query = text("""
            SELECT 
                time_dimension,
                COUNT(*) as record_count,
                MIN(period_start_date) as earliest_date,
                MAX(period_end_date) as latest_date
            FROM gold_kpis
            GROUP BY time_dimension
            ORDER BY time_dimension
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query)
            data = [dict(row._mapping) for row in result.fetchall()]
            
            # Serialize dates
            data = serialize_dates(data)
            
            # Calculate max indices (for frontend navigation)
            max_indices = {}
            for row in data:
                dim = row['time_dimension']
                max_indices[dim] = row['record_count'] - 1  # Zero-based
            
            return {
                "success": True,
                "dimensions": data,
                "max_indices": max_indices,
                "year": 2023
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching metadata: {str(e)}"
        )

# ============================================================================
# AIRLINE PERFORMANCE ENDPOINTS
# ============================================================================
@app.get("/api/v1/airlines/performance")
def get_airline_performance(
    sort_by: str = Query("reliability_index", description="Sort by: reliability_index, delay_performance_rank, cost_efficiency_rank, on_time_performance_pct"),
    limit: int = Query(20, description="Number of airlines to return")
):
    """
    Get comprehensive airline performance metrics
    
    Returns:
        List of airlines with performance, fleet, and cost data
    """
    try:
        # Map sort parameters to database columns
        sort_mapping = {
            "reliability_index": "normalized_reliability_index DESC",
            "delay_performance_rank": "delay_performance_rank ASC",
            "cost_efficiency_rank": "cost_efficiency_rank ASC",
            "on_time_performance_pct": "on_time_performance_pct DESC",
            "total_flights": "total_flights DESC"
        }
        
        order_by = sort_mapping.get(sort_by, "normalized_reliability_index DESC")
        
        query = text(f"""
            SELECT 
                airline,
                total_flights,
                total_cancelled,
                cancellation_rate,
                avg_dep_delay_min,
                avg_arr_delay_min,
                on_time_performance_pct,
                avg_carrier_delay,
                avg_weather_delay,
                avg_nas_delay,
                avg_security_delay,
                avg_last_aircraft_delay,
                carrier_delay_share,
                weather_delay_share,
                avg_aircraft_age,
                total_aircraft_in_fleet,
                most_common_manufacturer,
                most_common_model,
                avg_route_distance,
                num_destinations,
                unique_routes,
                total_delay_cost_usd,
                avg_delay_cost_per_flight,
                delay_performance_rank,
                cost_efficiency_rank,
                normalized_reliability_index
            FROM gold_airline_performance
            WHERE total_flights > 100
            ORDER BY {order_by}
            LIMIT :limit
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query, {'limit': limit})
            rows = result.fetchall()
            
            airlines = []
            for row in rows:
                airline_data = dict(row._mapping)
                # Convert numeric types
                for key, value in airline_data.items():
                    if hasattr(value, 'isoformat'):
                        airline_data[key] = value.isoformat()
                    elif hasattr(value, '__float__'):
                        try:
                            airline_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                airlines.append(airline_data)
            
            return {
                "success": True, 
                "data": airlines,
                "count": len(airlines)
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error fetching airline performance: {str(e)}"
        )

@app.get("/api/v1/airlines/{airline_code}")
def get_airline_detail(
    airline_code: str = Path(..., description="Airline code (e.g., AA, DL, UA)")
):
    """
    Get detailed performance metrics for a specific airline
    """
    try:
        query = text("""
            SELECT 
                airline,
                total_flights,
                total_cancelled,
                cancellation_rate,
                avg_dep_delay_min,
                avg_arr_delay_min,
                on_time_performance_pct,
                avg_carrier_delay,
                avg_weather_delay,
                avg_nas_delay,
                avg_security_delay,
                avg_last_aircraft_delay,
                carrier_delay_share,
                weather_delay_share,
                avg_aircraft_age,
                total_aircraft_in_fleet,
                most_common_manufacturer,
                most_common_model,
                avg_route_distance,
                num_destinations,
                unique_routes,
                total_delay_cost_usd,
                avg_delay_cost_per_flight,
                delay_performance_rank,
                cost_efficiency_rank,
                normalized_reliability_index
            FROM gold_airline_performance
            WHERE airline = :airline_code
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query, {'airline_code': airline_code})
            row = result.fetchone()
            
            if not row:
                raise HTTPException(
                    status_code=404,
                    detail=f"Airline {airline_code} not found"
                )
            
            airline_data = dict(row._mapping)
            # Convert numeric types
            for key, value in airline_data.items():
                if hasattr(value, 'isoformat'):
                    airline_data[key] = value.isoformat()
                elif hasattr(value, '__float__'):
                    try:
                        airline_data[key] = float(value)
                    except (TypeError, ValueError):
                        pass
            
            return {
                "success": True,
                "data": airline_data
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching airline detail: {str(e)}"
        )

@app.get("/api/v1/airlines/fleet/age-analysis")
def get_fleet_age_analysis():
    """
    Get aircraft age analysis across all airlines
    
    Returns aggregated data showing relationship between aircraft age and performance
    """
    try:
        query = text("""
            SELECT 
                airline,
                most_common_manufacturer as manufacturer,
                most_common_model as model,
                avg_aircraft_age as age,
                avg_arr_delay_min as delay,
                total_flights as flights,
                on_time_performance_pct,
                total_aircraft_in_fleet as fleet_size
            FROM gold_airline_performance
            WHERE avg_aircraft_age IS NOT NULL
            AND total_flights > 100
            ORDER BY avg_aircraft_age DESC
        """)
        
        with engine.connect() as conn:
            result = conn.execute(query)
            rows = result.fetchall()
            
            data = []
            for row in rows:
                row_data = dict(row._mapping)
                # Convert numeric types
                for key, value in row_data.items():
                    if hasattr(value, '__float__'):
                        try:
                            row_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                data.append(row_data)
            
            return {
                "success": True,
                "data": data,
                "count": len(data)
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching fleet age analysis: {str(e)}"
        )

@app.get("/api/v1/airlines/fleet/composition")
def get_fleet_composition(
    airline: str = Query(None, description="Filter by specific airline"),
    min_aircraft: int = Query(1, description="Minimum aircraft count to include")
):
    """
    Get detailed fleet composition by airline showing all aircraft families
    Uses gold_fleet_composition table for accurate multi-model fleet data
    """
    try:
        query_str = """
            SELECT 
                airline,
                aircraft_model,
                aircraft_manufacturer,
                aircraft_family,
                aircraft_count,
                total_flights,
                avg_age,
                avg_delay,
                pct_of_airline_fleet,
                rank_in_airline
            FROM gold_fleet_composition
            WHERE aircraft_count >= :min_aircraft
        """
        
        params = {'min_aircraft': min_aircraft}
        
        if airline:
            query_str += " AND airline = :airline"
            params['airline'] = airline
        
        query_str += " ORDER BY airline, aircraft_count DESC"
        
        query = text(query_str)
        
        with engine.connect() as conn:
            result = conn.execute(query, params)
            rows = result.fetchall()
            
            composition = []
            for row in rows:
                row_data = dict(row._mapping)
                
                # Convert numeric types
                for key, value in row_data.items():
                    if hasattr(value, '__float__'):
                        try:
                            row_data[key] = float(value)
                        except (TypeError, ValueError):
                            pass
                
                # Simplify for frontend
                composition_data = {
                    'airline': row_data['airline'],
                    'aircraft_family': row_data['aircraft_family'],
                    'aircraft_model': row_data['aircraft_model'],
                    'manufacturer': row_data['aircraft_manufacturer'],
                    'count': int(row_data['aircraft_count']),
                    'total_flights': int(row_data['total_flights']),
                    'avg_age': round(row_data['avg_age'], 1),
                    'pct_of_fleet': round(row_data['pct_of_airline_fleet'], 1)
                }
                
                composition.append(composition_data)
            
            return {
                "success": True,
                "data": composition,
                "count": len(composition)
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching fleet composition: {str(e)}"
        )

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {
        "success": False,
        "error": "Not Found",
        "detail": str(exc.detail) if hasattr(exc, 'detail') else "Resource not found"
    }

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return {
        "success": False,
        "error": "Internal Server Error",
        "detail": "An unexpected error occurred"
    }

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 70)
    print("🚀 Flight Operations Dashboard API")
    print("=" * 70)
    print(f"📊 Version: 2.0.0")
    print(f"🌐 Running on: http://localhost:8000")
    print(f"📖 API Docs: http://localhost:8000/docs")
    print(f"🔍 Health Check: http://localhost:8000/health")
    print("=" * 70)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True
    )