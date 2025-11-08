import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
from sqlalchemy.pool import NullPool
import os
import time

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql+psycopg2://postgres:334529@localhost:5432/flights'
)

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    echo=False 
    )

def create_silver_tables():
    """Create silver tables with schema matching the bronze layer"""

    with engine.connect() as conn:
        # Drop existing tables
        conn.execute(text("DROP TABLE IF EXISTS data_qa CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS data_qa_quarantine CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS silver_us_flights CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS silver_data_qa_metrics CASCADE"))
        conn.commit()

        # Create data_qa table
        conn.execute(text("""
            CREATE TABLE data_qa (
                id SERIAL PRIMARY KEY,
                source TEXT,
                ingestion_time TIMESTAMP,
                test TEXT,
                row_count INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # Create data_qa_quarantine table
        conn.execute(text("""
            CREATE TABLE data_qa_quarantine (
                id SERIAL PRIMARY KEY,
                source TEXT,
                quarantine_time TIMESTAMP,
                failed_rule TEXT,
                flight_date DATE,
                day_of_week INTEGER,
                airline TEXT,
                tail_number TEXT,
                dep_airport VARCHAR(20),
                dep_city_name TEXT,
                dep_time_label TEXT,
                dep_delay NUMERIC,
                dep_delay_tag BOOLEAN,
                dep_delay_type TEXT,
                arr_airport VARCHAR(20),
                arr_city_name TEXT,
                arr_delay NUMERIC,
                arr_delay_type TEXT,
                flight_duration NUMERIC,
                distance_type TEXT,
                delay_carrier NUMERIC,
                delay_weather NUMERIC,
                delay_nas NUMERIC,
                delay_security NUMERIC,
                delay_last_aircraft NUMERIC,
                manufacturer TEXT,
                model TEXT,
                aircraft_age NUMERIC,
                cancelled BOOLEAN,
                diverted BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # Create silver_us_flights table
        conn.execute(text("""
            CREATE TABLE silver_us_flights (
                id SERIAL PRIMARY KEY,
                flight_date DATE,
                flight_month DATE,
                day_of_week INTEGER,
                airline TEXT,
                tail_number TEXT,
                dep_airport VARCHAR(20),
                dep_city_name TEXT,
                dep_state_name TEXT,
                dep_time_label TEXT,
                dep_delay NUMERIC,
                dep_delay_tag BOOLEAN,
                dep_delay_type TEXT,
                arr_airport VARCHAR(20),
                arr_city_name TEXT,
                arr_state_name TEXT,
                arr_delay NUMERIC,
                arr_delay_tag BOOLEAN,
                arr_delay_type TEXT,
                flight_duration NUMERIC,
                distance_type TEXT,
                delay_carrier NUMERIC,
                delay_weather NUMERIC,
                delay_nas NUMERIC,
                delay_security NUMERIC,
                delay_last_aircraft NUMERIC,
                manufacturer TEXT,
                model TEXT,
                aircraft_age NUMERIC,
                cancelled BOOLEAN,
                diverted BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        # Create data quality metrics
        conn.execute(text("""
            CREATE TABLE silver_data_qa_metrics (
                id SERIAL PRIMARY KEY,
                date DATE,
                table_name TEXT,
                total_records INTEGER,
                quarantined_records INTEGER,
                null_percentage FLOAT,
                duplicate_percentage FLOAT,
                schema_drift_detected BOOLEAN,
                processing_duration_sec FLOAT
            )
        """))

        conn.commit()
        print("Silver tables created successfully.")

def create_silver_indexes():
    """Create indexes for silver layer tables"""

    with engine.connect() as conn:
        print("Creating indexes for silver layer...")

        # Silver flight indexes for gold layer queries
        conn.execute(text("CREATE INDEX idx_silver_flights_date ON silver_us_flights(flight_date)"))
        conn.execute(text("CREATE INDEX idx_silver_flights_airline ON silver_us_flights(airline)"))
        conn.execute(text("CREATE INDEX idx_silver_flights_tail ON silver_us_flights(tail_number)"))
        conn.execute(text("CREATE INDEX idx_silver_flights_dep ON silver_us_flights(dep_airport)"))
        conn.execute(text("CREATE INDEX idx_silver_flights_arr ON silver_us_flights(arr_airport)"))

        # Composite indexes for route-based aggregations
        conn.execute(text("CREATE INDEX idx_silver_flights_dep_arr ON silver_us_flights(dep_airport, arr_airport)"))

        # Composite index for time-series analysis per airline
        conn.execute(text("CREATE INDEX idx_silver_flights_date_airline ON silver_us_flights(flight_date, airline)"))

        conn.commit()
        print("Indexes created successfully.")

def run_qa_checks(df, source_name, exclude_rules=None):
    """Run QA checks on a dataframe and return failed rows and QA results"""
    qa_results = []
    all_failed_rows = pd.DataFrame()
    current_time = datetime.now()
    
    # Rule 1: day_of_week_null
    day_of_week_null_mask = (df['day_of_week'].isna()) | (df['day_of_week'].astype(str).str.lower() == 'null')
    failed_day_of_week = df[day_of_week_null_mask].copy()
    if not failed_day_of_week.empty:
        failed_day_of_week['failed_rule'] = 'day_of_week_null'
        all_failed_rows = pd.concat([all_failed_rows, failed_day_of_week], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'day_of_week_null',
        'row_count': len(failed_day_of_week)
    })
    
    # Rule 2: airline_null
    airline_null_mask = (df['airline'].isna()) | (df['airline'].astype(str).str.lower() == 'null')
    failed_airline = df[airline_null_mask].copy()
    if not failed_airline.empty:
        failed_airline['failed_rule'] = 'airline_null'
        all_failed_rows = pd.concat([all_failed_rows, failed_airline], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'airline_null',
        'row_count': len(failed_airline)
    })
    
    # Rule 3: dep_airport_null
    dep_airport_null_mask = (df['dep_airport'].isna()) | (df['dep_airport'].astype(str).str.lower() == 'null')
    failed_dep_airport = df[dep_airport_null_mask].copy()
    if not failed_dep_airport.empty:
        failed_dep_airport['failed_rule'] = 'dep_airport_null'
        all_failed_rows = pd.concat([all_failed_rows, failed_dep_airport], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'dep_airport_null',
        'row_count': len(failed_dep_airport)
    })
    
    # Rule 4: arr_airport_null
    arr_airport_null_mask = (df['arr_airport'].isna()) | (df['arr_airport'].astype(str).str.lower() == 'null')
    failed_arr_airport = df[arr_airport_null_mask].copy()
    if not failed_arr_airport.empty:
        failed_arr_airport['failed_rule'] = 'arr_airport_null'
        all_failed_rows = pd.concat([all_failed_rows, failed_arr_airport], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'arr_airport_null',
        'row_count': len(failed_arr_airport)
    })
    
    # Rule 5: model_null (only for bronze_us_flights)
    if exclude_rules is None:
        exclude_rules = []

    if 'model_null' not in exclude_rules:
        if 'model' in df.columns:
            model_null_mask = (df['model'].isna()) | (df['model'].astype(str).str.lower() == 'null')
            failed_model = df[model_null_mask].copy()
            if not failed_model.empty:
                failed_model['failed_rule'] = 'model_null'
                all_failed_rows = pd.concat([all_failed_rows, failed_model], ignore_index=True)
            qa_results.append({
                'source': source_name,
                'ingestion_time': current_time,
                'test': 'model_null',
                'row_count': len(failed_model)
            })
    
    # Rule 6: tail_number_wrong_length
    tail_number_mask = df['tail_number'].notna()
    tail_number_mask = tail_number_mask & ((df['tail_number'].astype(str).str.len() < 5) | (df['tail_number'].astype(str).str.len() > 6))
    failed_tail_number = df[tail_number_mask].copy()
    if not failed_tail_number.empty:
        failed_tail_number['failed_rule'] = 'tail_number_wrong_length'
        all_failed_rows = pd.concat([all_failed_rows, failed_tail_number], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'tail_number_wrong_length',
        'row_count': len(failed_tail_number)
    })
   
    # Remove duplicate failed rows (same row failing multiple rules - keep the first instance)
    if not all_failed_rows.empty:
        data_cols = [col for col in all_failed_rows.columns if col not in ['failed_rule', 'source', 'quarantine_time']]
        all_failed_rows = all_failed_rows.drop_duplicates(subset=data_cols)
    
    return qa_results, all_failed_rows

def run_duplicate_qa_check_sql(silver_table_name, source_name, business_key_cols):
    """
    Runs the full-table duplicate check using a memory-efficient SQL-native approach.
    It identifies duplicates based on `business_key_cols`, quarantines them, 
    and deletes them from the silver table.
    """
    print(f"\nStarting full-table duplicate check on {silver_table_name}...")
    current_time = datetime.now()
    qa_results = []
    
    total_valid_query = f"SELECT COUNT(*) FROM {silver_table_name}"
    
    # 1. Identify the 'id's of all duplicate records using SQL Window Functions
    # The CTE (Common Table Expression) ranks records with the same business key.
    # Rank > 1 means it's a duplicate. We want to keep one instance (RANK = 1).
    key_cols_sql = ', '.join(business_key_cols)
    
    # SQL to select the IDs of all duplicate records (keeping the one with the lowest ID)
    duplicate_ids_query = f"""
    WITH RankedFlights AS (
        SELECT
            id,
            {key_cols_sql},
            ROW_NUMBER() OVER (PARTITION BY {key_cols_sql} ORDER BY id) as rn
        FROM {silver_table_name}
    )
    SELECT id
    FROM RankedFlights
    WHERE rn > 1;
    """
    
    # Execute the query to get the IDs of the rows to be quarantined/deleted
    with engine.connect() as conn:
        duplicate_ids_result = conn.execute(text(duplicate_ids_query)).fetchall()
        
    duplicate_ids = [row[0] for row in duplicate_ids_result]
    rows_to_quarantine_delete = len(duplicate_ids)
    
    if rows_to_quarantine_delete == 0:
        print(" - No full-table duplicates found.")
        # Need to fetch the current total count for metrics update
        with engine.connect() as conn:
            final_silver_count = conn.execute(text(total_valid_query)).fetchone()[0]
        return [], 0, final_silver_count
    
    print(f" - Found {rows_to_quarantine_delete:,} duplicate rows (based on: {key_cols_sql}).")
    
    # 2. Quarantine the failed duplicates
    # Use the identified IDs to SELECT the full rows for quarantine
    id_list_str = ', '.join(map(str, duplicate_ids))
    
    # a. Fetch full duplicate data for quarantine table
    # This is the only time we load data, and it's only the duplicate subset.
    query_full_quarantine = f"SELECT * FROM {silver_table_name} WHERE id IN ({id_list_str})"
    full_duplicate_rows = pd.read_sql(query_full_quarantine, con=engine)
    
    # b. Prepare and insert into quarantine table (re-using the logic from silver_transformation)
    full_duplicate_rows['quarantine_time'] = current_time
    full_duplicate_rows['failed_rule'] = 'duplicates_full_table'
    full_duplicate_rows['source'] = source_name
    
    # --- Prepare for Quarantine Insert (using the column mapping logic) ---
    quarantine_cols_mapping = {
        # ... (Include all target columns for data_qa_quarantine table)
        # Using the column mapping from silver_transformation for consistency
        'source': 'source', 'quarantine_time': 'quarantine_time', 'failed_rule': 'failed_rule',
        'flight_date': ['flightdate', 'flight_date'], 'day_of_week': 'day_of_week',
        'airline': 'airline', 'tail_number': 'tail_number', 'dep_airport': 'dep_airport',
        'arr_airport': 'arr_airport', # etc.
    }
    
    quarantine_data = pd.DataFrame()
    for target_col, source_cols in quarantine_cols_mapping.items():
        if not isinstance(source_cols, list): source_cols = [source_cols]
        
        found_source = False
        for src_col in source_cols:
            if src_col in full_duplicate_rows.columns:
                quarantine_data[target_col] = full_duplicate_rows[src_col]
                found_source = True
                break
        if not found_source:
            quarantine_data[target_col] = None # Ensure column exists

    quarantine_data.to_sql('data_qa_quarantine', con=engine, if_exists='append', index=False, chunksize=10000)
    print(f" - Quarantined {rows_to_quarantine_delete:,} duplicate rows.")

    # 3. Delete duplicates from silver_us_flights
    with engine.begin() as conn:
        delete_query = text(f"DELETE FROM {silver_table_name} WHERE id IN ({id_list_str})")
        conn.execute(delete_query)
        
        # Get the final count of valid records remaining in the silver table
        final_silver_count = conn.execute(text(total_valid_query)).fetchone()[0]
        
    print(f" - Removed {rows_to_quarantine_delete:,} duplicate rows from {silver_table_name}.")

    # 4. Add QA metrics for the log table
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'duplicates_full_table',
        'row_count': rows_to_quarantine_delete
    })
    
    return qa_results, rows_to_quarantine_delete, final_silver_count

def transform_to_silver(df):
    """Transform dataframe to silver layer format"""
    silver_data = df.copy()

    # Handle column name variations
    rename_map = {
        'flightdate': 'flight_date',
        'delay_lastaircraft': 'delay_last_aircraft',
        'dep_cityname': 'dep_city_name',
        'arr_cityname': 'arr_city_name',
        'deptime_label': 'dep_time_label'
    }

    for old, new in rename_map.items():
        if old in silver_data.columns and new not in silver_data.columns:
            silver_data = silver_data.rename(columns={old: new})

    # Data type transformations
    silver_data['flight_date'] = pd.to_datetime(silver_data['flight_date'], errors='coerce')
    silver_data['flight_month'] = silver_data['flight_date'].dt.to_period('M').dt.to_timestamp()
    silver_data['day_of_week'] = pd.to_numeric(silver_data['day_of_week'], errors='coerce').fillna(0).astype(int)
    
    # Convert delay columns to numeric
    delay_columns = ['dep_delay', 'arr_delay', 'flight_duration', 'delay_carrier', 
                    'delay_weather', 'delay_nas', 'delay_security', 'delay_last_aircraft', 'aircraft_age']
    for col in delay_columns:
        if col in silver_data.columns:
            silver_data[col] = pd.to_numeric(silver_data[col], errors='coerce').fillna(0)
    
    # Convert boolean columns
    boolean_cols = ['dep_delay_tag', 'cancelled', 'diverted']
    for col in boolean_cols:
        if col in silver_data.columns:
            silver_data[col] = silver_data[col].astype(str).str.lower().isin(['true', '1', 'yes', 't'])

    # Extract state names from city names
    if 'dep_city_name' in silver_data.columns:
        silver_data['dep_state_name'] = silver_data['dep_city_name'].str.extract(r',\s*([A-Z]{2})$')
    
    if 'arr_city_name' in silver_data.columns:
        silver_data['arr_state_name'] = silver_data['arr_city_name'].str.extract(r',\s*([A-Z]{2})$')

    # Select only silver columns
    silver_columns = [
        'flight_date', 'flight_month', 'day_of_week', 'airline', 'tail_number',
        'dep_airport', 'dep_city_name', 'dep_state_name', 'dep_time_label',
        'dep_delay', 'dep_delay_tag', 'dep_delay_type',
        'arr_airport', 'arr_city_name', 'arr_state_name',
        'arr_delay', 'arr_delay_type', 'arr_delay_tag',
        'flight_duration', 'distance_type', 'delay_carrier', 'delay_weather',
        'delay_nas', 'delay_security', 'delay_last_aircraft',
        'manufacturer', 'model', 'aircraft_age',
        'cancelled', 'diverted'
    ]

    # Add missing columns with None
    for col in silver_columns:
        if col not in silver_data.columns:
            silver_data[col] = None
    
    return silver_data[silver_columns]

def silver_transformation():
    """Main transformation function with QA process"""

    create_silver_tables()
    
    all_qa_results = []
    total_valid = 0
    total_quarantine = 0
    quarantine_batch = []

    start_time = time.time()
    
    # Process bronze_us_flights in chunks
    print("Processing bronze_us_flights...")

    # Get total count for progress tracking
    with engine.connect() as conn:
        total_count = conn.execute(text("SELECT COUNT(*) FROM bronze_us_flights")).fetchone()[0]
        print(f"Found {total_count:,} rows in bronze_us_flights")
    
    # Process in chunks to avoid memory issues
    chunk_size = 50000
    offset = 0

    while True:
        # Read chunk
        query = f"SELECT * FROM bronze_us_flights ORDER BY id LIMIT {chunk_size} OFFSET {offset}"
        flights_chunk = pd.read_sql(query, con=engine)

        if flights_chunk.empty:
            break

        print(f"Processing rows {offset:,} to {offset + len(flights_chunk):,}...")

        # Add missing columns for standardization
        flights_chunk['cancelled'] = False
        flights_chunk['diverted'] = False
        flights_chunk['arr_delay_tag'] = False

        # Run QA checks
        qa_results, failed_rows = run_qa_checks(flights_chunk, 'bronze_us_flights')
        all_qa_results.extend(qa_results)
        
        # Get valid rows
        if not failed_rows.empty:
            failed_indices = failed_rows.index.unique()
            valid_flights = flights_chunk[~flights_chunk.index.isin(failed_indices)].copy()

            # Add quarantine metadata
            failed_rows['quarantine_time'] = datetime.now()
            quarantine_batch.append(failed_rows)
            total_quarantine += len(failed_rows)
        else:
            valid_flights = flights_chunk.copy()

        # Transform valid rows
        if not valid_flights.empty:
            silver_data = transform_to_silver(valid_flights)
            # Write to database in chunks
            silver_data.to_sql('silver_us_flights', con=engine, if_exists='append', index=False, chunksize=10000)
            total_valid += len(silver_data)
        
        offset += chunk_size

    print(f" - Processed bronze_us_flights: {total_valid:,} valid, {total_quarantine:,} quarantined.")
    
    
    # Process bronze_us_flights_cancelled_diverted
    print("\nProcessing bronze_us_flights_cancelled_diverted...")

    with engine.connect() as conn:
        total_count = conn.execute(text("SELECT COUNT(*) FROM bronze_us_flights_cancelled_diverted")).fetchone()[0]
        print(f"Found {total_count:,} rows in bronze_us_flights_cancelled_diverted")
    
    offset = 0
    cancelled_valid = 0
    cancelled_quarantine = 0

    while True:
        query = f"SELECT * FROM bronze_us_flights_cancelled_diverted ORDER BY id LIMIT {chunk_size} OFFSET {offset}"
        cancelled_chunk = pd.read_sql(query, con=engine)

        if cancelled_chunk.empty:
            break

        print(f"Processing rows {offset:,} to {offset + len(cancelled_chunk):,}...")
    
        # Add missing columns for cancelled/diverted table
        cancelled_chunk['arr_delay_tag'] = False
        cancelled_chunk['manufacturer'] = None
        cancelled_chunk['model'] = None
        cancelled_chunk['aircraft_age'] = None

        # Run QA checks
        qa_results, failed_rows = run_qa_checks(
            cancelled_chunk, 
            'bronze_us_flights_cancelled_diverted',
            exclude_rules=['model_null']
        )
        all_qa_results.extend(qa_results)
        
        # Get valid rows
        if not failed_rows.empty:
            failed_indices = failed_rows.index.unique()
            valid_cancelled = cancelled_chunk[~cancelled_chunk.index.isin(failed_indices)].copy()
            failed_rows['quarantine_time'] = datetime.now()
            quarantine_batch.append(failed_rows)
            cancelled_quarantine += len(failed_rows)
        else:
            valid_cancelled = cancelled_chunk.copy()

        # Transform valid rows
        if not valid_cancelled.empty:
            silver_data = transform_to_silver(valid_cancelled)
            silver_data.to_sql('silver_us_flights', con=engine, if_exists='append', index=False, chunksize=10000)
            cancelled_valid += len(silver_data)

        offset += chunk_size

    print(f" - Processed bronze_us_flights_cancelled_diverted: {cancelled_valid:,} valid, {cancelled_quarantine:,} quarantined.")
    
    # Save QA results
    print("\nSaving QA results...")
    qa_df = pd.DataFrame(all_qa_results)
    qa_df.to_sql('data_qa', con=engine, if_exists='append', index=False)
    
    # Save quarantine rows
    if quarantine_batch:
        print("Saving quarantined data...")
        all_quarantine_rows = pd.concat(quarantine_batch, ignore_index=True)

        # Select and rename quarantine columns to match table schema
        quarantine_cols_mapping = {
            'source': 'source',
            'quarantine_time': 'quarantine_time', 
            'failed_rule': 'failed_rule',
            'flight_date': ['flightdate', 'flight_date'], # Map to either source column
            'day_of_week': 'day_of_week',
            'airline': 'airline',
            'tail_number': 'tail_number',
            'dep_airport': 'dep_airport',
            'dep_city_name': ['dep_cityname', 'dep_city_name'], # Map to either source column
            'dep_time_label': ['deptime_label', 'dep_time_label'],
            'dep_delay': 'dep_delay',
            'dep_delay_tag': 'dep_delay_tag',
            'dep_delay_type': 'dep_delay_type',
            'arr_airport': 'arr_airport',
            'arr_city_name': ['arr_cityname', 'arr_city_name'],
            'arr_delay': 'arr_delay',
            'arr_delay_type': 'arr_delay_type',
            'flight_duration': 'flight_duration',
            'distance_type': 'distance_type',
            'delay_carrier': 'delay_carrier',
            'delay_weather': 'delay_weather',
            'delay_nas': 'delay_nas',
            'delay_security': 'delay_security',
            'delay_last_aircraft': ['delay_lastaircraft', 'delay_last_aircraft'],
            'manufacturer': 'manufacturer',
            'model': 'model',
            'aircraft_age': 'aircraft_age',
            'cancelled': 'cancelled',
            'diverted': 'diverted'
        }
        
        # Prepare quarantine data with proper column names
        quarantine_data = pd.DataFrame()
        
        # Use a revised loop to handle multiple source column possibilities
        for target_col, source_cols in quarantine_cols_mapping.items():
            # Ensure source_cols is a list for uniform processing
            if not isinstance(source_cols, list):
                source_cols = [source_cols]
                
            found_source = False
            for src_col in source_cols:
                if src_col in all_quarantine_rows.columns:
                    quarantine_data[target_col] = all_quarantine_rows[src_col]
                    found_source = True
                    break
            
            if not found_source:
                # Assign None if no source column is found (e.g., if a column didn't exist in the bronze data)
                quarantine_data[target_col] = None
        
        quarantine_data.to_sql('data_qa_quarantine', con=engine, if_exists='append', index=False, chunksize=10000)

    FLIGHT_BUSINESS_KEY = ['flight_date', 'airline', 'tail_number', 'dep_airport', 'dep_time_label', 'arr_airport', 'arr_delay', 'arr_delay_type', 'dep_time_label', 'flight_duration', 'distance_type']

    duplicate_qa_results, rows_quarantined_by_dup, final_silver_count_after_dup_check = \
        run_duplicate_qa_check_sql(
            silver_table_name='silver_us_flights', 
            source_name='silver_us_flights', # source is the table being checked
            business_key_cols=FLIGHT_BUSINESS_KEY
        )
        
    all_qa_results.extend(duplicate_qa_results)
    
    # Update final totals for summary and metrics
    total_quarantine_all = total_quarantine + cancelled_quarantine + rows_quarantined_by_dup
    # total_valid_all is now the count from the silver table AFTER deletion
    total_valid_all = final_silver_count_after_dup_check

    # Create indexes
    create_silver_indexes()

    # Print summary
    total_valid_all = total_valid + cancelled_valid
    total_quarantine_all = total_quarantine + cancelled_quarantine
    
    with engine.connect() as conn:
        bronze_flights_count = conn.execute(text("SELECT COUNT(*) FROM bronze_us_flights")).fetchone()[0]
        bronze_cancelled_count = conn.execute(text("SELECT COUNT(*) FROM bronze_us_flights_cancelled_diverted")).fetchone()[0]
        bronze_total = bronze_flights_count + bronze_cancelled_count

    silver_quarantine_total = total_valid_all + total_quarantine_all    

    print("\n" + "="*80)
    print(f"Silver transformation complete.")
    print("="*80)
    print(f"Valid rows processed:    {total_valid_all:,}")
    print(f"Quarantined rows:        {total_quarantine_all:,}")
    print(f"QA tests executed:       {len(all_qa_results)}")
    print("\nData Quality Summary:")
    print(f" - Total rows in bronze layer:       {bronze_total:,}")
    print(f" - Total rows in silver layer:       {total_valid_all:,}")
    print(f" - Total rows quarantined:           {total_quarantine_all:,}")
    print(f"Counts match: {bronze_total:,} == {silver_quarantine_total:,}")

    total_records = total_valid_all + total_quarantine_all
    quarantined_records = total_quarantine_all

    processing_duration_sec = time.time() - start_time

    # Calculate null and duplicate percentages
    total_null_failures = sum(
        r['row_count'] for r in all_qa_results if 'null' in r['test']
    )
    null_percentage = (total_null_failures / total_records) * 100 if total_records > 0 else 0.0

    # Calculate duplicate percentage
    duplicate_failures = next(
        (r['row_count'] for r in all_qa_results if r['test'] == 'duplicates'), 0
    )
    duplicate_percentage = (duplicate_failures / total_records) * 100 if total_records > 0 else 0.0

    # Insert data quality metrics
    qa_metrics_record = {
        'date': datetime.now().date(),
        'table_name': 'silver_us_flights',
        'total_records': total_records,
        'quarantined_records': quarantined_records,
        'null_percentage': null_percentage,
        'duplicate_percentage': duplicate_percentage,
        'schema_drift_detected': False,
        'processing_duration_sec': processing_duration_sec
    }

    # Convert to DataFrame and insert
    qa_metrics_df = pd.DataFrame([qa_metrics_record])
    qa_metrics_df.to_sql('silver_data_qa_metrics', con=engine, if_exists='append', index=False)

    # Show QA results summary
    print(f"\n" + "="*80)
    print("QA RESULTS SUMMARY")
    print("="*80)
    qa_summary = pd.DataFrame(all_qa_results).groupby(['test', 'source'])['row_count'].sum().reset_index()
    for _, row in qa_summary.iterrows():
        print(f"{row['test']:30} | {row['source']:40} | {row['row_count']:>8,} failed")

if __name__ == '__main__':
    silver_transformation()