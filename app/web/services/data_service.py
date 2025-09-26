"""
Service for handling data-related operations.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from app.storage.service import DatabaseService
from app.downloader.downloader import CryptoDataDownloader

logger = logging.getLogger(__name__)

class DataService:
    """Provides methods for accessing and managing trade data."""

    def __init__(self, db_service: DatabaseService, downloader: CryptoDataDownloader):
        self.db_service = db_service
        self.downloader = downloader

    def get_available_cryptocurrencies(self) -> List[str]:
        try:
            db_symbols = self.db_service.get_available_symbols()
            download_symbols = self.downloader.client.get_crypto_folders()
            all_symbols = sorted(list(set(db_symbols + download_symbols)))
            logger.info(f"Found {len(all_symbols)} total unique symbols.")
            return all_symbols
        except Exception as e:
            logger.error(f"Error getting available cryptocurrencies: {str(e)}")
            return []

    def get_data_statistics(self) -> Dict[str, Any]:
        try:
            return self.db_service.get_data_statistics()
        except Exception as e:
            logger.error(f"Error getting data statistics: {str(e)}")
            return {}

    def get_raw_trade_data(self, symbol: str, start_time: datetime, end_time: datetime, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        try:
            return self.db_service.get_raw_trades_by_symbol_and_timerange(symbol, start_time, end_time, limit)
        except Exception as e:
            logger.error(f"Error getting raw trade data: {str(e)}")
            return []

    def get_aggregated_data(self, symbol: str, start_time: datetime, end_time: datetime, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        try:
            return self.db_service.get_aggregated_data_by_symbol_and_timerange(symbol, start_time, end_time, limit)
        except Exception as e:
            logger.error(f"Error getting aggregated data: {str(e)}")
            return []
