import pandas as pd
from sqlalchemy import create_engine, inspect, inspect

engine = create_engine('sqlite:///database/flights.db')

def ingest_bronze():
    # Load airports - Silver layer structure
    df = pd.read_csv('data/bronze/airports_geolocation.csv')
    df.to_sql('airports', con=engine, if_exists='replace', index=False)
    
    # Load weather - Silver layer structure  
    df = pd.read_csv('data/bronze/weather_meteo_by_airport.csv')
    df.to_sql('weather_meteo_by_airport', con=engine, if_exists='replace', index=False)
    
    # Load flights (loop through 12 months) - Bronze layer structure with Source column
    for month in range(1, 13):
        df = pd.read_csv(f'data/bronze/us_flights_2023_{month:02d}.csv')
        # Add Source column at the beginning
        df.insert(0, 'Source', f'us_flights_2023_{month:02d}.csv')

        # For first month, replace (create table), for others append
        if_exists = 'replace' if month == 1 else 'append'
        df.to_sql('bronze_us_flights', con=engine, if_exists=if_exists, index=False)
    
    # Load cancelled flights - Bronze layer structure with Source column
    for month in range(1, 13):
        df = pd.read_csv(f'data/bronze/us_cancelled_div_2023_{month:02d}.csv')
        # Add Source column at the beginning
        df.insert(0, 'Source', f'us_cancelled_div_2023_{month:02d}.csv')

        # For first month, replace (create table), for others append
        if_exists = 'replace' if month == 1 else 'append'
        df.to_sql('bronze_us_flights_cancelled_diverted', con=engine, if_exists=if_exists, index=False)
    
    print("Bronze ingestion complete")

    # Show table details with shape and sample data
    print("\n" + "="*80)
    print("DATABASE TABLE OVERVIEW")
    print("="*80)
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    for table in tables:
        print(f"\n🔍 Table: {table}")
        print("-" * 60)
        
        # Read the table
        df_sample = pd.read_sql(f"SELECT * FROM {table} LIMIT 5", engine)
        
        # Get total row count
        count_result = pd.read_sql(f"SELECT COUNT(*) as count FROM {table}", engine)
        total_rows = count_result.iloc[0]['count']
        
        # Get column count
        total_columns = len(df_sample.columns)
        
        print(f"Shape: ({total_rows:,} rows, {total_columns} columns)")
        print(f"Columns: {list(df_sample.columns)}")
        print(f"\nFirst 5 rows:")
        print(df_sample)
        print("-" * 60)

if __name__ == '__main__':
    ingest_bronze()