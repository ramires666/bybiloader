"""
CLI Runner for executing application components.
"""
import logging
import datetime
from typing import Optional

from app.manager import ApplicationManager
from app.web.main import create_app as create_web_app

logger = logging.getLogger(__name__)

class CliRunner:
    """
    Executes different components of the cryptocurrency data processing application
    based on command-line arguments.
    """
    def __init__(self, app_manager: ApplicationManager):
        self.app_manager = app_manager

    def run_downloader(self, crypto_symbol: Optional[str] = None, 
                      start_date: Optional[datetime.date] = None, 
                      end_date: Optional[datetime.date] = None) -> bool:
        logger.info("Running in download-only mode")
        result = self.app_manager.download_service.trigger_data_download(crypto_symbol, start_date, end_date)
        return result['success']

    def run_processor(self, crypto_symbol: Optional[str] = None, 
                     start_date: Optional[datetime.date] = None, 
                     end_date: Optional[datetime.date] = None) -> bool:
        logger.info("Running in process-only mode")
        return self.app_manager.processing_service.process_downloaded_data(crypto_symbol, start_date, end_date)

    def run_storage(self, crypto_symbol: Optional[str] = None) -> bool:
        logger.info("Running in storage-only mode")
        # The storage service primarily handles cleanup, which can be triggered via settings
        # For now, we'll just trigger a cleanup of old data
        result = self.app_manager.settings_service.update_settings({'data_retention_days': 30}) # Default cleanup
        return result['success']

    def run_web_ui(self, host: str = "0.0.0.0", port: int = 5000) -> None:
        logger.info(f"Running in web-only mode on {host}:{port}")
        web_app = create_web_app(self.app_manager)
        web_app.run(host=host, port=port, debug=True)

    def run_full_pipeline(self, crypto_symbol: Optional[str] = None, 
                         start_date: Optional[datetime.date] = None, 
                         end_date: Optional[datetime.date] = None) -> bool:
        logger.info("Running in full pipeline mode")
        
        logger.info("Starting download step...")
        download_success = self.run_downloader(crypto_symbol, start_date, end_date)
        if not download_success:
            logger.error("Download step failed.")
            return False

        logger.info("Starting processing step...")
        process_success = self.run_processor(crypto_symbol, start_date, end_date)
        if not process_success:
            logger.error("Processing step failed.")
            return False

        logger.info("Starting storage cleanup step...")
        storage_success = self.run_storage(crypto_symbol)
        if not storage_success:
            logger.error("Storage cleanup step failed.")
            return False

        logger.info("Full data pipeline completed successfully.")
        return True
