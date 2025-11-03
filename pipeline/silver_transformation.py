import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime

engine = create_engine('sqlite:///database/flights.db')

def create_qa_tables():
    """Create QA tables if they don't exist"""
    # Create data_qa table
    pd.DataFrame(columns=['source', 'ingestion_time', 'test', 'row_count']).to_sql(
        'data_qa', con=engine, if_exists='replace', index=False
    )
    
    # Create data_qa_quarantine table structure
    quarantine_columns = [
        'Source', 'Quarantine_time', 'FlightDate', 'Day_Of_Week', 'airline', 
        'Tail_Number', 'dep_airport', 'Dep_CityName', 'DepTime_label', 'Dep_Delay', 
        'Dep_Delay_Tag', 'Dep_Delay_Type', 'arr_airport', 'Arr_CityName', 'Arr_Delay', 
        'Arr_Delay_Type', 'Flight_Duration', 'Distance_type', 'Delay_Carrier', 
        'Delay_Weather', 'Delay_NAS', 'Delay_Security', 'Delay_LastAircraft',
        'Manufacturer', 'Model', 'Aircraft_age', 'Cancelled', 'Diverted']
    pd.DataFrame(columns=quarantine_columns).to_sql(
        'data_qa_quarantine', con=engine, if_exists='replace', index=False
    )
    
    # Create silver_us_flights table structure
    silver_columns = [
        'FlightDate', 'FlightMonth', 'Day_Of_Week', 'airline', 'Tail_Number',
        'dep_airport', 'Dep_CityName', 'Dep_StateName', 'DepTime_label', 'Dep_Delay',
        'Dep_Delay_Tag', 'Dep_Delay_Type', 'arr_airport', 'Arr_CityName', 'Arr_StateName',
        'Arr_Delay', 'Arr_Delay_Type', 'Arr_Delay_Tag', 'Flight_Duration', 'Distance_type',
        'Delay_Carrier', 'Delay_Weather', 'Delay_NAS', 'Delay_Security', 'Delay_LastAircraft',
        'Manufacturer', 'Model', 'Aircraft_age', 'Cancelled', 'Diverted', 'Update_Time'
    ]
    pd.DataFrame(columns=silver_columns).to_sql(
        'silver_us_flights', con=engine, if_exists='replace', index=False
    )

def run_qa_checks(df, source_name):
    """Run QA checks on a dataframe and return failed rows and QA results"""
    qa_results = []
    all_failed_rows = pd.DataFrame()
    current_time = datetime.now()
    
    # Rule 1: day_of_week_null
    day_of_week_null_mask = (df['Day_Of_Week'].isna()) | (df['Day_Of_Week'].astype(str).str.lower() == 'null')
    failed_day_of_week = df[day_of_week_null_mask].copy()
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
    failed_arr_airport['failed_rule'] = 'arr_airport_null'
    all_failed_rows = pd.concat([all_failed_rows, failed_arr_airport], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'arr_airport_null',
        'row_count': len(failed_arr_airport)
    })
    
    # Rule 5: model_null (only for bronze_us_flights)
    if 'Model' in df.columns:
        model_null_mask = (df['Model'].isna()) | (df['Model'].astype(str).str.lower() == 'null')
        failed_model = df[model_null_mask].copy()
        failed_model['failed_rule'] = 'model_null'
        all_failed_rows = pd.concat([all_failed_rows, failed_model], ignore_index=True)
        qa_results.append({
            'source': source_name,
            'ingestion_time': current_time,
            'test': 'model_null',
            'row_count': len(failed_model)
        })
    
    # Rule 6: tail_number_wrong_length
    tail_number_mask = df['Tail_Number'].notna()
    tail_number_mask = tail_number_mask & ((df['Tail_Number'].astype(str).str.len() < 5) | (df['Tail_Number'].astype(str).str.len() > 6))
    failed_tail_number = df[tail_number_mask].copy()
    failed_tail_number['failed_rule'] = 'tail_number_wrong_length'
    all_failed_rows = pd.concat([all_failed_rows, failed_tail_number], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'tail_number_wrong_length',
        'row_count': len(failed_tail_number)
    })
    
    # Rule 7: duplicates
    duplicate_mask = df.duplicated(keep=False)
    failed_duplicates = df[duplicate_mask].copy()
    failed_duplicates['failed_rule'] = 'duplicates'
    all_failed_rows = pd.concat([all_failed_rows, failed_duplicates], ignore_index=True)
    qa_results.append({
        'source': source_name,
        'ingestion_time': current_time,
        'test': 'duplicates',
        'row_count': len(failed_duplicates)
    })
    
    # Remove duplicate failed rows (same row failing multiple rules)
    all_failed_rows = all_failed_rows.drop_duplicates()
    
    return qa_results, all_failed_rows

