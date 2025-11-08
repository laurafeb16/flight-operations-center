import pandas as pd
import sqlalchemy
from sqlalchemy import create_engine, MetaData, Table, text
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import NoSuchTableError
from datetime import datetime
import numpy as np
import os

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql+psycopg2://postgres:334529@localhost:5432/flights'
)

# Create engine for PostgreSQL
engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    pool_pre_ping=True
)

print("Connected to PostgreSQL database.")

def drop_table_if_exists(table_name):
    """Safely drops a table using CASCADE to handle dependencies."""
    
    with engine.connect() as connection:
        try:
            connection.execute(text(f"DROP TABLE IF EXISTS {table_name} CASCADE"))
            connection.commit()
            print(f"Dropped existing table: {table_name}")
        except Exception as e:
            print(f"Error dropping {table_name}: {e}")
            raise

def create_gold_flight_operations():
    """Create master operational dataset with enriched business logic, processed in chunks."""
    
    # PostgreSQL-compatible query
    query = """
    WITH flight_base AS (
        SELECT
            TO_CHAR(f.flight_date, 'YYYY-MM-DD') || '_' || f.airline || '_' || f.dep_airport || '_' || f.arr_airport || '_' || COALESCE(f.tail_number, 'UNKNOWN') AS flight_id,
            TO_CHAR(f.flight_date, 'YYYY-MM-DD') AS flight_date,
            f.day_of_week,
            CASE f.day_of_week
                WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday' WHEN 3 THEN 'Wednesday'
                WHEN 4 THEN 'Thursday' WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday'
                WHEN 7 THEN 'Sunday' ELSE COALESCE(f.day_of_week::TEXT, 'None')
            END AS day_name,
            EXTRACT(WEEK FROM f.flight_date)::INT AS week_of_year,
            EXTRACT(MONTH FROM f.flight_date)::INT AS month,
            ((EXTRACT(MONTH FROM f.flight_date)::INT - 1) / 3 + 1)::INT AS quarter,
            CASE WHEN f.day_of_week IN (6,7) THEN 1 ELSE 0 END AS is_weekend,
            CASE WHEN TO_CHAR(f.flight_date, 'YYYY-MM-DD') IN (
                '2023-01-02','2023-01-16','2023-02-20','2023-05-29','2023-06-19',
                '2023-07-04','2023-09-04','2023-10-09','2023-11-10','2023-11-23','2023-12-25'
            ) THEN 1 ELSE 0 END AS is_holiday,
            f.airline, f.tail_number, f.manufacturer AS aircraft_manufacturer, f.model AS aircraft_model,
            f.aircraft_age::INT AS aircraft_age,
            CASE 
                WHEN COALESCE(f.aircraft_age::NUMERIC,9999)<5 THEN 'New (<5yr)'
                WHEN COALESCE(f.aircraft_age::NUMERIC,9999) BETWEEN 5 AND 15 THEN 'Mid (5-15yr)'
                WHEN COALESCE(f.aircraft_age::NUMERIC,9999)>=15 THEN 'Old (>15yr)'
                ELSE 'Unknown' END AS aircraft_age_category,
            f.dep_airport AS dep_airport_code,
            a_dep.airport AS dep_airport_name,
            
            -- US Hub classification
            CASE 
                WHEN f.dep_airport IN ('ATL', 'DFW', 'DEN', 'ORD', 'LAX') THEN 'Major Hub'
                WHEN f.dep_airport IN ('JFK', 'SFO', 'CLT', 'LAS', 'MIA', 'SEA') THEN 'Secondary Hub'
                WHEN f.dep_airport IN ('MSP', 'DTW', 'PHX', 'BOS', 'IAH') THEN 'Regional Hub'
                ELSE 'Non-Hub'
            END AS dep_airport_hub_category,

            COALESCE(a_dep.city,f.dep_city_name) AS dep_city_name,
            COALESCE(a_dep.state,f.dep_state_name,'Unknown') AS dep_state,
            a_dep.latitude::REAL AS dep_latitude, a_dep.longitude::REAL AS dep_longitude,
            
            -- Region-to-Region analysis
            CASE 
                WHEN a_dep.STATE IN ('CA', 'OR', 'WA', 'NV', 'AZ') THEN 'West'
                WHEN a_dep.STATE IN ('TX', 'OK', 'LA', 'AR', 'NM') THEN 'Southwest'
                WHEN a_dep.STATE IN ('IL', 'MI', 'OH', 'IN', 'WI', 'MN') THEN 'Midwest'
                WHEN a_dep.STATE IN ('NY', 'NJ', 'PA', 'MA', 'CT') THEN 'Northeast'
                WHEN a_dep.STATE IN ('FL', 'GA', 'AL', 'SC', 'NC', 'TN') THEN 'Southeast'
                ELSE 'Other'
            END AS dep_region,
            
            f.dep_time_label AS dep_time_category,
            CASE f.dep_time_label
                WHEN 'Morning' THEN 1
                WHEN 'Afternoon' THEN 2  
                WHEN 'Evening' THEN 3
                WHEN 'Night' THEN 4
                ELSE 0
            END AS dep_time_category_numeric,
            f.arr_airport AS arr_airport_code, a_arr.airport AS arr_airport_name,
            COALESCE(a_arr.city,f.arr_city_name) AS arr_city_name,
            COALESCE(a_arr.state,f.arr_state_name,'Unknown') AS arr_state,
            a_arr.latitude::REAL AS arr_latitude, a_arr.longitude::REAL AS arr_longitude,

            CASE 
                WHEN a_arr.STATE IN ('CA', 'OR', 'WA', 'NV', 'AZ') THEN 'West'
                WHEN a_arr.STATE IN ('TX', 'OK', 'LA', 'AR', 'NM') THEN 'Southwest'
                WHEN a_arr.STATE IN ('IL', 'MI', 'OH', 'IN', 'WI', 'MN') THEN 'Midwest'
                WHEN a_arr.STATE IN ('NY', 'NJ', 'PA', 'MA', 'CT') THEN 'Northeast'
                WHEN a_arr.STATE IN ('FL', 'GA', 'AL', 'SC', 'NC', 'TN') THEN 'Southeast'
                ELSE 'Other'
            END AS arr_region,

            -- US-Specific Geographic Context
            CASE 
                WHEN a_dep.STATE = a_arr.STATE THEN 'Intra-State'
                ELSE 'Inter-State'
            END AS flight_scope,

            CASE 
                WHEN COALESCE(f.cancelled, FALSE) THEN 'Cancelled'
                WHEN COALESCE(f.diverted, FALSE) THEN 'Diverted'
                ELSE 'Completed'
            END AS flight_status,
            COALESCE(f.cancelled, FALSE) AS was_cancelled,
            COALESCE(f.diverted, FALSE) AS was_diverted,

            f.flight_duration::INT AS scheduled_duration_min,
            CASE WHEN COALESCE(f.cancelled, FALSE) THEN NULL
                ELSE (f.flight_duration::INT + COALESCE(f.arr_delay::INT,0)) END AS actual_duration_min,

            ROUND( (6371*2*ASIN(SQRT(POWER(SIN(RADIANS(a_arr.latitude::REAL-a_dep.latitude::REAL)/2),2)
                + COS(RADIANS(a_dep.latitude::REAL))*COS(RADIANS(a_arr.latitude::REAL))
                *POWER(SIN(RADIANS(a_arr.longitude::REAL-a_dep.longitude::REAL)/2),2)))) *0.621371)::INT AS distance_miles,
            CASE
                WHEN f.distance_type ILIKE '%Long Haul%' THEN 'Long Haul'
                WHEN f.distance_type ILIKE '%Medium Haul%' THEN 'Medium Haul'
                WHEN f.distance_type ILIKE '%Short Haul%' THEN 'Short Haul'
                ELSE NULL END AS distance_category,
            COALESCE(f.dep_delay::INT,0) AS dep_delay_min,
            COALESCE(f.arr_delay::INT,0) AS arr_delay_min,
            CASE WHEN COALESCE(f.dep_delay::INT,0)<=0 THEN 'No Departure Delay'
                WHEN COALESCE(f.dep_delay::INT,0) BETWEEN 1 AND 15 THEN 'Low <15min'
                WHEN COALESCE(f.dep_delay::INT,0) BETWEEN 16 AND 60 THEN 'Medium 16-60min'
                WHEN COALESCE(f.dep_delay::INT,0)>60 THEN 'High >60min'
                ELSE 'Unknown' END AS dep_delay_type,
            CASE WHEN COALESCE(f.arr_delay::INT,0)<=0 THEN 'No Arrival Delay'
                WHEN COALESCE(f.arr_delay::INT,0) BETWEEN 1 AND 15 THEN 'Low <15min'
                WHEN COALESCE(f.arr_delay::INT,0) BETWEEN 16 AND 60 THEN 'Medium 16-60min'
                WHEN COALESCE(f.arr_delay::INT,0)>60 THEN 'High >60min'
                ELSE 'Unknown' END AS arr_delay_type,
            CASE 
                WHEN GREATEST(COALESCE(f.arr_delay::INT,0),COALESCE(f.dep_delay::INT,0))<=15 THEN 'On-Time'
                WHEN GREATEST(COALESCE(f.arr_delay::INT,0),COALESCE(f.dep_delay::INT,0)) BETWEEN 16 AND 30 THEN 'Minor (<30min)'
                WHEN GREATEST(COALESCE(f.arr_delay::INT,0),COALESCE(f.dep_delay::INT,0)) BETWEEN 31 AND 60 THEN 'Moderate (30-60min)'
                ELSE 'Severe (>60min)' END AS overall_delay_severity,
            CASE
                    WHEN COALESCE(f.delay_carrier, 0) = 0 
                    AND COALESCE(f.delay_weather, 0) = 0 
                    AND COALESCE(f.delay_nas, 0) = 0 
                    AND COALESCE(f.delay_security, 0) = 0 
                    AND COALESCE(f.delay_last_aircraft, 0) = 0 
                    THEN 'None'
                    
                    WHEN COALESCE(f.Delay_Carrier, 0) >= COALESCE(f.Delay_Weather, 0) 
                    AND COALESCE(f.Delay_Carrier, 0) >= COALESCE(f.Delay_NAS, 0) 
                    AND COALESCE(f.Delay_Carrier, 0) >= COALESCE(f.Delay_Security, 0) 
                    AND COALESCE(f.Delay_Carrier, 0) >= COALESCE(f.Delay_Last_Aircraft, 0) 
                    THEN 'Carrier'
                    
                    WHEN COALESCE(f.Delay_Weather, 0) > COALESCE(f.Delay_Carrier, 0) 
                    AND COALESCE(f.Delay_Weather, 0) >= COALESCE(f.Delay_NAS, 0) 
                    AND COALESCE(f.Delay_Weather, 0) >= COALESCE(f.Delay_Security, 0) 
                    AND COALESCE(f.Delay_Weather, 0) >= COALESCE(f.Delay_Last_Aircraft, 0) 
                    THEN 'Weather'
                    
                    WHEN COALESCE(f.Delay_NAS, 0) > COALESCE(f.Delay_Carrier, 0) 
                    AND COALESCE(f.Delay_NAS, 0) > COALESCE(f.Delay_Weather, 0) 
                    AND COALESCE(f.Delay_NAS, 0) >= COALESCE(f.Delay_Security, 0) 
                    AND COALESCE(f.Delay_NAS, 0) >= COALESCE(f.Delay_Last_Aircraft, 0) 
                    THEN 'NAS'
                    
                    WHEN COALESCE(f.Delay_Security, 0) > COALESCE(f.Delay_Carrier, 0) 
                    AND COALESCE(f.Delay_Security, 0) > COALESCE(f.Delay_Weather, 0) 
                    AND COALESCE(f.Delay_Security, 0) > COALESCE(f.Delay_NAS, 0) 
                    AND COALESCE(f.Delay_Security, 0) >= COALESCE(f.Delay_Last_Aircraft, 0) 
                    THEN 'Security'
                    
                    WHEN COALESCE(f.Delay_Last_Aircraft, 0) > COALESCE(f.Delay_Carrier, 0) 
                    AND COALESCE(f.Delay_Last_Aircraft, 0) > COALESCE(f.Delay_Weather, 0) 
                    AND COALESCE(f.Delay_Last_Aircraft, 0) > COALESCE(f.Delay_NAS, 0) 
                    AND COALESCE(f.Delay_Last_Aircraft, 0) > COALESCE(f.Delay_Security, 0) 
                    THEN 'LastAircraft'
                    
                    ELSE 'None'
                END AS primary_delay_cause,
            w_dep.tavg::REAL AS dep_weather_tavg, w_dep.prcp::REAL AS dep_weather_prcp, 
            w_dep.snow::REAL AS dep_weather_snow, w_dep.wspd::REAL AS dep_weather_wspd,
            CASE
                    WHEN w_dep.prcp::REAL = 0 AND w_dep.wspd::REAL < 20 THEN 'Clear'
                    WHEN w_dep.prcp::REAL > 0 AND w_dep.prcp::REAL <= 5 THEN 'Rain'
                    WHEN w_dep.prcp::REAL > 5 AND w_dep.prcp::REAL <= 20 THEN 'Heavy Rain'
                    WHEN w_dep.snow::REAL > 0 THEN 'Snow'
                    WHEN w_dep.wspd::REAL >= 20 AND w_dep.wspd::REAL < 40 THEN 'Windy'
                    WHEN w_dep.wspd::REAL >= 40 THEN 'High Wind'
                    ELSE 'Unknown'
                END AS dep_weather_condition,
            w_arr.tavg::REAL AS arr_weather_tavg, w_arr.prcp::REAL AS arr_weather_prcp, 
            w_arr.snow::REAL AS arr_weather_snow, w_arr.wspd::REAL AS arr_weather_wspd,
            CASE
                    WHEN w_arr.prcp::REAL = 0 AND w_arr.wspd::REAL < 20 THEN 'Clear'
                    WHEN w_arr.prcp::REAL > 0 AND w_arr.prcp::REAL <= 5 THEN 'Rain'
                    WHEN w_arr.prcp::REAL > 5 AND w_arr.prcp::REAL <= 20 THEN 'Heavy Rain'
                    WHEN w_arr.snow::REAL > 0 THEN 'Snow'
                    WHEN w_arr.wspd::REAL >= 20 AND w_arr.wspd::REAL < 40 THEN 'Windy'
                    WHEN w_arr.wspd::REAL >= 40 THEN 'High Wind'
                    ELSE 'Unknown'
                END AS arr_weather_condition,
            COALESCE(f.delay_carrier,0)::INT AS delay_carrier_min,
            COALESCE(f.delay_weather,0)::INT AS delay_weather_min,
            COALESCE(f.delay_nas,0)::INT AS delay_nas_min,
            COALESCE(f.delay_security,0)::INT AS delay_security_min,
            COALESCE(f.delay_last_aircraft,0)::INT AS delay_last_aircraft_min,
            CASE
                WHEN LOWER(COALESCE(f.model,'')) LIKE '737%' THEN 160
                WHEN LOWER(COALESCE(f.model,'')) LIKE 'a320%' THEN 150
                WHEN LOWER(COALESCE(f.model,'')) LIKE 'a321%' THEN 185
                WHEN LOWER(COALESCE(f.model,'')) LIKE 'crj%' THEN 70
                ELSE 120 END AS estimated_passengers
        FROM silver_us_flights f
        LEFT JOIN airports a_dep ON f.dep_airport = a_dep.iata_code
        LEFT JOIN airports a_arr ON f.arr_airport = a_arr.iata_code
        LEFT JOIN weather_meteo_by_airport w_dep ON f.dep_airport = w_dep.airport_id
            AND TO_CHAR(f.flight_date, 'YYYY-MM-DD') = TO_CHAR(w_dep.time, 'YYYY-MM-DD')
        LEFT JOIN weather_meteo_by_airport w_arr ON f.arr_airport = w_arr.airport_id
            AND TO_CHAR(f.flight_date, 'YYYY-MM-DD') = TO_CHAR(w_arr.time, 'YYYY-MM-DD')
    )
    SELECT *,
        CASE WHEN arr_delay_min<=0 THEN 0.0
                WHEN arr_delay_min<=60 THEN arr_delay_min::REAL*90.0
                ELSE (arr_delay_min::REAL*90.0)+(estimated_passengers::REAL*200.0)
        END AS estimated_delay_cost_usd
    FROM flight_base
    """

    drop_table_if_exists('gold_flight_operations')
    
    chunk_size = 100000
    total_rows_processed = 0
    
    print(f"Creating gold_flight_operations with proper data joins. Chunk size: {chunk_size:,} rows...")
    
    # Use a raw connection for chunked reading (fixes SQLAlchemy 2.0 issue)
    with engine.connect() as read_conn:
        # Iterate through chunks using the connection directly
        for i, chunk_df in enumerate(pd.read_sql_query(query, con=read_conn, chunksize=chunk_size)):
            if chunk_df.empty:
                continue 

            if_exists_mode = 'replace' if i == 0 else 'append'
            
            # Write chunk using a separate connection
            with engine.connect() as write_conn:
                chunk_df.to_sql(
                    'gold_flight_operations', 
                    con=write_conn, 
                    if_exists=if_exists_mode, 
                    index=False
                )
                write_conn.commit()
            
            total_rows_processed += len(chunk_df)
            if total_rows_processed % 500000 == 0:
                print(f"  Processed {total_rows_processed:,} rows...")

    print(f"Finished writing {total_rows_processed:,} rows. Applying indexes...")
    
    # Create indexes (PostgreSQL syntax)
    index_sql = """
    CREATE INDEX IF NOT EXISTS idx_dep_airport ON gold_flight_operations (dep_airport_code);
    CREATE INDEX IF NOT EXISTS idx_arr_airport ON gold_flight_operations (arr_airport_code);
    CREATE INDEX IF NOT EXISTS idx_airline ON gold_flight_operations (airline);
    CREATE INDEX IF NOT EXISTS idx_network ON gold_flight_operations (dep_airport_code, arr_airport_code);
    CREATE INDEX IF NOT EXISTS idx_flight_date ON gold_flight_operations (flight_date);
    """
    
    with engine.connect() as index_conn:
        for stmt in [s.strip() for s in index_sql.split(';') if s.strip()]:
            index_conn.execute(text(stmt))
            print(f"  -> Executed: {stmt.split('(')[0].strip()}")
        index_conn.commit()
    
    with engine.connect() as count_conn:
        final_count = pd.read_sql("SELECT COUNT(*) as count FROM gold_flight_operations", con=count_conn).iloc[0]['count']
        
    print(f"Created gold_flight_operations with {final_count:,} rows. Indexing complete.")

