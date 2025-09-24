import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from app.storage.database import get_engine

def check_column():
    """
    Check the data type of the tick_direction column
    """
    engine = get_engine()

    with engine.connect() as conn:
        query = text("""
        SELECT column_name, data_type, character_maximum_length
        FROM information_schema.columns
        WHERE table_name = 'raw_trade_data' AND column_name = 'tick_direction';
        """)
        result = conn.execute(query)
        row = result.fetchone()
        if row:
            print(f"Column: {row[0]}, Type: {row[1]}, Max Length: {row[2]}")
        else:
            print("Column not found")

if __name__ == "__main__":
    check_column()