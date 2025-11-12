import pandas as pd
import sqlalchemy
from sqlalchemy import create_engine, MetaData, Table, text
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import NoSuchTableError, SQLAlchemyError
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
    raw_conn = engine.raw_connection()
    try:
        for i, chunk_df in enumerate(pd.read_sql_query(query, con=raw_conn, chunksize=chunk_size)):
            if chunk_df.empty:
                continue

            if_exists_mode = 'replace' if i == 0 else 'append'
            with engine.begin() as write_conn:
                chunk_df.to_sql('gold_flight_operations', con=write_conn, if_exists=if_exists_mode, index=False)

            total_rows_processed += len(chunk_df)
            if total_rows_processed % 500000 == 0:
                print(f"  Processed {total_rows_processed:,} rows...")

    finally:
        raw_conn.close()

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
            f.dep_airport_code AS airport_code,
            1 AS is_departure,
            0 AS is_arrival,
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
            f.dep_weather_tavg,
            f.arr_airport_code AS destination_code
        FROM gold_flight_operations f
        WHERE f.dep_airport_code IS NOT NULL

        UNION ALL

        SELECT 
            f.arr_airport_code AS airport_code,
            0 AS is_departure,
            1 AS is_arrival,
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
            f.arr_weather_tavg,
            f.dep_airport_code AS destination_code
        FROM gold_flight_operations f
        WHERE f.arr_airport_code IS NOT NULL
    ),

    airport_stats AS (
        SELECT 
            ae.airport_code,
            ap.airport AS airport_name,
            ap.city,
            ap.state,
            ap.latitude,
            ap.longitude,

            SUM(ae.is_departure) AS total_departures,
            SUM(ae.is_arrival) AS total_arrivals,
            COUNT(*) AS total_flights,
            COUNT(DISTINCT ae.flight_date) AS days_operating,

            AVG(CASE WHEN ae.is_departure = 1 THEN ae.dep_delay_min END) AS avg_dep_delay_min,
            AVG(CASE WHEN ae.is_arrival = 1 THEN ae.arr_delay_min END) AS avg_arr_delay_min,

            AVG(CASE WHEN ae.is_departure = 1 AND ae.dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 AS pct_on_time_departures,
            AVG(CASE WHEN ae.is_arrival = 1 AND ae.arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 AS pct_on_time_arrivals,

            AVG(CASE WHEN ae.is_departure = 1 AND ae.was_cancelled THEN 1.0 ELSE 0.0 END) * 100 AS cancellation_rate,

            AVG(ae.delay_carrier_min) AS avg_carrier_delay,
            AVG(ae.delay_weather_min) AS avg_weather_delay,
            AVG(ae.delay_nas_min) AS avg_nas_delay,
            AVG(ae.delay_security_min) AS avg_security_delay,
            AVG(ae.delay_last_aircraft_min) AS avg_last_aircraft_delay,

            AVG(ae.dep_weather_prcp) AS avg_weather_prcp,
            AVG(ae.dep_weather_snow) AS avg_weather_snow,
            AVG(ae.dep_weather_wspd) AS avg_weather_wspd,
            AVG(ae.dep_weather_tavg) AS avg_weather_tavg,

            SUM(ae.estimated_delay_cost_usd) AS total_delay_cost_usd

        FROM airport_events ae
        JOIN airports ap ON ae.airport_code = ap.iata_code
        GROUP BY ae.airport_code, ap.airport, ap.city, ap.state, ap.latitude, ap.longitude
    ),

    daily_patterns AS (
        SELECT 
            airport_code,
            CASE EXTRACT(DOW FROM flight_date::DATE)
                WHEN 7 THEN 'Sunday'
                WHEN 1 THEN 'Monday'
                WHEN 2 THEN 'Tuesday'
                WHEN 3 THEN 'Wednesday'
                WHEN 4 THEN 'Thursday'
                WHEN 5 THEN 'Friday'
                WHEN 6 THEN 'Saturday'
            END AS day_name,
            COUNT(*) AS daily_flights
        FROM airport_events 
        WHERE is_departure = 1
        GROUP BY airport_code, day_name
    ),

    busiest_days AS (
        SELECT DISTINCT ON (airport_code)
            airport_code,
            day_name AS busiest_day_of_week
        FROM daily_patterns
        ORDER BY airport_code, daily_flights DESC
    ),

    connections AS (
        SELECT 
            dep_airport_code AS airport_code,
            COUNT(DISTINCT arr_airport_code) AS connection_capacity
        FROM gold_flight_operations
        GROUP BY dep_airport_code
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
        (ast.total_departures::NUMERIC / NULLIF(ast.days_operating, 0)) AS avg_daily_departures,

        (
            SELECT MAX(daily_count)
            FROM (
                SELECT airport_code, COUNT(*) AS daily_count 
                FROM airport_events 
                WHERE is_departure = 1 
                GROUP BY airport_code, flight_date
            ) sub 
            WHERE sub.airport_code = ast.airport_code
        ) AS peak_daily_departures,

        COALESCE(bd.busiest_day_of_week, 'Unknown') AS busiest_day_of_week,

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
                (ast.avg_weather_delay / NULLIF(
                    (ast.avg_carrier_delay + ast.avg_weather_delay + ast.avg_nas_delay + ast.avg_security_delay + ast.avg_last_aircraft_delay), 0
                )) * 100
            ELSE 0 
        END AS weather_delay_correlation,

        (ast.total_flights * 1.0 / NULLIF((SELECT MAX(total_flights) FROM airport_stats), 0)) AS hub_centrality_score,
        conn.connection_capacity,

        ast.total_delay_cost_usd,
        (ast.total_delay_cost_usd * 365.0 / NULLIF(ast.days_operating, 0)) AS estimated_annual_loss,

        RANK() OVER (ORDER BY ast.avg_arr_delay_min DESC) AS delay_rank,
        RANK() OVER (ORDER BY ast.cancellation_rate DESC) AS cancellation_rank,
        RANK() OVER (ORDER BY ast.total_flights DESC) AS volume_rank

    FROM airport_stats ast
    LEFT JOIN busiest_days bd ON ast.airport_code = bd.airport_code
    LEFT JOIN connections conn ON ast.airport_code = conn.airport_code
    WHERE ast.total_flights > 0
    ORDER BY ast.total_flights DESC
    """
    
    with engine.begin() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_airport_metrics', con=connection, if_exists='replace', index=False)
    print(f"Created gold_airport_metrics with {len(df)} rows")

def create_gold_airport_network():
    """Create network graph edges between airports"""
    
    query = """
    WITH route_stats AS (
        SELECT 
            f.dep_airport_code || '_' || f.arr_airport_code AS route_id,
            f.dep_airport_code AS origin_airport,
            f.arr_airport_code AS destination_airport,

            CASE 
                WHEN COUNT(DISTINCT f.dep_region) = 1 AND COUNT(DISTINCT f.arr_region) = 1 
                    AND MIN(f.dep_region) = MIN(f.arr_region)
                THEN 'Intra-Regional'
                ELSE 'Inter-Regional'
            END AS route_type,
            
            (
                SELECT f5.dep_time_category
                FROM gold_flight_operations f5
                WHERE f5.dep_airport_code = f.dep_airport_code
                AND f5.arr_airport_code = f.arr_airport_code
                GROUP BY f5.dep_time_category
                ORDER BY COUNT(*) DESC
                LIMIT 1
            ) AS peak_time_category,

            COUNT(*) AS total_flights,
            COUNT(*) * 1.0 / 365.0 AS avg_flights_per_day,
            COUNT(*) * 1.0 / 52.0 AS avg_flights_per_week,

            STRING_AGG(DISTINCT f.airline, ', ') AS airlines_operating,

            -- Most common airline and aircraft model via correlated subqueries
            (
                SELECT f2.airline
                FROM gold_flight_operations f2
                WHERE f2.dep_airport_code = f.dep_airport_code
                AND f2.arr_airport_code = f.arr_airport_code
                GROUP BY f2.airline
                ORDER BY COUNT(*) DESC
                LIMIT 1
            ) AS most_common_airline,

            (
                SELECT f3.aircraft_model
                FROM gold_flight_operations f3
                WHERE f3.dep_airport_code = f.dep_airport_code
                AND f3.arr_airport_code = f.arr_airport_code
                GROUP BY f3.aircraft_model
                ORDER BY COUNT(*) DESC
                LIMIT 1
            ) AS most_common_aircraft_model,

            AVG(f.aircraft_age) AS avg_aircraft_age,
            AVG(f.dep_delay_min) AS avg_dep_delay_min,
            AVG(f.arr_delay_min) AS avg_arr_delay_min,

            AVG(CASE WHEN f.arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 AS on_time_percentage,
            AVG(CASE WHEN f.was_cancelled THEN 1.0 ELSE 0.0 END) * 100 AS cancellation_rate,

            CAST(AVG(f.distance_miles) AS INT) AS distance_miles,
            CAST(AVG(f.actual_duration_min) AS INT) AS avg_flight_duration_min,

            (
                SELECT f4.distance_category
                FROM gold_flight_operations f4
                WHERE f4.dep_airport_code = f.dep_airport_code
                AND f4.arr_airport_code = f.arr_airport_code
                GROUP BY f4.distance_category
                ORDER BY COUNT(*) DESC
                LIMIT 1
            ) AS route_category,

            AVG(f.dep_weather_prcp) AS avg_origin_weather_prcp,
            AVG(f.arr_weather_prcp) AS avg_dest_weather_prcp,

            CASE 
                WHEN (AVG(COALESCE(f.delay_carrier_min, 0)) + 
                    AVG(COALESCE(f.delay_weather_min, 0)) + 
                    AVG(COALESCE(f.delay_nas_min, 0)) + 
                    AVG(COALESCE(f.delay_security_min, 0)) + 
                    AVG(COALESCE(f.delay_last_aircraft_min, 0))) > 0 
                THEN 
                    (AVG(COALESCE(f.delay_weather_min, 0)) / 
                    (AVG(COALESCE(f.delay_carrier_min, 0)) + 
                    AVG(COALESCE(f.delay_weather_min, 0)) + 
                    AVG(COALESCE(f.delay_nas_min, 0)) + 
                    AVG(COALESCE(f.delay_security_min, 0)) + 
                    AVG(COALESCE(f.delay_last_aircraft_min, 0)))) * 100
                ELSE 0
            END AS weather_delay_contribution
        FROM gold_flight_operations f
        GROUP BY f.dep_airport_code, f.arr_airport_code
    ),
    max_values AS (
        SELECT 
            MAX(total_flights) AS max_total_flights,
            MAX(avg_arr_delay_min) AS max_avg_delay
        FROM route_stats
    )
    SELECT 
        rs.route_id,
        rs.origin_airport,
        rs.destination_airport,
        rs.total_flights,
        rs.avg_flights_per_day,
        rs.avg_flights_per_week,
        rs.airlines_operating,
        rs.most_common_airline,
        rs.most_common_aircraft_model,
        rs.avg_aircraft_age,
        rs.avg_dep_delay_min,
        rs.avg_arr_delay_min,
        rs.on_time_percentage,
        rs.cancellation_rate,
        rs.distance_miles,
        rs.avg_flight_duration_min,
        rs.route_category,
        rs.avg_origin_weather_prcp,
        rs.avg_dest_weather_prcp,
        rs.weather_delay_contribution,

        -- Schema-defined cascade risk
        (
            (rs.total_flights * 1.0 / mv.max_total_flights) * 0.4 +
            ((orig.hub_centrality_score + dest.hub_centrality_score) / 2) * 0.3 +
            (rs.avg_arr_delay_min / mv.max_avg_delay) * 0.3
        ) AS cascade_risk_score,

        -- US-specific hub-weighted variant
        CASE 
            WHEN rs.origin_airport IN ('ATL', 'DFW', 'DEN', 'ORD', 'LAX') 
                OR rs.destination_airport IN ('ATL', 'DFW', 'DEN', 'ORD', 'LAX')
            THEN (rs.total_flights / 1000.0) * 0.7 + (rs.avg_arr_delay_min / 60.0) * 0.3
            ELSE (rs.total_flights / 1000.0) * 0.5 + (rs.avg_arr_delay_min / 60.0) * 0.2
        END AS us_cascade_risk_score,

        -- Simplified profitability proxy
        (rs.on_time_percentage / 100.0) * (1 - (rs.cancellation_rate / 100.0)) AS profitability_index

    FROM route_stats rs
    JOIN gold_airport_metrics orig ON orig.airport_code = rs.origin_airport
    JOIN gold_airport_metrics dest ON dest.airport_code = rs.destination_airport
    CROSS JOIN max_values mv
    WHERE rs.total_flights >= 1
    """
    
    with engine.begin() as connection:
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
            COUNT(*) AS total_flights,
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) AS total_cancelled,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 AS cancellation_rate,

            -- Delay metrics
            AVG(dep_delay_min) AS avg_dep_delay_min,
            AVG(ABS(arr_delay_min)) AS avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 AS on_time_performance_pct,

            -- Delay attribution
            AVG(delay_carrier_min) AS avg_carrier_delay,
            AVG(delay_weather_min) AS avg_weather_delay,
            AVG(delay_nas_min) AS avg_nas_delay,
            AVG(delay_security_min) AS avg_security_delay,
            AVG(delay_last_aircraft_min) AS avg_last_aircraft_delay,

            -- Fleet
            AVG(aircraft_age) AS avg_aircraft_age,
            COUNT(DISTINCT tail_number) AS total_aircraft_in_fleet,
            MODE() WITHIN GROUP (ORDER BY aircraft_manufacturer) AS most_common_manufacturer,
            MODE() WITHIN GROUP (ORDER BY aircraft_model) AS most_common_model,

            -- Distance and reach
            AVG(distance_miles) AS avg_route_distance,
            COUNT(DISTINCT arr_airport_code) AS num_destinations,
            COUNT(DISTINCT CONCAT(dep_airport_code, '_', arr_airport_code)) AS unique_routes,

            -- Cost
            SUM(estimated_delay_cost_usd) AS total_delay_cost_usd
        FROM gold_flight_operations
        GROUP BY airline
    ),
    max_values AS (
        SELECT 
            MAX(avg_arr_delay_min) AS max_arr_delay
        FROM airline_stats
    ),
    ranked AS (
        SELECT 
            a.*,
            m.max_arr_delay,

            -- Derived cost metrics
            total_delay_cost_usd / NULLIF((total_flights - total_cancelled), 0) AS avg_delay_cost_per_flight,

            -- Delay & cost performance ranks
            RANK() OVER (ORDER BY avg_arr_delay_min ASC) AS delay_performance_rank,
            RANK() OVER (ORDER BY (total_delay_cost_usd / NULLIF((total_flights - total_cancelled), 0)) ASC) AS cost_efficiency_rank,

            -- Delay attribution shares
            (avg_weather_delay / NULLIF(avg_arr_delay_min, 0)) AS weather_delay_share,
            (avg_carrier_delay / NULLIF(avg_arr_delay_min, 0)) AS carrier_delay_share,

            -- Reliability index (properly scaled)
            (
                (on_time_performance_pct / 100.0) * 0.6 +
                (1 - (cancellation_rate / 100.0)) * 0.3 +
                (1 - (avg_arr_delay_min / NULLIF(m.max_arr_delay, 0))) * 0.1
            ) AS reliability_index
        FROM airline_stats a
        CROSS JOIN max_values m
    ),
    max_rel AS (
        SELECT MAX(reliability_index) AS max_reliability
        FROM ranked
    )
    SELECT 
        r.airline,
        r.total_flights,
        r.total_cancelled,
        r.cancellation_rate,
        r.avg_dep_delay_min,
        r.avg_arr_delay_min,
        r.on_time_performance_pct,
        r.avg_carrier_delay,
        r.avg_weather_delay,
        r.avg_nas_delay,
        r.avg_security_delay,
        r.avg_last_aircraft_delay,
        r.carrier_delay_share,
        r.weather_delay_share,
        r.avg_aircraft_age,
        r.total_aircraft_in_fleet,
        r.most_common_manufacturer,
        r.most_common_model,
        r.avg_route_distance,
        r.num_destinations,
        r.unique_routes,
        r.total_delay_cost_usd,
        r.avg_delay_cost_per_flight,
        r.delay_performance_rank,
        r.cost_efficiency_rank,
        r.reliability_index / NULLIF(m.max_reliability, 0) AS normalized_reliability_index
    FROM ranked r
    CROSS JOIN max_rel m
    ORDER BY normalized_reliability_index DESC
    """
    
    with engine.begin() as connection:
        df = pd.read_sql(query, con=connection)
        df.to_sql('gold_airline_performance', con=connection, if_exists='replace', index=False)
        connection.commit()
    print(f"Created gold_airline_performance with {len(df)} rows")

def create_gold_weather_analysis():
    """Create weather condition impact analysis for simulating delays"""
    
    query = """
    WITH weather_condition_summary AS (
        SELECT 
            f.dep_airport_code,
            f.dep_state,
            f.month,
            
            -- Unified weather condition classification
            CASE
                WHEN f.dep_weather_snow > 0 THEN 'Snow'
                WHEN f.dep_weather_prcp > 25 THEN 'Severe Rain'
                WHEN f.dep_weather_prcp > 10 THEN 'Heavy Rain'
                WHEN f.dep_weather_prcp > 2 THEN 'Moderate Rain'
                WHEN f.dep_weather_prcp > 0.1 THEN 'Light Rain'
                WHEN f.dep_weather_wspd BETWEEN 20 AND 40 THEN 'Windy'
                WHEN f.dep_weather_wspd >= 40 THEN 'High Wind'
                WHEN f.dep_weather_condition ILIKE '%Fog%' THEN 'Low Visibility'
                ELSE 'Clear'
            END AS weather_condition,

            -- Region mapping (U.S. context)
            CASE 
                WHEN f.dep_state IN ('CA', 'OR', 'WA', 'NV', 'AZ') THEN 'West'
                WHEN f.dep_state IN ('TX', 'OK', 'LA', 'AR', 'NM') THEN 'Southwest'
                WHEN f.dep_state IN ('IL', 'MI', 'OH', 'IN', 'WI', 'MN', 'IA', 'MO') THEN 'Midwest'
                WHEN f.dep_state IN ('NY', 'NJ', 'PA', 'MA', 'CT', 'MD', 'DC', 'RI', 'VT', 'NH', 'ME') THEN 'Northeast'
                WHEN f.dep_state IN ('FL', 'GA', 'AL', 'SC', 'NC', 'TN', 'KY', 'MS') THEN 'Southeast'
                ELSE 'Other'
            END AS us_region,

            -- Time category
            MODE() WITHIN GROUP (ORDER BY f.dep_time_category) AS most_common_time_category,

            COUNT(*) AS total_flights,
            AVG(f.arr_delay_min) AS avg_delay_min,
            AVG(ABS(f.arr_delay_min)) AS avg_abs_delay_min,
            STDDEV(f.arr_delay_min) AS delay_stddev,
            CASE 
                WHEN AVG(ABS(f.arr_delay_min)) = 0 THEN 0
                ELSE STDDEV(f.arr_delay_min) / AVG(ABS(f.arr_delay_min))
            END AS delay_variability_index,
            AVG(CASE WHEN f.arr_delay_min > 15 THEN 1.0 ELSE 0.0 END) * 100 AS pct_flights_delayed,
            AVG(f.dep_weather_prcp) AS avg_prcp,
            AVG(f.dep_weather_snow) AS avg_snow,
            AVG(f.dep_weather_wspd) AS avg_wspd
        FROM gold_flight_operations f
        GROUP BY 1, 2, 3, 4
    ),

    -- Clear-day baselines
    regional_baselines AS (
        SELECT 
            us_region,
            month,
            AVG(avg_abs_delay_min) AS region_baseline_delay
        FROM weather_condition_summary
        WHERE weather_condition = 'Clear'
        GROUP BY us_region, month
    ),
    airport_baselines AS (
        SELECT 
            dep_airport_code,
            month,
            AVG(avg_abs_delay_min) AS airport_baseline_delay
        FROM weather_condition_summary
        WHERE weather_condition = 'Clear'
        GROUP BY dep_airport_code, month
    ),
    national_baseline AS (
        SELECT 
            month,
            AVG(avg_abs_delay_min) AS national_baseline_delay
        FROM weather_condition_summary
        WHERE weather_condition = 'Clear'
        GROUP BY month
    )

    SELECT 
        w.dep_airport_code,
        w.us_region,
        w.month,
        w.weather_condition,
        w.total_flights,
        w.avg_delay_min,
        w.avg_abs_delay_min,
        w.pct_flights_delayed,
        w.delay_variability_index,
        w.most_common_time_category,
        w.avg_prcp,
        w.avg_snow,
        w.avg_wspd,

        rb.region_baseline_delay,
        ab.airport_baseline_delay,

        -- Regional and airport multipliers (absolute delay ratio)
        CASE 
            WHEN COALESCE(rb.region_baseline_delay, ab.airport_baseline_delay, nb.national_baseline_delay, 1) <= 0 THEN 1.0
            ELSE w.avg_abs_delay_min / NULLIF(COALESCE(rb.region_baseline_delay, ab.airport_baseline_delay, nb.national_baseline_delay), 0)
        END AS regional_delay_multiplier,
        CASE 
            WHEN COALESCE(ab.airport_baseline_delay, rb.region_baseline_delay, nb.national_baseline_delay, 1) <= 0 THEN 1.0
            ELSE w.avg_abs_delay_min / NULLIF(COALESCE(ab.airport_baseline_delay, rb.region_baseline_delay, nb.national_baseline_delay), 0)
        END AS airport_delay_multiplier,

        -- Sensitivity coefficients (min delay increase per mm or km/h)
        CASE WHEN w.avg_prcp > 0 THEN w.avg_abs_delay_min / w.avg_prcp ELSE NULL END AS prcp_sensitivity_min_per_mm,
        CASE WHEN w.avg_wspd > 0 THEN w.avg_abs_delay_min / w.avg_wspd ELSE NULL END AS wind_sensitivity_min_per_kmh,
        CASE WHEN w.avg_snow > 0 THEN w.avg_abs_delay_min / w.avg_snow ELSE NULL END AS snow_sensitivity_min_per_mm,

        -- Combined impact index
        (
            COALESCE(w.avg_prcp / NULLIF(rb.region_baseline_delay,0), 0) * 0.5 +
            COALESCE(w.avg_wspd / 40.0, 0) * 0.3 +
            COALESCE(w.avg_snow / 10.0, 0) * 0.2
        ) AS weather_impact_score,

        -- Data quality
        CASE 
            WHEN w.total_flights >= 500 THEN 'High'
            WHEN w.total_flights BETWEEN 100 AND 499 THEN 'Medium'
            ELSE 'Low'
        END AS data_confidence_score,

        -- U.S. risk classification
        CASE 
            WHEN w.weather_condition IN ('Snow', 'Severe Rain') 
                AND w.us_region IN ('Northeast', 'Midwest') THEN 'High Risk'
            WHEN w.weather_condition IN ('Heavy Rain', 'High Wind') 
                AND w.us_region IN ('Southeast', 'Southwest') THEN 'High Risk'
            WHEN w.weather_condition IN ('Moderate Rain', 'Windy', 'Low Visibility') THEN 'Medium Risk'
            ELSE 'Low Risk'
        END AS us_weather_risk_category
        
    FROM weather_condition_summary w
    LEFT JOIN regional_baselines rb 
        ON w.us_region = rb.us_region AND w.month = rb.month
    LEFT JOIN airport_baselines ab 
        ON w.dep_airport_code = ab.dep_airport_code AND w.month = ab.month
    LEFT JOIN national_baseline nb 
        ON w.month = nb.month
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(text(query), con=connection)

    print(f"Created DataFrame for gold_weather_impact_analysis with {len(df):,} rows")

    # Write results to Postgres
    with engine.begin() as connection:  # transactional
        df.to_sql('gold_weather_impact_analysis', con=connection, if_exists='replace', index=False)

    print("Table gold_weather_impact_analysis created successfully. Applying indexes...")

    # Indexes (PostgreSQL)
    index_sql = """
    CREATE INDEX IF NOT EXISTS idx_weather_impact_airport_month 
        ON gold_weather_impact_analysis (dep_airport_code, month);
    CREATE INDEX IF NOT EXISTS idx_weather_impact_region_month 
        ON gold_weather_impact_analysis (us_region, month);
    CREATE INDEX IF NOT EXISTS idx_weather_impact_condition 
        ON gold_weather_impact_analysis (weather_condition);
    CREATE INDEX IF NOT EXISTS idx_weather_impact_risk 
        ON gold_weather_impact_analysis (us_weather_risk_category);
    """

    # Execute indexes separately
    with engine.connect() as index_conn:
        for stmt in [s.strip() for s in index_sql.split(';') if s.strip()]:
            index_conn.execute(text(stmt))
            print(f"  -> Executed: {stmt.split('(')[0].strip()}")
        index_conn.commit()

    print("Finished creating gold_weather_impact_analysis and all indexes.")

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
            
            -- Fixed delay percentage calculations
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_carrier_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as carrier_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_weather_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as weather_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_nas_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as nas_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_security_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as security_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_last_aircraft_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as last_aircraft_delay_pct,
            
            SUM(COALESCE(estimated_delay_cost_usd, 0)) as total_delay_cost_usd
            
        FROM gold_flight_operations
        GROUP BY 
            TO_CHAR(flight_date::DATE, 'IYYY') || '-W' || TO_CHAR(flight_date::DATE, 'IW'),
            EXTRACT(YEAR FROM flight_date::DATE),
            EXTRACT(WEEK FROM flight_date::DATE)
    ),
    monthly_stats AS (
        SELECT 
            TO_CHAR(flight_date::DATE, 'YYYY-MM') as time_dimension,
            'month' as time_type,
            EXTRACT(YEAR FROM flight_date::DATE)::INTEGER as year,
            EXTRACT(MONTH FROM flight_date::DATE)::INTEGER as period_number,
            
            COUNT(*) as total_flights,
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancelled,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_percentage,
            
            -- Monthly delay percentages
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_carrier_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as carrier_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_weather_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as weather_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_nas_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as nas_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_security_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as security_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_last_aircraft_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as last_aircraft_delay_pct,
            
            SUM(COALESCE(estimated_delay_cost_usd, 0)) as total_delay_cost_usd
            
        FROM gold_flight_operations
        GROUP BY 
            TO_CHAR(flight_date::DATE, 'YYYY-MM'),
            EXTRACT(YEAR FROM flight_date::DATE),
            EXTRACT(MONTH FROM flight_date::DATE)
    ),
    quarterly_stats AS (
        SELECT 
            EXTRACT(YEAR FROM flight_date::DATE)::INTEGER || '-Q' || EXTRACT(QUARTER FROM flight_date::DATE) as time_dimension,
            'quarter' as time_type,
            EXTRACT(YEAR FROM flight_date::DATE)::INTEGER as year,
            EXTRACT(QUARTER FROM flight_date::DATE)::INTEGER as period_number,
            
            COUNT(*) as total_flights,
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancelled,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_percentage,
            
            -- Quarterly delay percentages
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_carrier_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as carrier_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_weather_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as weather_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_nas_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as nas_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_security_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as security_delay_pct,
            CASE 
                WHEN SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                        COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                        COALESCE(delay_last_aircraft_min, 0)) = 0 THEN 0
                ELSE SUM(COALESCE(delay_last_aircraft_min, 0)) * 100.0 / 
                    NULLIF(SUM(COALESCE(delay_carrier_min, 0) + COALESCE(delay_weather_min, 0) + 
                            COALESCE(delay_nas_min, 0) + COALESCE(delay_security_min, 0) + 
                            COALESCE(delay_last_aircraft_min, 0)), 0)
            END as last_aircraft_delay_pct,
            
            SUM(COALESCE(estimated_delay_cost_usd, 0)) as total_delay_cost_usd
            
        FROM gold_flight_operations
        GROUP BY 
            EXTRACT(YEAR FROM flight_date::DATE),
            EXTRACT(QUARTER FROM flight_date::DATE)
    ),
    combined_stats AS (
        SELECT * FROM weekly_stats
        UNION ALL
        SELECT * FROM monthly_stats
        UNION ALL
        SELECT * FROM quarterly_stats
    ),
    with_trends AS (
        SELECT 
            *,
            LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number) as prev_period_delay,
            CASE 
                WHEN LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number) IS NULL THEN 'Baseline'
                WHEN avg_arr_delay_min < LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number) * 0.95 THEN 'Improving'
                WHEN avg_arr_delay_min > LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number) * 1.05 THEN 'Worsening'
                ELSE 'Stable'
            END as delay_trend,
            CASE 
                WHEN LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number) IS NULL THEN 0
                ELSE ((avg_arr_delay_min - LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number)) * 100.0 / 
                    NULLIF(LAG(avg_arr_delay_min) OVER (PARTITION BY time_type ORDER BY year, period_number), 0))
            END as delay_change_pct
        FROM combined_stats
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
        delay_change_pct
    FROM with_trends
    ORDER BY time_type, year, period_number
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(text(query), con=connection)

    print(f"Created DataFrame for gold_temporal_patterns with {len(df):,} rows")

    # Write results to Postgres
    with engine.begin() as connection:
        df.to_sql('gold_temporal_patterns', con=connection, if_exists='replace', index=False)

    print("Table gold_temporal_patterns created successfully. Applying indexes...")

    # Indexes for better query performance
    index_sql = """
    CREATE INDEX IF NOT EXISTS idx_temporal_time_dimension 
        ON gold_temporal_patterns (time_dimension);
    CREATE INDEX IF NOT EXISTS idx_temporal_time_type 
        ON gold_temporal_patterns (time_type);
    CREATE INDEX IF NOT EXISTS idx_temporal_year_period 
        ON gold_temporal_patterns (year, period_number);
    CREATE INDEX IF NOT EXISTS idx_temporal_delay_trend 
        ON gold_temporal_patterns (delay_trend);
    """

    with engine.connect() as index_conn:
        for stmt in [s.strip() for s in index_sql.split(';') if s.strip()]:
            index_conn.execute(text(stmt))
            print(f"  -> Executed: {stmt.split('(')[0].strip()}")
        index_conn.commit()

    print("Finished creating gold_temporal_patterns and all indexes.")

def create_gold_kpis():
    """Create high-level KPIs table with quarterly and total rows"""
    
    query = """
    WITH daily_kpis AS (
        SELECT 
            'daily' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY-MM-DD') as time_period,
            flight_date::DATE as period_start_date,
            flight_date::DATE as period_end_date,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT dep_airport_code) as total_airports,
            COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(arr_delay_min) as avg_arrival_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            SUM(delay_carrier_min) as total_carrier_delay_min,
            SUM(delay_weather_min) as total_weather_delay_min,
            SUM(delay_nas_min) as total_nas_delay_min,
            SUM(delay_security_min) as total_security_delay_min,
            SUM(delay_last_aircraft_min) as total_last_aircraft_delay_min
            
        FROM gold_flight_operations
        GROUP BY flight_date::DATE
    ),

    weekly_kpis AS (
        SELECT 
            'weekly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'IYYY"-W"IW') as time_period,
            MIN(flight_date::DATE) as period_start_date,
            MAX(flight_date::DATE) as period_end_date,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT dep_airport_code) as total_airports,
            COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(arr_delay_min) as avg_arrival_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            SUM(delay_carrier_min) as total_carrier_delay_min,
            SUM(delay_weather_min) as total_weather_delay_min,
            SUM(delay_nas_min) as total_nas_delay_min,
            SUM(delay_security_min) as total_security_delay_min,
            SUM(delay_last_aircraft_min) as total_last_aircraft_delay_min
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'IYYY"-W"IW')
    ),

    monthly_kpis AS (
        SELECT 
            'monthly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY-MM') as time_period,
            DATE_TRUNC('month', flight_date::DATE)::DATE as period_start_date,
            (DATE_TRUNC('month', flight_date::DATE) + INTERVAL '1 month' - INTERVAL '1 day')::DATE as period_end_date,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT dep_airport_code) as total_airports,
            COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(arr_delay_min) as avg_arrival_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            SUM(delay_carrier_min) as total_carrier_delay_min,
            SUM(delay_weather_min) as total_weather_delay_min,
            SUM(delay_nas_min) as total_nas_delay_min,
            SUM(delay_security_min) as total_security_delay_min,
            SUM(delay_last_aircraft_min) as total_last_aircraft_delay_min
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'YYYY-MM'), DATE_TRUNC('month', flight_date::DATE)
    ),

    quarterly_kpis AS (
        SELECT 
            'quarterly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY"-Q"Q') as time_period,
            DATE_TRUNC('quarter', flight_date::DATE)::DATE as period_start_date,
            (DATE_TRUNC('quarter', flight_date::DATE) + INTERVAL '3 months' - INTERVAL '1 day')::DATE as period_end_date,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT dep_airport_code) as total_airports,
            COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(arr_delay_min) as avg_arrival_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            SUM(delay_carrier_min) as total_carrier_delay_min,
            SUM(delay_weather_min) as total_weather_delay_min,
            SUM(delay_nas_min) as total_nas_delay_min,
            SUM(delay_security_min) as total_security_delay_min,
            SUM(delay_last_aircraft_min) as total_last_aircraft_delay_min
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'YYYY"-Q"Q'), DATE_TRUNC('quarter', flight_date::DATE)
    ),

    total_kpis AS (
        SELECT 
            'total' as time_dimension,
            'all-time' as time_period,
            MIN(flight_date::DATE) as period_start_date,
            MAX(flight_date::DATE) as period_end_date,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT dep_airport_code) as total_airports,
            COUNT(DISTINCT dep_airport_code || '_' || arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(arr_delay_min) as avg_arrival_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as on_time_pct,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            SUM(delay_carrier_min) as total_carrier_delay_min,
            SUM(delay_weather_min) as total_weather_delay_min,
            SUM(delay_nas_min) as total_nas_delay_min,
            SUM(delay_security_min) as total_security_delay_min,
            SUM(delay_last_aircraft_min) as total_last_aircraft_delay_min
            
        FROM gold_flight_operations
    ),

    all_kpis AS (
        SELECT * FROM daily_kpis
        UNION ALL
        SELECT * FROM weekly_kpis  
        UNION ALL
        SELECT * FROM monthly_kpis
        UNION ALL
        SELECT * FROM quarterly_kpis
        UNION ALL
        SELECT * FROM total_kpis
    )

    SELECT * FROM all_kpis
    ORDER BY 
        CASE time_dimension 
            WHEN 'total' THEN 5
            WHEN 'quarterly' THEN 4
            WHEN 'monthly' THEN 3
            WHEN 'weekly' THEN 2
            ELSE 1 
        END,
        period_start_date
    """
    
    with engine.connect() as connection:
        df = pd.read_sql(text(query), con=connection)

    print(f"Created DataFrame for gold_kpis with {len(df):,} rows")

    # Write results to Postgres
    with engine.begin() as connection:
        df.to_sql('gold_kpis', con=connection, if_exists='replace', index=False)

    print(f"Created gold_kpis with {len(df)} rows")

def create_gold_airport_kpis():
    """
    Calculates airport-level KPIs (Key Performance Indicators) across multiple time 
    dimensions (daily, weekly, monthly, quarterly, and total) by departing airport,
    and writes the result to the 'gold_airport_kpis' table using global 'engine', 'pd', and 'text'.
    
    NOTE: The logic to create the indexes is omitted as it is DDL, which is typically 
    handled separately in Python data pipelines, but the core KPI calculation is intact.
    """
    
    query = """
    WITH daily_airport_kpis AS (
        SELECT 
            'daily' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY-MM-DD') as time_period,
            flight_date::DATE as period_start_date,
            flight_date::DATE as period_end_date,
            dep_airport_code as airport_code,
            MAX(dep_airport_name) as airport_name,
            MAX(dep_city_name) as city,
            MAX(dep_state) as state,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT arr_airport_code) as destination_airports,
            COUNT(DISTINCT arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            AVG(CASE WHEN dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            -- Weather metrics
            AVG(dep_weather_prcp) as avg_weather_prcp,
            AVG(dep_weather_snow) as avg_weather_snow,
            AVG(dep_weather_wspd) as avg_weather_wspd
            
        FROM gold_flight_operations
        GROUP BY flight_date::DATE, dep_airport_code
    ),

    weekly_airport_kpis AS (
        SELECT 
            'weekly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'IYYY"-W"IW') as time_period,
            MIN(flight_date::DATE) as period_start_date,
            MAX(flight_date::DATE) as period_end_date,
            dep_airport_code as airport_code,
            MAX(dep_airport_name) as airport_name,
            MAX(dep_city_name) as city,
            MAX(dep_state) as state,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT arr_airport_code) as destination_airports,
            COUNT(DISTINCT arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            AVG(CASE WHEN dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            -- Weather metrics
            AVG(dep_weather_prcp) as avg_weather_prcp,
            AVG(dep_weather_snow) as avg_weather_snow,
            AVG(dep_weather_wspd) as avg_weather_wspd
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'IYYY"-W"IW'), dep_airport_code
    ),

    monthly_airport_kpis AS (
        SELECT 
            'monthly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY-MM') as time_period,
            DATE_TRUNC('month', flight_date::DATE)::DATE as period_start_date,
            (DATE_TRUNC('month', flight_date::DATE) + INTERVAL '1 month' - INTERVAL '1 day')::DATE as period_end_date,
            dep_airport_code as airport_code,
            MAX(dep_airport_name) as airport_name,
            MAX(dep_city_name) as city,
            MAX(dep_state) as state,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT arr_airport_code) as destination_airports,
            COUNT(DISTINCT arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            AVG(CASE WHEN dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            -- Weather metrics
            AVG(dep_weather_prcp) as avg_weather_prcp,
            AVG(dep_weather_snow) as avg_weather_snow,
            AVG(dep_weather_wspd) as avg_weather_wspd
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'YYYY-MM'), DATE_TRUNC('month', flight_date::DATE), dep_airport_code
    ),

    quarterly_airport_kpis AS (
        SELECT 
            'quarterly' as time_dimension,
            TO_CHAR(flight_date::DATE, 'YYYY"-Q"Q') as time_period,
            DATE_TRUNC('quarter', flight_date::DATE)::DATE as period_start_date,
            (DATE_TRUNC('quarter', flight_date::DATE) + INTERVAL '3 months' - INTERVAL '1 day')::DATE as period_end_date,
            dep_airport_code as airport_code,
            MAX(dep_airport_name) as airport_name,
            MAX(dep_city_name) as city,
            MAX(dep_state) as state,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT arr_airport_code) as destination_airports,
            COUNT(DISTINCT arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            AVG(CASE WHEN dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            -- Weather metrics
            AVG(dep_weather_prcp) as avg_weather_prcp,
            AVG(dep_weather_snow) as avg_weather_snow,
            AVG(dep_weather_wspd) as avg_weather_wspd
            
        FROM gold_flight_operations
        GROUP BY TO_CHAR(flight_date::DATE, 'YYYY"-Q"Q'), DATE_TRUNC('quarter', flight_date::DATE), dep_airport_code
    ),

    total_airport_kpis AS (
        SELECT 
            'total' as time_dimension,
            'all-time' as time_period,
            MIN(flight_date::DATE) as period_start_date,
            MAX(flight_date::DATE) as period_end_date,
            dep_airport_code as airport_code,
            MAX(dep_airport_name) as airport_name,
            MAX(dep_city_name) as city,
            MAX(dep_state) as state,
            
            -- Volume Metrics
            COUNT(*) as total_flights,
            COUNT(DISTINCT airline) as total_airlines,
            COUNT(DISTINCT arr_airport_code) as destination_airports,
            COUNT(DISTINCT arr_airport_code) as total_routes,
            
            -- Performance Metrics  
            SUM(CASE WHEN was_cancelled THEN 1 ELSE 0 END) as total_cancellations,
            AVG(CASE WHEN was_cancelled THEN 1.0 ELSE 0.0 END) * 100 as cancellation_rate,
            AVG(dep_delay_min) as avg_dep_delay_min,
            AVG(arr_delay_min) as avg_arr_delay_min,
            AVG(CASE WHEN arr_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_arrivals,
            AVG(CASE WHEN dep_delay_min <= 15 THEN 1.0 ELSE 0.0 END) * 100 as pct_on_time_departures,
            
            -- Cost Metrics
            SUM(estimated_delay_cost_usd) as total_delay_cost_usd,
            AVG(estimated_delay_cost_usd) as avg_delay_cost_per_flight,
            
            -- Delay Cause Distribution
            AVG(delay_carrier_min) as avg_carrier_delay,
            AVG(delay_weather_min) as avg_weather_delay,
            AVG(delay_nas_min) as avg_nas_delay,
            AVG(delay_security_min) as avg_security_delay,
            AVG(delay_last_aircraft_min) as avg_last_aircraft_delay,
            
            -- Weather metrics
            AVG(dep_weather_prcp) as avg_weather_prcp,
            AVG(dep_weather_snow) as avg_weather_snow,
            AVG(dep_weather_wspd) as avg_weather_wspd
            
        FROM gold_flight_operations
        GROUP BY dep_airport_code
    ),

    all_airport_kpis AS (
        SELECT * FROM daily_airport_kpis
        UNION ALL
        SELECT * FROM weekly_airport_kpis  
        UNION ALL
        SELECT * FROM monthly_airport_kpis
        UNION ALL
        SELECT * FROM quarterly_airport_kpis
        UNION ALL
        SELECT * FROM total_airport_kpis
    )

    SELECT * FROM all_airport_kpis
    ORDER BY 
        CASE time_dimension 
            WHEN 'total' THEN 5
            WHEN 'quarterly' THEN 4
            WHEN 'monthly' THEN 3
            WHEN 'weekly' THEN 2
            ELSE 1 
        END,
        period_start_date,
        airport_code
    """
    
    # Assumes 'engine', 'pd', and 'text' are globally available.
    with engine.connect() as connection:
        df = pd.read_sql(text(query), con=connection)

    print(f"Created DataFrame for gold_airport_kpis with {len(df):,} rows")

    # Write results to Postgres (if_exists='replace' handles the drop/create part)
    with engine.begin() as connection:
        df.to_sql('gold_airport_kpis', con=connection, if_exists='replace', index=False)

    print(f"Successfully created and populated the 'gold_airport_kpis' table with {len(df)} rows.")

def create_gold_predictive_features():
    """
    Creates predictive features for ML models (delay prediction & cancellation risk).
    
    Uses a multi-step materialization approach to:
    1. Avoid disk space issues from complex window functions
    2. Ensure correct feature calculation with proper lookback windows
    3. Prevent data leakage (features calculated only from historical data)
    
    Schema Output: gold_predictive_features
    - One row per individual flight
    - Features calculated from historical data BEFORE the flight date
    - Suitable for training both regression (delay) and classification (cancellation) models
    """
    
    print("=" * 80)
    print("STARTING GOLD PREDICTIVE FEATURES PIPELINE")
    print("=" * 80)
    
    # --- STEP 1: BASE DAILY AGGREGATES ---
    print("\n[Step 1/5] Materializing base daily aggregates...")
    
    base_aggregates_query = """
    DROP TABLE IF EXISTS _base_daily_aggregates CASCADE;
    CREATE TABLE _base_daily_aggregates AS
    SELECT 
        gfo.dep_airport_code || '_' || gfo.arr_airport_code AS route_id,
        gfo.flight_date::DATE as flight_date,
        gfo.dep_airport_code as origin,
        gfo.arr_airport_code as destination,
        gfo.dep_time_category,
        gfo.dep_time_category_numeric,
        
        -- Aggregated metrics for the day
        COUNT(*) as daily_flights,
        AVG(gfo.dep_delay_min) as daily_avg_dep_delay,
        AVG(gfo.arr_delay_min) as daily_avg_arr_delay,
        AVG(CASE WHEN gfo.was_cancelled THEN 1.0 ELSE 0.0 END) as daily_cancellation_rate
        
    FROM gold_flight_operations gfo
    WHERE gfo.flight_date::DATE >= (SELECT MIN(flight_date::DATE) FROM gold_flight_operations)
    GROUP BY 1, 2, 3, 4, 5, 6;
    
    CREATE INDEX idx_base_route ON _base_daily_aggregates(route_id, dep_time_category, flight_date);
    CREATE INDEX idx_base_origin ON _base_daily_aggregates(origin, dep_time_category, flight_date);
    CREATE INDEX idx_base_dest ON _base_daily_aggregates(destination, dep_time_category, flight_date);
    
    ANALYZE _base_daily_aggregates;
    """
    
    try:
        with engine.begin() as connection:
            for stmt in [s.strip() for s in base_aggregates_query.split(';') if s.strip()]:
                connection.execute(text(stmt))
        
        with engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM _base_daily_aggregates")).scalar()
        print(f"✓ Created base aggregates: {count:,} rows")
        
    except SQLAlchemyError as e:
        print(f"✗ Error during Step 1: {e}")
        raise

    # --- STEP 2: ROUTE HISTORICAL FEATURES (30-DAY) ---
    print("\n[Step 2/5] Calculating route historical features (30-day lookback)...")
    
    route_features_query = """
    DROP TABLE IF EXISTS _route_features CASCADE;
    CREATE TABLE _route_features AS
    SELECT 
        route_id,
        flight_date,
        dep_time_category,
        
        -- 30-day trailing averages (EXCLUDES current day to prevent leakage)
        COALESCE(AVG(daily_avg_dep_delay) OVER (
            PARTITION BY route_id, dep_time_category 
            ORDER BY flight_date 
            ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
        ), 0.0) as route_avg_delay_30d,
        
        COALESCE(STDDEV(daily_avg_dep_delay) OVER (
            PARTITION BY route_id, dep_time_category 
            ORDER BY flight_date 
            ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
        ), 0.0) as route_std_delay_30d,
        
        COALESCE(AVG(daily_cancellation_rate) OVER (
            PARTITION BY route_id, dep_time_category 
            ORDER BY flight_date 
            ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
        ), 0.0) as route_cancellation_rate_30d,
        
        -- Count of days with data in the lookback window (for quality checking)
        COUNT(*) OVER (
            PARTITION BY route_id, dep_time_category 
            ORDER BY flight_date 
            ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING
        ) as route_history_days
        
    FROM _base_daily_aggregates;
    
    CREATE INDEX idx_route_features ON _route_features(route_id, flight_date, dep_time_category);
    ANALYZE _route_features;
    """
    
    try:
        with engine.begin() as connection:
            for stmt in [s.strip() for s in route_features_query.split(';') if s.strip()]:
                connection.execute(text(stmt))
        
        with engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM _route_features")).scalar()
        print(f"✓ Created route features: {count:,} rows")
        
    except SQLAlchemyError as e:
        print(f"✗ Error during Step 2: {e}")
        raise

    # --- STEP 3: AIRPORT FEATURES (7-DAY) ---
    print("\n[Step 3/5] Calculating airport features (7-day lookback)...")
    
    airport_features_query = """
    DROP TABLE IF EXISTS _airport_features CASCADE;
    CREATE TABLE _airport_features AS
    WITH airport_daily AS (
        -- Aggregate to airport level first (origin departures only)
        SELECT 
            origin as airport_code,
            flight_date,
            dep_time_category,
            AVG(daily_avg_dep_delay) as avg_delay,
            SUM(daily_flights) as total_flights
        FROM _base_daily_aggregates
        GROUP BY origin, flight_date, dep_time_category
    )
    SELECT 
        airport_code,
        flight_date,
        dep_time_category,
        
        -- 7-day trailing averages (EXCLUDES current day)
        COALESCE(AVG(avg_delay) OVER (
            PARTITION BY airport_code, dep_time_category
            ORDER BY flight_date 
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ), 0.0) as airport_avg_delay_7d,
        
        -- Congestion metric: average flights per day in time category
        COALESCE(AVG(total_flights) OVER (
            PARTITION BY airport_code, dep_time_category
            ORDER BY flight_date 
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ), 0.0) as airport_congestion_7d,
        
        -- Count of days with data
        COUNT(*) OVER (
            PARTITION BY airport_code, dep_time_category
            ORDER BY flight_date 
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) as airport_history_days
        
    FROM airport_daily;
    
    CREATE INDEX idx_airport_features ON _airport_features(airport_code, flight_date, dep_time_category);
    ANALYZE _airport_features;
    """
    
    try:
        with engine.begin() as connection:
            for stmt in [s.strip() for s in airport_features_query.split(';') if s.strip()]:
                connection.execute(text(stmt))
        
        with engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM _airport_features")).scalar()
        print(f"✓ Created airport features: {count:,} rows")
        
    except SQLAlchemyError as e:
        print(f"✗ Error during Step 3: {e}")
        raise

    # --- STEP 4: VALIDATE FEATURE QUALITY ---
    print("\n[Step 4/5] Validating feature quality...")
    
    validation_query = """
    SELECT 
        COUNT(*) as total_routes,
        AVG(route_history_days) as avg_history_days,
        MIN(route_history_days) as min_history_days,
        COUNT(*) FILTER (WHERE route_history_days >= 30) as routes_with_full_history,
        COUNT(*) FILTER (WHERE route_history_days < 7) as routes_with_sparse_history
    FROM _route_features;
    """
    
    try:
        with engine.connect() as connection:
            result = connection.execute(text(validation_query)).fetchone()
            print(f"  Total route-day combinations: {result[0]:,}")
            print(f"  Average history days: {result[1]:.1f}")
            print(f"  Minimum history days: {result[2]}")
            print(f"  Routes with full 30-day history: {result[3]:,} ({result[3]/result[0]*100:.1f}%)")
            print(f"  Routes with sparse history (<7 days): {result[4]:,} ({result[4]/result[0]*100:.1f}%)")
    except SQLAlchemyError as e:
        print(f"✗ Warning: Validation query failed: {e}")

    # --- STEP 5: FINAL FEATURE TABLE ---
    print("\n[Step 5/5] Creating final feature table...")
    
    final_query = """
    DROP TABLE IF EXISTS gold_predictive_features CASCADE;
    CREATE TABLE gold_predictive_features AS
    SELECT 
        -- Primary Key: Unique identifier for each flight
        gfo.dep_airport_code || '_' || gfo.arr_airport_code || '_' || 
        TO_CHAR(gfo.flight_date::DATE, 'YYYYMMDD') || '_' || 
        gfo.dep_time_category AS feature_id,
        
        -- Identifiers
        gfo.dep_airport_code || '_' || gfo.arr_airport_code AS route_id,
        gfo.flight_date::DATE as flight_date,
        gfo.dep_time_category as departure_time_category,
        gfo.dep_time_category_numeric as departure_time_key,
        
        -- Historical Route Performance (30-day trailing)
        COALESCE(rf.route_avg_delay_30d, 0.0) as route_avg_delay_30d,
        COALESCE(rf.route_std_delay_30d, 0.0) as route_std_delay_30d,
        COALESCE(rf.route_cancellation_rate_30d, 0.0) as route_cancellation_rate_30d,
        
        -- Origin Airport Performance (7-day trailing)
        COALESCE(af_origin.airport_avg_delay_7d, 0.0) as origin_avg_delay_7d,
        COALESCE(af_origin.airport_congestion_7d, 0.0) as origin_congestion_7d,
        
        -- Destination Airport Performance (7-day trailing)
        COALESCE(af_dest.airport_avg_delay_7d, 0.0) as dest_avg_delay_7d,
        
        -- Weather Features (actual conditions on flight date)
        COALESCE(gfo.dep_weather_prcp, 0.0) as origin_prcp,
        COALESCE(gfo.dep_weather_wspd, 0.0) as origin_wspd,
        COALESCE(gfo.dep_weather_tavg, 0.0) as origin_temp,
        COALESCE(gfo.arr_weather_prcp, 0.0) as dest_prcp,
        COALESCE(gfo.arr_weather_wspd, 0.0) as dest_wspd,
        COALESCE(gfo.arr_weather_tavg, 0.0) as dest_temp,
        
        -- Temporal Features
        gfo.day_of_week,
        gfo.is_weekend,
        gfo.is_holiday,
        gfo.month,
        EXTRACT(WEEK FROM gfo.flight_date::DATE)::INT as week_of_year,
        
        -- Aircraft Features
        gfo.aircraft_age,
        gfo.aircraft_model as aircraft_type,
        
        -- Target Variables (for supervised learning)
        gfo.dep_delay_min as actual_dep_delay,
        gfo.arr_delay_min as actual_arr_delay,
        gfo.was_cancelled,
        
        -- Engineered Features (for model interpretability)
        CASE 
            WHEN gfo.dep_weather_prcp > 10 THEN 'Heavy Rain'
            WHEN gfo.dep_weather_prcp > 2 THEN 'Moderate Rain' 
            WHEN gfo.dep_weather_prcp > 0 THEN 'Light Rain'
            ELSE 'No Rain'
        END as origin_rain_category,
        
        CASE 
            WHEN gfo.dep_weather_wspd > 40 THEN 'High Wind'
            WHEN gfo.dep_weather_wspd > 20 THEN 'Moderate Wind'
            ELSE 'Calm'
        END as origin_wind_category,
        
        CASE 
            WHEN gfo.month IN (12,1,2) THEN 'Winter'
            WHEN gfo.month IN (3,4,5) THEN 'Spring'
            WHEN gfo.month IN (6,7,8) THEN 'Summer'
            ELSE 'Fall'
        END as season,
        
        -- Data Quality Indicators
        COALESCE(rf.route_history_days, 0) as route_history_days,
        COALESCE(af_origin.airport_history_days, 0) as origin_history_days,
        COALESCE(af_dest.airport_history_days, 0) as dest_history_days
    
    FROM gold_flight_operations gfo
    
    -- Join route historical features
    LEFT JOIN _route_features rf
        ON gfo.dep_airport_code || '_' || gfo.arr_airport_code = rf.route_id
        AND gfo.flight_date::DATE = rf.flight_date
        AND gfo.dep_time_category = rf.dep_time_category
    
    -- Join origin airport features
    LEFT JOIN _airport_features af_origin
        ON gfo.dep_airport_code = af_origin.airport_code
        AND gfo.flight_date::DATE = af_origin.flight_date
        AND gfo.dep_time_category = af_origin.dep_time_category
    
    -- Join destination airport features
    LEFT JOIN _airport_features af_dest
        ON gfo.arr_airport_code = af_dest.airport_code
        AND gfo.flight_date::DATE = af_dest.flight_date
        AND gfo.dep_time_category = af_dest.dep_time_category
    
    WHERE 
        -- Ensure sufficient historical data for meaningful features
        gfo.flight_date::DATE >= (SELECT MIN(flight_date::DATE) + 30 FROM gold_flight_operations)
        -- Data quality filters
        AND gfo.aircraft_age IS NOT NULL
        AND gfo.dep_delay_min BETWEEN -60 AND 480
        -- Ensure we have minimum historical data
        AND COALESCE(rf.route_history_days, 0) >= 7;  -- At least 7 days of route history
    
    -- Create indexes for efficient querying
    CREATE INDEX idx_gpf_feature_id ON gold_predictive_features(feature_id);
    CREATE INDEX idx_gpf_route_date ON gold_predictive_features(route_id, flight_date);
    CREATE INDEX idx_gpf_date ON gold_predictive_features(flight_date);
    CREATE INDEX idx_gpf_time_category ON gold_predictive_features(departure_time_category);
    CREATE INDEX idx_gpf_targets ON gold_predictive_features(actual_dep_delay, was_cancelled);
    
    ANALYZE gold_predictive_features;
    """
    
    try:
        with engine.begin() as connection:
            for stmt in [s.strip() for s in final_query.split(';') if s.strip()]:
                connection.execute(text(stmt))
                
        with engine.connect() as connection:
            count_result = connection.execute(text("SELECT COUNT(*) FROM gold_predictive_features")).scalar()
        
        print(f"Created gold_predictive_features: {count_result:,} rows")
        
    except SQLAlchemyError as e:
        print(f"Error during Step 5: {e}")
        raise
    
    # --- FINAL VALIDATION & STATISTICS ---
    print("\n" + "=" * 80)
    print("FEATURE TABLE STATISTICS")
    print("=" * 80)
    
    stats_query = """
    SELECT 
        COUNT(*) as total_records,
        COUNT(DISTINCT route_id) as unique_routes,
        COUNT(DISTINCT flight_date) as date_range_days,
        MIN(flight_date) as earliest_date,
        MAX(flight_date) as latest_date,
        AVG(actual_dep_delay) as avg_actual_delay,
        AVG(was_cancelled::INT) as cancellation_rate,
        AVG(route_history_days) as avg_route_history,
        COUNT(*) FILTER (WHERE route_history_days >= 30) as records_with_full_history,
        COUNT(*) FILTER (WHERE route_avg_delay_30d = 0) as records_missing_route_features,
        COUNT(*) FILTER (WHERE origin_avg_delay_7d = 0) as records_missing_origin_features
    FROM gold_predictive_features;
    """
    
    try:
        with engine.connect() as connection:
            stats = connection.execute(text(stats_query)).fetchone()
            print(f"\nTotal Records: {stats[0]:,}")
            print(f"Unique Routes: {stats[1]:,}")
            print(f"Date Range: {stats[2]} days ({stats[3]} to {stats[4]})")
            print(f"\nTarget Statistics:")
            print(f"  Average Delay: {stats[5]:.2f} minutes")
            print(f"  Cancellation Rate: {stats[6]*100:.2f}%")
            print(f"\nFeature Quality:")
            print(f"  Average Route History: {stats[7]:.1f} days")
            print(f"  Records with Full 30-day History: {stats[8]:,} ({stats[8]/stats[0]*100:.1f}%)")
            print(f"  Records Missing Route Features: {stats[9]:,} ({stats[9]/stats[0]*100:.1f}%)")
            print(f"  Records Missing Origin Features: {stats[10]:,} ({stats[10]/stats[0]*100:.1f}%)")
            
    except SQLAlchemyError as e:
        print(f"Warning: Statistics query failed: {e}")
    
    # --- CLEANUP TEMPORARY TABLES ---
    print("\n[Cleanup] Removing temporary tables...")
    cleanup_query = """
    DROP TABLE IF EXISTS _base_daily_aggregates CASCADE;
    DROP TABLE IF EXISTS _route_features CASCADE;
    DROP TABLE IF EXISTS _airport_features CASCADE;
    """
    
    try:
        with engine.begin() as connection:
            for stmt in [s.strip() for s in cleanup_query.split(';') if s.strip()]:
                connection.execute(text(stmt))
        print("✓ Cleanup complete")
    except SQLAlchemyError as e:
        print(f"Warning: Cleanup failed (non-critical): {e}")
    
    print("\n" + "=" * 80)
    print("PIPELINE COMPLETE - gold_predictive_features ready for ML training")
    print("=" * 80)

def gold_aggregation():
    """Execute all gold table creation functions"""
    print("Creating Gold layer tables...")
    
    #create_gold_flight_operations()
    #create_gold_airport_metrics()
    #create_gold_airport_network()
    #create_gold_airline_performance()
    #create_gold_weather_analysis()
    #create_gold_temporal_patterns()
    #create_gold_kpis()
    create_gold_airport_kpis()
    #create_gold_predictive_features()
    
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
        'gold_weather_impact_analysis',
        'gold_temporal_patterns',
        'gold_kpis',
        'gold_airport_kpis',
        'gold_predictive_features'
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