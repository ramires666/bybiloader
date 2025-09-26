import sys
import os

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.storage.database import DatabaseService # Import DatabaseService

# Initialize, drop existing tables, and create new ones using DatabaseService
db_service = DatabaseService()
db_service.drop_tables()  # Drop existing tables to ensure a clean state
db_service.initialize()   # Initialize and create tables

print("Database tables raw_trade_data and aggregated_minute_data created successfully.")