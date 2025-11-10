from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from backend.config import settings
import pandas as pd

# Create engine with connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False
)

def get_db_connection():
    """Get database connection"""
    return engine.connect()

def execute_query(query: str, params: dict = None) -> pd.DataFrame:
    """
    Execute a query and return results as DataFrame
    
    Args:
        query: SQL query string
        params: Dictionary of query parameters
        
    Returns:
        pandas DataFrame with query results
    """
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn, params=params)
    return df

def test_connection():
    """Test database connectivity"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False