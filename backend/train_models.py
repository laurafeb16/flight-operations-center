import sys
import os
from sqlalchemy import create_engine
sys.path.append('..')

from ml.delay_predictor import DelayPredictor, CancellationPredictor
import pandas as pd

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql+psycopg2://postgres:334529@localhost:5432/flights'
)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False
)

def load_training_data():
    """Load gold_predictive_features from PostgreSQL."""
    print("Step 1: Loading data from database...")
    with engine.connect() as conn:
        query = """
        SELECT *
        FROM gold_predictive_features
        WHERE actual_dep_delay IS NOT NULL
        ORDER BY flight_date
        LIMIT 100000
        """
        
        df = pd.read_sql(query, conn)
    
    print(f"Step 1 COMPLETE: Loaded {len(df):,} training samples")
    return df

def main():
    print("="*60)
    print("TRAINING FLIGHT DELAY PREDICTION MODELS")
    print("="*60)
    
    # Load data
    df = load_training_data()
    
    # Train Delay Predictor
    print("\n[1/2] Training Departure Delay Predictor (XGBoost)...")
    delay_model = DelayPredictor()
    delay_metrics = delay_model.train(df)
    delay_model.save()
    
    print("\nFeature Importance (Top 10):")
    print(delay_model.feature_importance.head(10))
    
    # Train Cancellation Predictor
    #print("\n[2/2] Training Cancellation Risk Predictor (LightGBM)...")
    #cancel_model = CancellationPredictor()
    #cancel_metrics = cancel_model.train(df)
    #cancel_model.save()
    
    # Save metrics summary
    import json
    with open('ml/saved/training_report.json', 'w') as f:
        json.dump({
            'delay_model': delay_metrics,
            #'cancellation_model': cancel_metrics
        }, f, indent=2)
    
    print("\n" + "="*60)
    print("TRAINING COMPLETE")
    print("="*60)
    print("Models saved to: ml/saved/")
    print("Metrics saved to: ml/saved/training_report.json")

if __name__ == '__main__':
    main()