def silver_transformation():
    """Main transformation function with QA process"""
    create_qa_tables()
    
    all_qa_results = []
    all_quarantine_rows = pd.DataFrame()
    all_valid_rows = pd.DataFrame()
    
    # Process bronze_us_flights
    print("Processing bronze_us_flights...")
    flights_df = pd.read_sql('SELECT * FROM bronze_us_flights', con=engine)
    print(f"Found {len(flights_df):,} rows in bronze_us_flights")
    
    # Add empty cancelled and diverted columns for standardization
    flights_df['Cancelled'] = False
    flights_df['Diverted'] = False
    
    # Fix typo in column name if it exists
    if 'Aicraft_age' in flights_df.columns:
        flights_df = flights_df.rename(columns={'Aicraft_age': 'Aircraft_age'})
    
    # Run QA checks
    qa_results, failed_rows = run_qa_checks(flights_df, 'bronze_us_flights')
    all_qa_results.extend(qa_results)
    
    # Get valid rows (rows that didn't fail any QA check)
    failed_indices = failed_rows.index.unique()
    valid_flights = flights_df[~flights_df.index.isin(failed_indices)].copy()
    all_valid_rows = pd.concat([all_valid_rows, valid_flights], ignore_index=True)
    
    # Add quarantine metadata
    failed_rows['Quarantine_time'] = datetime.now()
    all_quarantine_rows = pd.concat([all_quarantine_rows, failed_rows], ignore_index=True)
    
    # Process bronze_us_flights_cancelled_diverted
    print("Processing bronze_us_flights_cancelled_diverted...")
    cancelled_df = pd.read_sql('SELECT * FROM bronze_us_flights_cancelled_diverted', con=engine)
    print(f"Found {len(cancelled_df):,} rows in bronze_us_flights_cancelled_diverted")
    
    # Run QA checks (excluding model_null rule)
    qa_results, failed_rows = run_qa_checks(cancelled_df, 'bronze_us_flights_cancelled_diverted')
    all_qa_results.extend(qa_results)
    
    # Get valid rows
    failed_indices = failed_rows.index.unique()
    valid_cancelled = cancelled_df[~cancelled_df.index.isin(failed_indices)].copy()
    all_valid_rows = pd.concat([all_valid_rows, valid_cancelled], ignore_index=True)
    
    # Add quarantine metadata
    failed_rows['Quarantine_time'] = datetime.now()
    all_quarantine_rows = pd.concat([all_quarantine_rows, failed_rows], ignore_index=True)
    
    # Save QA results
    qa_df = pd.DataFrame(all_qa_results)
    qa_df.to_sql('data_qa', con=engine, if_exists='append', index=False)
    
    # Save quarantine rows
    if not all_quarantine_rows.empty:
        # Select only columns that exist in quarantine table
        quarantine_cols = ['Source', 'Quarantine_time', 'FlightDate', 'Day_Of_Week', 'airline', 
                          'Tail_Number', 'dep_airport', 'Dep_CityName', 'DepTime_label', 'Dep_Delay', 
                          'Dep_Delay_Tag', 'Dep_Delay_Type', 'arr_airport', 'Arr_CityName', 'Arr_Delay', 
                          'Arr_Delay_Type', 'Flight_Duration', 'Distance_type', 'Delay_Carrier', 
                          'Delay_Weather', 'Delay_NAS', 'Delay_Security', 'Delay_LastAircraft']
        
        # Add optional columns if they exist
        optional_cols = ['Manufacturer', 'Model', 'Aircraft_age', 'Cancelled', 'Diverted']
        for col in optional_cols:
            if col in all_quarantine_rows.columns:
                quarantine_cols.append(col)
        
        quarantine_data = all_quarantine_rows[quarantine_cols].copy()
        quarantine_data.to_sql('data_qa_quarantine', con=engine, if_exists='append', index=False)
    
    # Transform and save valid rows to silver layer
    print("Transforming valid rows to silver layer...")
    if not all_valid_rows.empty:
        # Data type transformations
        silver_data = all_valid_rows.copy()
        silver_data = silver_data.rename(columns={
            'airline': 'Airline',
            'dep_airport': 'Dep_Airport', 
            'arr_airport': 'Arr_Airport'
        })
        silver_data['FlightDate'] = pd.to_datetime(silver_data['FlightDate'], errors='coerce')
        silver_data['FlightMonth'] = silver_data['FlightDate'].dt.to_period('M').dt.to_timestamp()
        silver_data['Day_Of_Week'] = pd.to_numeric(silver_data['Day_Of_Week'], errors='coerce').fillna(0).astype(int)
        silver_data['Update_Time'] = datetime.now()
        
        # Convert delay columns to numeric
        delay_columns = ['Dep_Delay', 'Arr_Delay', 'Flight_Duration', 'Delay_Carrier', 
                        'Delay_Weather', 'Delay_NAS', 'Delay_Security', 'Delay_LastAircraft', 'Aircraft_age']
        for col in delay_columns:
            if col in silver_data.columns:
                silver_data[col] = pd.to_numeric(silver_data[col], errors='coerce').fillna(0)
        
        # Convert boolean columns
        if 'Dep_Delay_Tag' in silver_data.columns:
            silver_data['Dep_Delay_Tag'] = silver_data['Dep_Delay_Tag'].astype(str).str.lower().isin(['true', '1', 'yes'])
        if 'Arr_Delay_Tag' in silver_data.columns:
            silver_data['Arr_Delay_Tag'] = silver_data['Arr_Delay_Tag'].astype(str).str.lower().isin(['true', '1', 'yes'])
        
        # Convert cancelled/diverted to boolean
        silver_data['Cancelled'] = silver_data['Cancelled'].astype(bool)
        silver_data['Diverted'] = silver_data['Diverted'].astype(bool)
        
        # Select only silver layer columns (add missing ones as None)
        silver_columns = ['FlightDate', 'FlightMonth', 'Day_Of_Week', 'airline', 'Tail_Number',
                         'dep_airport', 'Dep_CityName', 'Dep_StateName', 'DepTime_label', 'Dep_Delay',
                         'Dep_Delay_Tag', 'Dep_Delay_Type', 'arr_airport', 'Arr_CityName', 'Arr_StateName',
                         'Arr_Delay', 'Arr_Delay_Type', 'Arr_Delay_Tag', 'Flight_Duration', 'Distance_type',
                         'Delay_Carrier', 'Delay_Weather', 'Delay_NAS', 'Delay_Security', 'Delay_LastAircraft',
                         'Manufacturer', 'Model', 'Aircraft_age', 'Cancelled', 'Diverted', 'Update_Time']
        
        # Add missing columns with None
        for col in silver_columns:
            if col not in silver_data.columns:
                silver_data[col] = None
        
        silver_data = silver_data[silver_columns]
        silver_data.to_sql('silver_us_flights', con=engine, if_exists='append', index=False)
    
    # Print summary
    print(f"\nSilver transformation complete.")
    print(f"Valid rows processed: {len(all_valid_rows):,}")
    print(f"Quarantined rows: {len(all_quarantine_rows):,}")
    print(f"QA tests executed: {len(all_qa_results)}")
    
    # Verify counts match
    bronze_total = len(flights_df) + len(cancelled_df)
    silver_quarantine_total = len(all_valid_rows) + len(all_quarantine_rows)
    
    print(f"\nData Integrity Check:")
    print(f"Bronze total rows: {bronze_total:,}")
    print(f"Silver + Quarantine total: {silver_quarantine_total:,}")
    print(f"Counts match: {bronze_total == silver_quarantine_total}")
    
    # Show QA results summary
    print(f"\nQA Results Summary:")
    print("-" * 50)
    for result in all_qa_results:
        print(f"{result['test']:25} | {result['source']:35} | {result['row_count']:>6} failed rows")

if __name__ == '__main__':
    silver_transformation()