# Configuration settings for the cryptocurrency data processing application

# Base URL for downloading cryptocurrency data
BASE_URL = "https://public.bybit.com/trading"

# Download settings
DEFAULT_DOWNLOAD_THREADS = 10
MAX_RETRY_ATTEMPTS = 3
DOWNLOAD_TIMEOUT = 30  # seconds

# Data directory settings
DATA_DIR = "data"

# Logging settings
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "logs/app.log"

# Database settings
import os
DATABASE_URL = os.environ.get('DATABASE_URL', "postgresql://crypto:cryptopass@db:5432/cryptocurrency_data")  # Use PostgreSQL by default

# Connection pool settings
DB_POOL_SIZE = 10
DB_MAX_OVERFLOW = 20
DB_POOL_RECYCLE = 3600  # seconds

# SQL echo for debugging (set to True to see SQL queries)
DB_ECHO_SQL = False

# Data processing settings
import os
PROCESSOR_WORKERS = os.cpu_count()
DEFAULT_DATA_RETENTION_DAYS = 30  # Keep data for 30 days by default