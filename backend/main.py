from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
import pandas as pd
from typing import Optional, List, Dict
import os
from datetime import datetime

# ============================================================================
# DATABASE CONNECTION
# ============================================================================

from dotenv import load_dotenv
import os

# Load .env from parent directory
load_dotenv(dotenv_path='../.env')

# Then verify it loaded
print(f"DATABASE_URL loaded: {os.getenv('DATABASE_URL', 'NOT FOUND')}")

# Get connection string from environment or use default
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://user:334529@localhost:5432/flight_operations'
)

# Create engine with connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Verify connections before using
    echo=False  # Set to True for SQL debugging
)

def get_db():
    """Get database connection"""
    return engine.connect()

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="Flight Operations API",
    description="Real-time flight operations data and analytics",
    version="1.0.0"
)

origins = [
    "http://localhost",
    "http://localhost:5173", # <-- Allow the Vite development server port
    "http://127.0.0.1:5173", # <-- Allow common loopback address too
    "http://localhost:8000",
]

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/")
def root():
    """API root endpoint"""
    return {
        "message": "Flight Operations API",
        "version": "1.0.0",
        "status": "operational"
    }

@app.get("/health")
def health_check():
    """Health check endpoint with database connectivity test"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database connection failed: {str(e)}")

# ============================================================================
# KPIs ENDPOINT (FIXED)
# ============================================================================

@app.get("/api/v1/kpis")
def get_kpis(
    # 'time_dimension' defaults to None, but the frontend explicitly sends 'all'
    time_dimension: Optional[str] = Query(None, description="Filter by time dimension (daily, weekly, monthly)"),
    limit: int = Query(10, ge=1, le=100, description="Number of records to return")
):
    """
    Get KPIs (Key Performance Indicators).
    
    If time_dimension is 'all', it returns the single latest record across all dimensions.
    """
    try:
        # Start with the base query
        query_parts = ["SELECT * FROM gold_kpis WHERE 1=1"]
        params = {}
        
        # 1. Handle time_dimension filter and the special 'all' case
        # The frontend sends time_dimension='all' to get the single latest aggregate KPI.
        if time_dimension and time_dimension.lower() not in ('all', 'aggregate'):
            query_parts.append("AND time_dimension = :time_dimension")
            params['time_dimension'] = time_dimension
        
        # 2. Ordering and Limiting (always take the most recent record first)
        query_parts.append("ORDER BY period_start_date DESC")
        query_parts.append("LIMIT :limit")
        params['limit'] = limit # The frontend will request limit=1 for the main KPI cards

        final_query = "\n".join(query_parts)
        
        with engine.connect() as conn:
            # Execute the query safely with parameters
            df = pd.read_sql(text(final_query), conn, params=params)
        
        if df.empty:
            return {
                "message": "No KPI data available for the specified filter.",
                "data": []
            }
        
        # Convert dates to strings for JSON serialization
        date_columns = ['period_start_date', 'period_end_date']
        for col in date_columns:
            if col in df.columns:
                df[col] = df[col].astype(str)
        
        return {
            "count": len(df),
            "time_dimension": time_dimension,
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching KPIs: {str(e)}")

# ============================================================================
# AIRPORTS ENDPOINT
# ============================================================================

@app.get("/api/v1/airports")
def get_airports(
    sort_by: str = Query("total_delay_cost_usd", description="Field to sort by"),
    order: str = Query("desc", description="Sort order (asc/desc)"),
    limit: int = Query(20, ge=1, le=100, description="Number of airports to return"),
    hub_category: Optional[str] = Query(None, description="Filter by hub category")
):
    """
    Get airport metrics
    
    Returns performance metrics for airports sorted by specified criteria.
    """
    try:
        # Build query
        query = """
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
            hub_centrality_score,
            delay_rank,
            volume_rank
        FROM gold_airport_metrics
        WHERE 1=1
        """
        
        if hub_category:
            query += f" AND dep_airport_hub_category = '{hub_category}'"
        
        # Validate sort_by to prevent SQL injection
        valid_sort_fields = [
            'total_delay_cost_usd', 'total_flights', 'avg_dep_delay_min',
            'avg_arr_delay_min', 'cancellation_rate', 'delay_rank'
        ]
        if sort_by not in valid_sort_fields:
            sort_by = 'total_delay_cost_usd'
        
        sort_order = 'DESC' if order.lower() == 'desc' else 'ASC'
        query += f" ORDER BY {sort_by} {sort_order} LIMIT {limit}"
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn)
        
        if df.empty:
            return {
                "message": "No airport data available",
                "data": []
            }
        
        return {
            "count": len(df),
            "sort_by": sort_by,
            "order": order,
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching airports: {str(e)}")

# ============================================================================
# AIRPORT DETAIL ENDPOINT
# ============================================================================

@app.get("/api/v1/airports/{airport_code}")
def get_airport_detail(airport_code: str):
    """
    Get detailed metrics for a specific airport
    """
    try:
        query = """
        SELECT * FROM gold_airport_metrics 
        WHERE airport_code = :airport_code
        """
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params={'airport_code': airport_code.upper()})
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"Airport {airport_code} not found")
        
        return df.to_dict('records')[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching airport detail: {str(e)}")

# ============================================================================
# FLIGHTS ENDPOINT (Paginated)
# ============================================================================

@app.get("/api/v1/flights")
def get_flights(
    limit: int = Query(100, ge=1, le=1000, description="Number of flights per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    date: Optional[str] = Query(None, description="Filter by flight date (YYYY-MM-DD)"),
    origin: Optional[str] = Query(None, description="Filter by origin airport code"),
    destination: Optional[str] = Query(None, description="Filter by destination airport code"),
    airline: Optional[str] = Query(None, description="Filter by airline"),
    cancelled_only: bool = Query(False, description="Show only cancelled flights")
):
    """
    Get flight operations data with pagination and filters
    
    Returns detailed flight-level data with optional filtering.
    """
    try:
        # Build query with filters
        query = """
        SELECT 
            flight_id,
            flight_date,
            airline,
            dep_airport_code,
            dep_airport_name,
            arr_airport_code,
            arr_airport_name,
            flight_status,
            was_cancelled,
            dep_delay_min,
            arr_delay_min,
            dep_delay_type,
            primary_delay_cause,
            distance_miles,
            estimated_delay_cost_usd
        FROM gold_flight_operations
        WHERE 1=1
        """
        
        params = {}
        
        if date:
            query += " AND flight_date = :date"
            params['date'] = date
        
        if origin:
            query += " AND dep_airport_code = :origin"
            params['origin'] = origin.upper()
        
        if destination:
            query += " AND arr_airport_code = :destination"
            params['destination'] = destination.upper()
        
        if airline:
            query += " AND airline ILIKE :airline"
            params['airline'] = f"%{airline}%"
        
        if cancelled_only:
            query += " AND was_cancelled = true"
        
        query += " ORDER BY flight_date DESC, dep_delay_min DESC"
        query += f" LIMIT {limit} OFFSET {offset}"
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)
        
        # Get total count for pagination
        count_query = """
        SELECT COUNT(*) as total 
        FROM gold_flight_operations 
        WHERE 1=1
        """
        
        if date:
            count_query += " AND flight_date = :date"
        if origin:
            count_query += " AND dep_airport_code = :origin"
        if destination:
            count_query += " AND arr_airport_code = :destination"
        if airline:
            count_query += " AND airline ILIKE :airline"
        if cancelled_only:
            count_query += " AND was_cancelled = true"
        
        with engine.connect() as conn:
            total_count = pd.read_sql(text(count_query), conn, params=params)['total'][0]
        
        # Convert date columns
        if 'flight_date' in df.columns:
            df['flight_date'] = df['flight_date'].astype(str)
        
        return {
            "total": int(total_count),
            "limit": limit,
            "offset": offset,
            "count": len(df),
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching flights: {str(e)}")

# ============================================================================
# ROUTES ENDPOINT
# ============================================================================

@app.get("/api/v1/routes")
def get_routes(
    limit: int = Query(50, ge=1, le=200, description="Number of routes to return"),
    sort_by: str = Query("total_flights", description="Sort field"),
    order: str = Query("desc", description="Sort order")
):
    """
    Get route network metrics
    
    Returns performance metrics for flight routes.
    """
    try:
        valid_sort = ['total_flights', 'avg_dep_delay_min', 'cancellation_rate', 'cascade_risk_score']
        if sort_by not in valid_sort:
            sort_by = 'total_flights'
        
        sort_order = 'DESC' if order.lower() == 'desc' else 'ASC'
        
        query = f"""
        SELECT * FROM gold_airport_network
        ORDER BY {sort_by} {sort_order}
        LIMIT {limit}
        """
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn)
        
        return {
            "count": len(df),
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching routes: {str(e)}")

# ============================================================================
# AIRLINE PERFORMANCE ENDPOINT
# ============================================================================

@app.get("/api/v1/airlines")
def get_airlines():
    """
    Get airline performance metrics
    
    Returns comparative performance data for all airlines.
    """
    try:
        query = """
        SELECT 
            airline,
            total_flights,
            cancellation_rate,
            avg_dep_delay_min,
            avg_arr_delay_min,
            on_time_performance_pct,
            total_delay_cost_usd,
            delay_performance_rank,
            normalized_reliability_index
        FROM gold_airline_performance
        ORDER BY normalized_reliability_index DESC
        """
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn)
        
        return {
            "count": len(df),
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching airlines: {str(e)}")

# ============================================================================
# WEATHER ANALYSIS ENDPOINT
# ============================================================================

@app.get("/api/v1/weather-impact")
def get_weather_impact(
    airport_code: Optional[str] = Query(None, description="Filter by airport"),
    month: Optional[int] = Query(None, ge=1, le=12, description="Filter by month")
):
    """
    Get weather impact analysis
    
    Returns weather-related delay patterns and correlations.
    """
    try:
        query = """
        SELECT 
            dep_airport_code,
            us_region,
            month,
            weather_condition,
            total_flights,
            avg_delay_min,
            pct_flights_delayed,
            weather_delay_correlation,
            us_weather_risk_category
        FROM gold_weather_impact_analysis
        WHERE 1=1
        """
        
        params = {}
        
        if airport_code:
            query += " AND dep_airport_code = :airport_code"
            params['airport_code'] = airport_code.upper()
        
        if month:
            query += " AND month = :month"
            params['month'] = month
        
        query += " ORDER BY avg_delay_min DESC LIMIT 100"
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)
        
        return {
            "count": len(df),
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching weather impact: {str(e)}")
    
# ============================================================================
# MONTHLY METRICS ENDPOINT (Improved)
# ============================================================================

@app.get("/api/v1/metrics/monthly")
def get_monthly_metrics():
    """
    Get all core performance metrics aggregated by month from the pre-aggregated 
    gold_temporal_patterns table for efficient dashboard loading.
    """
    try:
        # We select the month aggregation level from gold_temporal_patterns 
        # which already contains all necessary KPIs and delay attribution shares.
        query = """
        SELECT 
            time_dimension, -- e.g., '2024-01'
            total_flights,
            avg_arr_delay_min,
            on_time_percentage,
            total_delay_cost_usd,
            carrier_delay_pct,
            weather_delay_pct,
            nas_delay_pct,
            security_delay_pct,
            last_aircraft_delay_pct
        FROM gold_temporal_patterns
        WHERE time_type = 'month'
        ORDER BY time_dimension
        """
        
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn)
        
        if df.empty:
            return {
                "message": "No monthly metrics data available",
                "data": []
            }
        
        return {
            "count": len(df),
            "data": df.to_dict('records')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching monthly metrics: {str(e)}")

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True  # Enable auto-reload during development
    )