def create_gold_airport_metrics():
    """Create airport-level aggregated performance metrics"""
    
    query = """
    WITH airport_events AS (
        SELECT 
            f.dep_airport_code as airport_code,
            1 as is_departure,
            0 as is_arrival,
            f.dep_delay_min,
            f.arr_delay_min,
            f.was_cancelled,
            f.delay_carrier_min,
            f.delay_weather_min,
            f.delay_nas_min,
            f.delay_security_min,
            f.delay_last_aircraft_min,
            f.estimated_delay_cost_usd,
            f.flight_date,
            f.dep_weather_prcp,
            f.dep_weather_snow,
            f.dep_weather_wspd,
            f.dep_weather_tavg
        FROM gold_flight_operations f
        WHERE f.dep_airport_code IS NOT NULL
        
        UNION ALL
        
        SELECT 
            f.arr_airport_code as airport_code,
            0 as is_departure,
            1 as is_arrival,
            f.dep_delay_min,
            f.arr_delay_min,
            f.was_cancelled,
            f.delay_carrier_min,
            f.delay_weather_min,
            f.delay_nas_min,
            f.delay_security_min,
            f.delay_last_aircraft_min,
            f.estimated_delay_cost_usd,
            f.flight_date,
            f.arr_weather_prcp,
            f.arr_weather_snow,
            f.arr_weather_wspd,
            f.arr_weather_tavg
        FROM gold_flight_operations f
        WHERE f.arr_airport_code IS NOT NULL
    ),
    airport_stats AS (
        SELECT 
            ae.airport_code,
            ap.AIRPORT as airport_name,
            ap.CITY as city,
            ap.STATE as state,
            ap.LATITUDE as latitude,
            ap.LONGITUDE as longitude,
            
            SUM(ae.is_departure) as total_departures,
            SUM(ae.is_arrival) as total_arrivals,
            COUNT(*) as total_flights,
            COUNT(DISTINCT ae.flight_date) as days_operating,
            
            AVG(CASE WHEN ae.is_departure = 1 THEN ae.dep_delay_min END) as avg_dep_delay_min,
            AVG(CASE WHEN ae.is_arrival = 1 THEN ae.arr_delay_min END) as avg_arr_delay_min,
            
            AVG(CASE WHEN ae.is_departure = 1 AND ae.dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            AVG(CASE WHEN ae.is_arrival = 1 AND ae.arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            
            AVG(CASE WHEN ae.is_departure = 1 AND ae.was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(ae.delay_carrier_min) as avg_carrier_delay,
            AVG(ae.delay_weather_min) as avg_weather_delay,
            AVG(ae.delay_nas_min) as avg_nas_delay,
            AVG(ae.delay_security_min) as avg_security_delay,
            AVG(ae.delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            AVG(ae.dep_weather_prcp) as avg_weather_prcp,
            AVG(ae.dep_weather_snow) as avg_weather_snow,
            AVG(ae.dep_weather_wspd) as avg_weather_wspd,
            AVG(ae.dep_weather_tavg) as avg_weather_tavg,
            
            SUM(ae.estimated_delay_cost_usd) as total_delay_cost_usd
            
        FROM airport_events ae
        JOIN airports ap ON ae.airport_code = ap.IATA_CODE
        GROUP BY ae.airport_code, ap.AIRPORT, ap.CITY, ap.STATE, ap.LATITUDE, ap.LONGITUDE
    ),
    daily_patterns AS (
        SELECT 
            airport_code,
            CASE EXTRACT(DOW FROM flight_date::DATE)
                WHEN 0 THEN 'Sunday'
                WHEN 1 THEN 'Monday'
                WHEN 2 THEN 'Tuesday' 
                WHEN 3 THEN 'Wednesday'
                WHEN 4 THEN 'Thursday'
                WHEN 5 THEN 'Friday'
                WHEN 6 THEN 'Saturday'
            END as day_name,
            COUNT(*) as daily_flights
        FROM airport_events 
        WHERE is_departure = 1
        GROUP BY airport_code, day_name
    ),
    busiest_days AS (
        SELECT DISTINCT ON (airport_code)
            airport_code,
            day_name as busiest_day_of_week
        FROM daily_patterns
        ORDER BY airport_code, daily_flights DESC
    )
    SELECT 
        ast.airport_code,
        ast.airport_name,
        ast.city,
        ast.state,
        ast.latitude,
        ast.longitude,
        ast.total_departures,
        ast.total_arrivals,
        ast.total_flights,
        ast.total_departures::FLOAT / ast.days_operating as avg_daily_departures,
        (SELECT MAX(daily_count) FROM (
            SELECT airport_code, COUNT(*) as daily_count 
            FROM airport_events 
            WHERE is_departure = 1 
            GROUP BY airport_code, flight_date
        ) sub WHERE sub.airport_code = ast.airport_code) as peak_daily_departures,
        bd.busiest_day_of_week,
        
        ast.avg_dep_delay_min,
        ast.avg_arr_delay_min,
        ast.pct_on_time_departures,
        ast.pct_on_time_arrivals,
        ast.cancellation_rate,
        
        ast.avg_carrier_delay,
        ast.avg_weather_delay,
        ast.avg_nas_delay,
        ast.avg_security_delay,
        ast.avg_last_aircraft_delay,
        
        ast.avg_weather_prcp,
        ast.avg_weather_snow,
        ast.avg_weather_wspd,
        
        CASE 
            WHEN ast.avg_weather_delay > 0 AND ast.avg_weather_prcp > 0 THEN 
                (ast.avg_weather_delay / NULLIF((ast.avg_carrier_delay + ast.avg_weather_delay + ast.avg_nas_delay + ast.avg_security_delay + ast.avg_last_aircraft_delay), 0)) * 100
            ELSE 0 
        END as weather_delay_correlation,
        
        (ast.total_flights * 1.0 / (SELECT MAX(total_flights) FROM airport_stats)) as hub_centrality_score,
        ast.total_flights as connection_capacity,
        30.0 as avg_connection_buffer_min,
        
        ast.total_delay_cost_usd,
        ast.total_delay_cost_usd * 365.0 / ast.days_operating as estimated_annual_loss,
        
        RANK() OVER (ORDER BY ast.avg_arr_delay_min DESC) as delay_rank,
        RANK() OVER (ORDER BY ast.cancellation_rate DESC) as cancellation_rank,
        RANK() OVER (ORDER BY ast.total_flights DESC) as volume_rank,
        
        NOW() as created_at,
        NOW() as updated_at
        
    FROM airport_stats ast
    LEFT JOIN busiest_days bd ON ast.airport_code = bd.airport_code
    WHERE ast.total_flights > 0
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_airport_metrics', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_airport_metrics with {len(df)} rows")

def create_gold_airport_network():
    """Create network graph edges between airports"""
    
    query = """
    WITH route_stats AS (
        SELECT 
            f.dep_airport_code || '_' || f.arr_airport_code as route_id,
            f.dep_airport_code as origin_airport,
            f.arr_airport_code as destination_airport,
            
            COUNT(*) as total_flights,
            COUNT(*) * 1.0 / 365.0 as avg_flights_per_day,
            COUNT(*) * 1.0 / 52.0 as avg_flights_per_week,
            
            COUNT(DISTINCT f.airline) as airlines_count,
            STRING_AGG(DISTINCT f.airline, ', ') as airlines_operating,
            MODE() WITHIN GROUP (ORDER BY f.airline) as most_common_airline, 
            MODE() WITHIN GROUP (ORDER BY f.aircraft_model) as most_common_aircraft_model,
            
            AVG(f.aircraft_age) as avg_aircraft_age,
            
            AVG(f.dep_delay_min) as avg_dep_delay_min,
            AVG(f.arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN f.arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_percentage,
            AVG(CASE WHEN f.was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(f.distance_miles::REAL) as distance_miles,
            AVG(f.actual_duration_min) as avg_flight_duration_min,
            CASE 
                WHEN AVG(f.distance_miles::REAL) < 500 THEN 'Short-Haul'
                WHEN AVG(f.distance_miles::REAL) <= 1500 THEN 'Medium-Haul'
                ELSE 'Long-Haul'
            END as route_category,
            
            AVG(f.dep_weather_prcp) as avg_origin_weather_prcp,
            AVG(f.arr_weather_prcp) as avg_dest_weather_prcp,
            
            CASE 
                WHEN (AVG(COALESCE(f.delay_carrier_min, 0)) + AVG(COALESCE(f.delay_weather_min, 0)) + 
                      AVG(COALESCE(f.delay_nas_min, 0)) + AVG(COALESCE(f.delay_security_min, 0)) + 
                      AVG(COALESCE(f.delay_last_aircraft_min, 0))) > 0 THEN 
                    (AVG(COALESCE(f.delay_weather_min, 0)) / 
                     (AVG(COALESCE(f.delay_carrier_min, 0)) + AVG(COALESCE(f.delay_weather_min, 0)) + 
                      AVG(COALESCE(f.delay_nas_min, 0)) + AVG(COALESCE(f.delay_security_min, 0)) + 
                      AVG(COALESCE(f.delay_last_aircraft_min, 0)))) * 100
                ELSE 0
            END as weather_delay_contribution
            
        FROM gold_flight_operations f
        WHERE f.was_cancelled = FALSE
        GROUP BY f.dep_airport_code, f.arr_airport_code
    ),
    max_flights AS (
        SELECT MAX(total_flights) as max_total_flights FROM route_stats
    )
    SELECT 
        route_id,
        origin_airport,
        destination_airport,
        total_flights,
        avg_flights_per_day,
        avg_flights_per_week,
        airlines_operating,
        most_common_airline,
        most_common_aircraft_model,
        avg_aircraft_age,
        avg_dep_delay_min,
        avg_arr_delay_min,
        on_time_percentage,
        cancellation_rate,
        distance_miles,
        avg_flight_duration_min,
        route_category,
        
        avg_origin_weather_prcp,
        avg_dest_weather_prcp,
        weather_delay_contribution,
        
        (total_flights * 1.0 / (SELECT max_total_flights FROM max_flights) * 
         (1 - (on_time_percentage / 100)) * 0.6) as cascade_risk_score,
        
        (on_time_percentage / 100) * (1 - (cancellation_rate / 100)) as profitability_index,
        
        NOW() as created_at
        
    FROM route_stats
    WHERE total_flights >= 1
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_airport_network', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_airport_network with {len(df)} rows")

def create_gold_airline_performance():
    """Create airline-level aggregated metrics"""
    
    query = """
    WITH airline_stats AS (
        SELECT 
            airline,
            COUNT(*) as total_flights,
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancelled,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_performance_pct,
            
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            AVG(aircraft_age) as avg_aircraft_age,
            COUNT(DISTINCT tail_number) as total_aircraft_in_fleet,
            MODE() WITHIN GROUP (ORDER BY aircraft_manufacturer) as most_common_manufacturer,
            MODE() WITHIN GROUP (ORDER BY aircraft_model) as most_common_model,
            
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd
            
        FROM gold_flight_operations
        GROUP BY airline
    ),
    ranked_airlines AS (
        SELECT 
            *,
            total_delay_cost_usd * 1.0 / total_flights as cost_per_flight,
            RANK() OVER (ORDER BY avg_arr_delay_min ASC) as delay_performance_rank,
            RANK() OVER (ORDER BY (total_delay_cost_usd * 1.0 / total_flights) ASC) as cost_efficiency_rank
        FROM airline_stats
    )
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
        avg_aircraft_age,
        total_aircraft_in_fleet,
        most_common_manufacturer,
        most_common_model,
        total_delay_cost_usd,
        cost_per_flight,
        delay_performance_rank,
        cost_efficiency_rank,
        NOW() as created_at
    FROM ranked_airlines
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_airline_performance', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_airline_performance with {len(df)} rows")

def create_gold_temporal_patterns():
    """Create time-based aggregations for trend analysis"""
    
    query = """
    WITH weekly_stats AS (
        SELECT 
            TO_CHAR(flight_date::DATE, 'IYYY') || '-W' || TO_CHAR(flight_date::DATE, 'IW') as time_dimension,
            'week' as time_type,
            EXTRACT(YEAR FROM flight_date::DATE)::INTEGER as year,
            EXTRACT(WEEK FROM flight_date::DATE)::INTEGER as period_number,
            
            COUNT(*) as total_flights,
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancelled,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_percentage,
            
            CASE 
                WHEN SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min) = 0 THEN 0
                ELSE SUM(delay_carrier_min) * 100.0 / SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min)
            END as carrier_delay_pct,
            CASE 
                WHEN SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min) = 0 THEN 0
                ELSE SUM(delay_weather_min) * 100.0 / SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min)
            END as weather_delay_pct,
            CASE 
                WHEN SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min) = 0 THEN 0
                ELSE SUM(delay_nas_min) * 100.0 / SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min)
            END as nas_delay_pct,
            CASE 
                WHEN SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min) = 0 THEN 0
                ELSE SUM(delay_security_min) * 100.0 / SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min)
            END as security_delay_pct,
            CASE 
                WHEN SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min) = 0 THEN 0
                ELSE SUM(delay_last_aircraft_min) * 100.0 / SUM(delay_carrier_min + delay_weather_min + delay_nas_min + delay_security_min + delay_last_aircraft_min)
            END as last_aircraft_delay_pct,
            
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd
            
        FROM gold_flight_operations
        GROUP BY year, period_number
    ),
    with_trends AS (
        SELECT 
            *,
            LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number) as prev_period_delay,
            CASE 
                WHEN LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number) IS NULL THEN 'Baseline'
                WHEN avg_arr_delay_min < LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number) * 0.95 THEN 'Improving'
                WHEN avg_arr_delay_min > LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number) * 1.05 THEN 'Worsening'
                ELSE 'Stable'
            END as delay_trend,
            CASE 
                WHEN LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number) IS NULL THEN 0
                ELSE ((avg_arr_delay_min - LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number)) * 100.0 / LAG(avg_arr_delay_min) OVER (ORDER BY year, period_number))
            END as delay_change_pct
        FROM weekly_stats
    )
    SELECT 
        time_dimension,
        time_type,
        year,
        period_number,
        total_flights,
        total_cancelled,
        cancellation_rate,
        avg_dep_delay_min,
        avg_arr_delay_min,
        on_time_percentage,
        carrier_delay_pct,
        weather_delay_pct,
        nas_delay_pct,
        security_delay_pct,
        last_aircraft_delay_pct,
        total_delay_cost_usd,
        delay_trend,
        delay_change_pct,
        NOW() as created_at
    FROM with_trends
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_temporal_patterns', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_temporal_patterns with {len(df)} rows")

