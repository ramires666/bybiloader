"""
Application Manager for the Cryptocurrency Data Processing Application.
"""

import logging
import os
import threading
from datetime import date
from typing import Dict, Any, Optional

from config.config import (
    DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL, 
    DATABASE_URL, LOG_LEVEL, LOG_FORMAT, PROCESSOR_WORKERS
)
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.storage.manager import DataManager
from app.jobs import JobManager
from app.web.services.data_service import DataService
from app.web.services.download_service import DownloadService
from app.web.services.processing_service import ProcessingService
from app.web.services.settings_service import SettingsService

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format=LOG_FORMAT)
logger = logging.getLogger(__name__)

class ApplicationManager:
    """Centralized manager for coordinating all application components."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._initialized = False
        self.downloader: Optional[CryptoDataDownloader] = None
        self.processor: Optional[DataProcessor] = None
        self.data_manager: Optional[DataManager] = None
        self.job_manager = JobManager()

        # Services
        self.data_service: Optional[DataService] = None
        self.download_service: Optional[DownloadService] = None
        self.processing_service: Optional[ProcessingService] = None
        self.settings_service: Optional[SettingsService] = None
        
    def initialize(self) -> bool:
        try:
            logger.info("Initializing application manager")
            data_dir = self.config.get('data_dir', DATA_DIR)
            os.makedirs(data_dir, exist_ok=True)
            
            self.downloader = CryptoDataDownloader(
                base_url=self.config.get('base_url', BASE_URL),
                data_dir=data_dir,
                max_threads=self.config.get('threads', DEFAULT_DOWNLOAD_THREADS)
            )

            self.data_manager = DataManager()
            if not self.data_manager.initialize():
                return False

            self.processor = DataProcessor(
                data_dir=data_dir, 
                db_service=self.data_manager.db_service,
                max_workers=self.config.get('processor_workers', PROCESSOR_WORKERS)
            )

            # Initialize services
            self.data_service = DataService(self.data_manager.db_service, self.downloader)
            self.download_service = DownloadService(self.downloader, self.processor)
            logger.debug("DownloadService initialized.")
            self.processing_service = ProcessingService(self.processor)
            logger.debug("ProcessingService initialized.")
            self.settings_service = SettingsService(self.downloader, self.data_manager.db_service)
            logger.debug("SettingsService initialized.")

            self._register_jobs()
            self._initialized = True
            logger.info("Application manager initialized successfully.")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize application manager: {e}", exc_info=True)
            return False

    def _register_jobs(self):
        self.job_manager.register_job(name="download", target=self._download_all_cryptos)
        logger.debug("Registered 'download' job.")
        self.job_manager.register_job(name="process", target=self._process_all_cryptos)
        logger.debug("Registered 'process' job.")

    def _download_all_cryptos(self, stop_event: threading.Event, *args, **kwargs):
        if self.download_service:
            self.download_service.trigger_data_download(stop_event=stop_event, *args, **kwargs)

    def _process_all_cryptos(self, stop_event: threading.Event, *args, **kwargs):
        if self.processing_service:
            self.processing_service.process_downloaded_data(stop_event=stop_event, *args, **kwargs)

    def get_application_status(self) -> Dict[str, Any]:
        """
        Retrieves the current status of the application, including service statuses and job information.
        """
        if not self._initialized:
            logger.warning("ApplicationManager not initialized. Returning uninitialized status.")
            return {"initialized": False}

        status = {
            "initialized": self._initialized,
            "data_statistics": self.data_service.get_data_statistics() if self.data_service else {},
            "download_progress": self.download_service.get_download_progress() if self.download_service else {},
            "settings": self.settings_service.get_current_settings() if self.settings_service else {},
            "jobs": self.job_manager.get_all_statuses()
        }
        logger.debug(f"Application status retrieved: {status}")
        return status
