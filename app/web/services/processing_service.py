"""
Service for handling data processing operations.
"""
import logging
import threading # Import threading
from typing import Optional
from datetime import date

from app.processor.processor import DataProcessor

logger = logging.getLogger(__name__)

class ProcessingService:
    """Provides methods for processing downloaded data."""

    def __init__(self, processor: DataProcessor):
        self.processor = processor

    def process_downloaded_data(self, symbol: str = None, start_date: Optional[date] = None, end_date: Optional[date] = None, stop_event: Optional[threading.Event] = None) -> bool:
        try:
            if stop_event and stop_event.is_set():
                logger.info("Processing interrupted by stop event.")
                return False

            logger.info(f"Starting data processing for {'all cryptocurrencies' if symbol is None else symbol}")
            if symbol:
                result = self.processor.process_files_for_crypto(symbol, start_date, end_date)
                return result.success
            else:
                results = self.processor.process_files_for_all_cryptos(start_date, end_date, stop_event=stop_event)
                return all(r.success for r in results.values())
        except Exception as e:
            logger.error(f"Error in process_downloaded_data: {str(e)}")
            return False
