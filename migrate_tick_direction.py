import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from app.storage.database import get_engine

def migrate_tick_direction():
    """
    Migrate the tick_direction column from VARCHAR(10) to VARCHAR(15)
    """
    engine = get_engine()

    with engine.begin() as conn:
        # Alter the column to VARCHAR(15)
        alter_query = text("""
        ALTER TABLE raw_trade_data
        ALTER COLUMN tick_direction TYPE VARCHAR(15);
        """)
        conn.execute(alter_query)

    print("Successfully migrated tick_direction column to VARCHAR(15)")

if __name__ == "__main__":
    migrate_tick_direction()