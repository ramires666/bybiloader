"""
Service for handling application settings.
"""
import logging
from typing import Dict, Any

from app.downloader.downloader import CryptoDataDownloader
from app.storage.service import DatabaseService
from config.config import DEFAULT_DATA_RETENTION_DAYS, DATA_DIR

logger = logging.getLogger(__name__)

class SettingsService:
    """Provides methods for getting and updating application settings."""

    def __init__(self, downloader: CryptoDataDownloader, db_service: DatabaseService):
        self.downloader = downloader
        self.db_service = db_service

    def update_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        try:
            updated_settings = {}
            if 'download_threads' in settings:
                threads = settings['download_threads']
                if isinstance(threads, int) and threads > 0:
                    self.downloader.max_threads = threads
                    updated_settings['download_threads'] = threads
            
            if 'data_retention_days' in settings:
                days = settings['data_retention_days']
                if isinstance(days, int) and days > 0:
                    self.db_service.delete_old_data(days)
                    updated_settings['data_retention_days'] = days

        except (TypeError, ValueError) as e:
            logger.error(f"Error updating settings: {str(e)}")
            return {'success': False, 'message': str(e)}

    def get_current_settings(self) -> Dict[str, Any]:
        try:
            return {
                'download_threads': self.downloader.max_threads,
                'data_retention_days': DEFAULT_DATA_RETENTION_DAYS, # This should be dynamic
                'data_dir': DATA_DIR
            }
        except Exception as e:
            logger.error(f"Error getting current settings: {str(e)}")
            return {}
