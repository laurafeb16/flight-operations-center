import sys
import os
from sqlalchemy import create_engine
import pandas as pd
import time
from ml.delay_predictor import DelayPredictor, CancellationPredictor

# Add the parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://postgres:334529@localhost:5432/flights'
)

engine = create_engine(DATABASE_URL)

def debug_load_data():
    print("Step 1: Starting to load data...")
    start_time = time.time()
    
    with engine.connect() as conn:
        query = """
        SELECT *
        FROM gold_predictive_features
        WHERE actual_dep_delay IS NOT NULL
        ORDER BY flight_date
        LIMIT 1000
        """
        
        df = pd.read_sql(query, conn)
    
    print(f"Step 1 COMPLETE: Loaded {len(df)} samples in {time.time() - start_time:.2f} seconds")
    return df

def debug_prepare_features(df):
    print("Step 2: Testing feature preparation...")
    start_time = time.time()
    
    # Test with just the feature columns we need
    feature_columns = [
        'route_avg_delay_30d', 'route_std_delay_30d', 'route_cancellation_rate_30d',
        'origin_avg_delay_7d', 'origin_congestion_7d', 'dest_avg_delay_7d',
        'origin_prcp', 'origin_wspd', 'origin_temp', 'dest_prcp', 'dest_wspd',
        'day_of_week', 'is_weekend', 'is_holiday', 'month', 'departure_time_key',
        'aircraft_age', 'route_history_days', 'origin_history_days'
    ]
    
    # Check if all columns exist
    missing_cols = [col for col in feature_columns if col not in df.columns]
    if missing_cols:
        print(f"WARNING: Missing columns: {missing_cols}")
    
    # Use only available columns
    available_cols = [col for col in feature_columns if col in df.columns]
    X = df[available_cols].copy()
    
    print(f"Step 2 COMPLETE: Prepared features in {time.time() - start_time:.2f} seconds")
    return X

def main():
    print("=== DEBUG TRAINING SCRIPT ===")
    
    try:
        # Step 1: Load data
        df = debug_load_data()
        
        # Step 2: Prepare features
        X = debug_prepare_features(df)
        
        # Step 3: Test model initialization
        print("Step 3: Testing model initialization...")
        from ml.delay_predictor import DelayPredictor
        
        model = DelayPredictor()
        print("Step 3 COMPLETE: Model initialized successfully")
        
        # Step 4: Test training on small subset
        print("Step 4: Testing training on small subset...")
        start_time = time.time()
        
        # Use only the first 100 samples for testing
        test_df = df.head(100).copy()
        metrics = model.train(test_df)
        
        print(f"Step 4 COMPLETE: Training finished in {time.time() - start_time:.2f} seconds")
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()