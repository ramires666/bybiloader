"""
Service for handling download-related operations.
"""
import logging
import threading # Import threading
from typing import Dict, Any, Optional
from datetime import date, timedelta

from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor

logger = logging.getLogger(__name__)

class DownloadService:
    """Provides methods for triggering and monitoring data downloads."""

    def __init__(self, downloader: CryptoDataDownloader, processor: DataProcessor):
        self.downloader = downloader
        self.processor = processor
        self._download_start_date: Optional[date] = None
        self._download_end_date: Optional[date] = None

    def trigger_data_download(self, symbol: str = None, start_date: Optional[date] = None, end_date: Optional[date] = None, stop_event: Optional[threading.Event] = None) -> Dict[str, Any]:
        try:
            if stop_event and stop_event.is_set():
                logger.info("Download interrupted by stop event.")
                return {'success': False, 'message': 'Download interrupted.'}

            start_date = start_date or self._download_start_date
            end_date = end_date or self._download_end_date

            if not start_date and not end_date:
                end_date = date.today()
                start_date = end_date - timedelta(days=365)
            
            success = self.downloader.download(crypto_folder=symbol, start_date=start_date, end_date=end_date, stop_event=stop_event)

            if success and not (stop_event and stop_event.is_set()):
                self.processor.process_files_for_crypto(symbol, start_date, end_date)

            return {
                'success': success,
                'symbol': symbol or 'all',
                'message': f"Download for {symbol or 'all'} completed."
            }
        except Exception as e:
            logger.error(f"Error triggering data download: {str(e)}")
            return {'success': False, 'message': str(e)}

    def get_download_progress(self) -> Dict[str, Any]:
        try:
            return self.downloader.progress_manager.current_progress
        except Exception as e:
            logger.error(f"Error getting download progress: {str(e)}")
            return {}
