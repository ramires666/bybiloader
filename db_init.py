import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.storage.models import Base, RawTradeData, AggregatedMinuteData
from app.storage.database import get_engine

# Create database engine using the same configuration as the main app
engine = get_engine()

# Create all tables defined in the models
Base.metadata.create_all(engine)

print("Database tables raw_trade_data and aggregated_minute_data created successfully.")