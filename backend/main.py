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