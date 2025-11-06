import pandas as pd
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.pool import NullPool
import os

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql+psycopg2://postgres:334529@localhost:5432/flights'
)

# Use NullPool for batch operations (as you intended)
engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    echo=False 
    )

def create_bronze_tables():
    """Create bronze layer tables with proper schema"""
    
    with engine.connect() as conn:
        # Drop existing tables if they exist
        conn.execute(text("DROP TABLE IF EXISTS bronze_us_flights CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS bronze_us_flights_cancelled_diverted CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS airports CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS weather_meteo_by_airport CASCADE"))
        conn.commit()
        
        # Create airports table
        conn.execute(text("""
            CREATE TABLE airports (
                IATA_CODE VARCHAR(10) PRIMARY KEY,
                AIRPORT TEXT,
                CITY TEXT,
                STATE VARCHAR(5),
                COUNTRY VARCHAR(5),
                LATITUDE NUMERIC,
                LONGITUDE NUMERIC
            )
        """))
        
        # Create weather table:
        conn.execute(text("""
            CREATE TABLE weather_meteo_by_airport (
                id SERIAL PRIMARY KEY,
                time DATE, 
                tavg NUMERIC,
                tmin NUMERIC,
                tmax NUMERIC,
                prcp NUMERIC,
                snow NUMERIC,
                wdir NUMERIC,
                wspd NUMERIC,
                pres NUMERIC,
                airport_id VARCHAR(10) NOT NULL -- Changed to match CSV name
            )
        """))
        
        # Create bronze_us_flights table:
        conn.execute(text("""
            CREATE TABLE bronze_us_flights (
                id SERIAL PRIMARY KEY,
                Source TEXT,
                FlightDate DATE,
                Day_Of_Week INTEGER,
                Airline TEXT,
                Tail_Number TEXT, -- Adjusted from VARCHAR(10)
                Dep_Airport VARCHAR(10), -- Kept as VARCHAR(10) for IATA code
                Dep_CityName TEXT,
                DepTime_label TEXT,
                Dep_Delay NUMERIC,
                Dep_Delay_Tag BOOLEAN,
                Dep_Delay_Type TEXT,
                Arr_Airport VARCHAR(10), -- Kept as VARCHAR(10) for IATA code
                Arr_CityName TEXT,
                Arr_Delay NUMERIC,
                Arr_Delay_Type TEXT,
                Flight_Duration NUMERIC,
                Distance_type TEXT,
                Delay_Carrier NUMERIC,
                Delay_Weather NUMERIC,
                Delay_NAS NUMERIC,
                Delay_Security NUMERIC,
                Delay_LastAircraft NUMERIC,
                Manufacturer TEXT,
                Model TEXT,
                Aircraft_age NUMERIC,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        # Create bronze_us_flights_cancelled_diverted table:
        conn.execute(text("""
            CREATE TABLE bronze_us_flights_cancelled_diverted (
                id SERIAL PRIMARY KEY,
                Source TEXT,
                FlightDate DATE,
                Day_Of_Week INTEGER,
                Airline TEXT,
                Tail_Number TEXT, -- Adjusted from VARCHAR(10)
                Cancelled TEXT,
                Diverted TEXT,
                Dep_Airport VARCHAR(10),
                Dep_CityName TEXT,
                DepTime_label TEXT,
                Dep_Delay NUMERIC,
                Dep_Delay_Tag BOOLEAN,
                Dep_Delay_Type TEXT,
                Arr_Airport VARCHAR(10),
                Arr_CityName TEXT,
                Arr_Delay NUMERIC,
                Arr_Delay_Type TEXT,
                Flight_Duration NUMERIC,
                Distance_type TEXT,
                Delay_Carrier NUMERIC,
                Delay_Weather NUMERIC,
                Delay_NAS NUMERIC,
                Delay_Security NUMERIC,
                Delay_LastAircraft NUMERIC,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        conn.commit()
        print("Bronze tables created successfully.")

def create_bronze_indexes():
    """Create indexes for bronze layer tables"""
    
    with engine.connect() as conn:
        print("Creating indexes for bronze layer...")
        
        # Airports indexes
        conn.execute(text("CREATE INDEX idx_airports_state ON airports(STATE)"))
        conn.execute(text("CREATE INDEX idx_airports_country ON airports(COUNTRY)"))
        
        # Weather indexes
        # Adjusted index names to match the table DDL
        conn.execute(text("CREATE INDEX idx_weather_airport ON weather_meteo_by_airport(airport_id)"))
        conn.execute(text("CREATE INDEX idx_weather_time ON weather_meteo_by_airport(time)"))
        conn.execute(text("CREATE INDEX idx_weather_airport_time ON weather_meteo_by_airport(airport_id, time)"))
        
        # Bronze flights indexes
        conn.execute(text("CREATE INDEX idx_bronze_flights_date ON bronze_us_flights(FlightDate)"))
        conn.execute(text("CREATE INDEX idx_bronze_flights_airline ON bronze_us_flights(airline)"))
        conn.execute(text("CREATE INDEX idx_bronze_flights_dep ON bronze_us_flights(dep_airport)"))
        conn.execute(text("CREATE INDEX idx_bronze_flights_arr ON bronze_us_flights(arr_airport)"))
        conn.execute(text("CREATE INDEX idx_bronze_flights_tail ON bronze_us_flights(Tail_Number)"))
        
        # Bronze cancelled/diverted indexes
        conn.execute(text("CREATE INDEX idx_bronze_cancelled_date ON bronze_us_flights_cancelled_diverted(FlightDate)"))
        conn.execute(text("CREATE INDEX idx_bronze_cancelled_airline ON bronze_us_flights_cancelled_diverted(airline)"))
        conn.execute(text("CREATE INDEX idx_bronze_cancelled_dep ON bronze_us_flights_cancelled_diverted(dep_airport)"))
        conn.execute(text("CREATE INDEX idx_bronze_cancelled_arr ON bronze_us_flights_cancelled_diverted(arr_airport)"))
        
        conn.commit()
        print("Indexes created successfully.")

def ingest_bronze():
    """Ingest data into bronze layer tables"""
    
    # Create tables
    create_bronze_tables()
    
    # Load airports
    print("\nIngesting airports data...")
    df = pd.read_csv('data/bronze/airports_geolocation.csv')
    df.columns = df.columns.str.lower()
    df.to_sql('airports', con=engine, if_exists='append', index=False, method='multi', chunksize=1000)
    print(f"  → Loaded {len(df):,} airports")
    
    # Load weather
    print("\nIngesting weather data...")
    df = pd.read_csv('data/bronze/weather_meteo_by_airport.csv')
    # Convert time column to date only
    if 'time' in df.columns:
        df['time'] = pd.to_datetime(df['time'], errors='coerce').dt.date # Adjusted to .dt.date
    # Drop columns not in the target table schema (wpgt, tsun)
    df = df.drop(columns=['wpgt', 'tsun'], errors='ignore')
    
    df.to_sql('weather_meteo_by_airport', con=engine, if_exists='append', index=False, method='multi', chunksize=5000)
    print(f"  → Loaded {len(df):,} weather records")
    
    # Load flights (loop through 12 months)
    print("\nIngesting flight data...")
    total_flights = 0
    for month in range(1, 13):
        print(f"  Processing month {month:02d}...", end='')
        df = pd.read_csv(f'data/bronze/us_flights_2023_{month:02d}.csv')
        
        # Add Source column
        df.insert(0, 'Source', f'us_flights_2023_{month:02d}.csv')
        
        # Convert date columns
        if 'FlightDate' in df.columns:
            df['FlightDate'] = pd.to_datetime(df['FlightDate'], errors='coerce').dt.date # Adjusted to .dt.date
        
        # Convert boolean columns
        if 'Dep_Delay_Tag' in df.columns:
            df['Dep_Delay_Tag'] = df['Dep_Delay_Tag'].astype(str).str.lower().isin(['true', '1', 'yes'])
        
        df.columns = df.columns.str.lower()
        df.to_sql('bronze_us_flights', con=engine, if_exists='append', index=False, method='multi', chunksize=5000)
        total_flights += len(df)
        print(f" {len(df):,} rows")
    
    print(f" - Total flights loaded: {total_flights:,}")
    
    # Load cancelled/diverted flights
    print("\nIngesting cancelled/diverted flight data...")
    total_cancelled = 0
    for month in range(1, 13):
        print(f"  Processing month {month:02d}...", end='')
        df = pd.read_csv(f'data/bronze/us_cancelled_div_2023_{month:02d}.csv')
        
        # Add Source column
        df.insert(0, 'Source', f'us_cancelled_div_2023_{month:02d}.csv')
        
        # Convert date columns
        if 'FlightDate' in df.columns:
            df['FlightDate'] = pd.to_datetime(df['FlightDate'], errors='coerce').dt.date # Adjusted to .dt.date
        
        # Convert boolean columns
        for col in ['Dep_Delay_Tag', 'Cancelled', 'Diverted']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.lower().isin(['true', '1', 'yes'])
        
        df.columns = df.columns.str.lower()
        df.to_sql('bronze_us_flights_cancelled_diverted', con=engine, if_exists='append', index=False, method='multi', chunksize=5000)
        total_cancelled += len(df)
        print(f" {len(df):,} rows")
    
    print(f" - Total cancelled/diverted loaded: {total_cancelled:,}")
    
    # Create indexes after data load
    create_bronze_indexes()
    
    print("\n" + "="*80)
    print("Bronze ingestion complete.")
    print("="*80)
    
    # Show table details
    show_table_overview()

def show_table_overview():
    """Display overview of all tables"""
    
    print("\n" + "="*80)
    print("DATABASE TABLE OVERVIEW")
    print("="*80)
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    with engine.connect() as conn:
        for table in tables:
            print(f"\nTable: {table}")
            print("-" * 60)
            
            # Get total row count
            count_result = conn.execute(text(f"SELECT COUNT(*) as count FROM {table}"))
            total_rows = count_result.fetchone()[0]
            
            # Read sample data
            df_sample = pd.read_sql(f"SELECT * FROM {table} LIMIT 5", conn)
            total_columns = len(df_sample.columns)
            
            print(f"Shape: ({total_rows:,} rows, {total_columns} columns)")
            print(f"Columns: {list(df_sample.columns)}")
            print(f"\nFirst 5 rows:")
            print(df_sample.to_string())
            print("-" * 60)

if __name__ == '__main__':
    ingest_bronze()