def create_gold_kpis():
    """Create high-level KPIs table"""
    
    query = """
    SELECT
        COUNT(*) as total_flights,
        SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
        AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
        AVG(arr_delay_min) as avg_arrival_delay_min,
        AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
        SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
        COUNT(DISTINCT airline) as total_airlines,
        COUNT(DISTINCT dep_airport_code) as total_airports,
        COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
        NOW() as created_at
    FROM gold_flight_operations
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_kpis', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_kpis with {len(df)} rows")

def gold_aggregation():
    """Execute all gold table creation functions"""
    print("Creating Gold layer tables...")
    
    #create_gold_flight_operations()
    create_gold_airport_metrics()
    create_gold_airport_network()
    create_gold_airline_performance()
    create_gold_temporal_patterns()
    create_gold_kpis()
    
    print("All Gold layer tables created successfully!")
    
    # Verification block
    print("\n" + "="*80)
    print("GOLD LAYER VERIFICATION - TABLE SUMMARY")
    print("="*80)
    
    tables = [
        'gold_flight_operations',
        'gold_airport_metrics', 
        'gold_airport_network',
        'gold_airline_performance',
        'gold_temporal_patterns',
        'gold_kpis'
    ]
    
    with engine.connect() as connection:
        for table in tables:
            print(f"\nTable: {table}")
            print("-" * 60)
            
            try:
                df_sample = pd.read_sql(f"SELECT * FROM {table} LIMIT 5", connection)
                count_result = pd.read_sql(f"SELECT COUNT(*) as count FROM {table}", connection)
                total_rows = count_result.iloc[0]['count']
                total_columns = len(df_sample.columns)
                
                print(f"Shape: ({total_rows:,} rows, {total_columns} columns)")
                print(f"Columns: {list(df_sample.columns)}")
                print(f"\nFirst 5 rows:")
                print(df_sample.to_string(index=False))
                
            except Exception as e:
                print(f"Error reading {table}: {e}")
                
            print("-" * 60)

if __name__ == "__main__":
    gold_aggregation()