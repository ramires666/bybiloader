"""
Application Manager for the Cryptocurrency Data Processing Application.

This module provides a centralized manager class for coordinating all application components,
including the downloader, processor, storage, and web UI.
"""

import logging
import os
import threading
import time
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Optional, Callable

from config.config import (
    DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL, 
    DATABASE_URL, LOG_LEVEL, LOG_FORMAT, DEFAULT_DATA_RETENTION_DAYS
)
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.storage.manager import DataManager
from app.web.service import WebService

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)


class ApplicationManager:
    """
    Centralized manager for coordinating all application components.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the application manager.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self._initialized = False
        self._running = False
        self._stop_event = threading.Event()
        
        # Component instances
        self.downloader = None
        self.processor = None
        self.data_manager = None
        self.web_service = None
        
        # Background threads
        self._scheduler_thread = None
        self._download_thread = None
        self._process_thread = None
        
        # Scheduler settings
        self._scheduler_interval = self.config.get('scheduler_interval', 3600)  # 1 hour default
        self._download_scheduler_time = self.config.get('download_time', "02:00")  # 2 AM default
        self._process_scheduler_time = self.config.get('process_time', "03:00")  # 3 AM default
        
        # Date range settings
        self._download_start_date = self.config.get('download_start_date')
        self._download_end_date = self.config.get('download_end_date')
        
    def initialize(self) -> bool:
        """
        Initialize all application components.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Initializing application manager")
            
            # Initialize data directory
            data_dir = self.config.get('data_dir', DATA_DIR)
            os.makedirs(data_dir, exist_ok=True)
            
            # Initialize downloader
            self.downloader = CryptoDataDownloader(
                base_url=self.config.get('base_url', BASE_URL),
                data_dir=data_dir,
                max_threads=self.config.get('threads', DEFAULT_DOWNLOAD_THREADS)
            )
            logger.info("Downloader initialized")

            # Initialize data manager
            self.data_manager = DataManager()
            if not self.data_manager.initialize():
                logger.error("Failed to initialize data manager")
                return False
            logger.info("Data manager initialized")

            # Initialize processor
            self.processor = DataProcessor(data_dir=data_dir, db_service=self.data_manager.db_service)
            logger.info("Processor initialized")
            
            # Initialize web service
            self.web_service = WebService(database_url=self.config.get('database_url', DATABASE_URL))
            if not self.web_service.initialize_database():
                logger.error("Failed to initialize web service")
                return False
            logger.info("Web service initialized")
            
            self._initialized = True
            logger.info("Application manager initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize application manager: {str(e)}")
            return False
    
    def start(self) -> bool:
        """
        Start the application manager and all background threads.
        
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Application manager not initialized")
            return False
            
        if self._running:
            logger.warning("Application manager is already running")
            return True
            
        try:
            logger.info("Starting application manager")
            
            # Reset stop event
            self._stop_event.clear()
            
            # Start scheduler thread
            self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self._scheduler_thread.start()
            logger.info("Scheduler thread started")
            
            self._running = True
            logger.info("Application manager started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start application manager: {str(e)}")
            return False
    
    def stop(self) -> None:
        """
        Stop the application manager and all background threads.
        """
        if not self._running:
            logger.warning("Application manager is not running")
            return
            
        try:
            logger.info("Stopping application manager")
            
            # Signal all threads to stop
            self._stop_event.set()
            
            # Wait for threads to finish
            if self._scheduler_thread and self._scheduler_thread.is_alive():
                self._scheduler_thread.join(timeout=5)
                
            if self._download_thread and self._download_thread.is_alive():
                self._download_thread.join(timeout=5)
                
            if self._process_thread and self._process_thread.is_alive():
                self._process_thread.join(timeout=5)
            
            self._running = False
            logger.info("Application manager stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping application manager: {str(e)}")
    
    def _scheduler_loop(self) -> None:
        """
        Main loop for the scheduler thread.
        """
        logger.info("Scheduler loop started")
        
        while not self._stop_event.is_set():
            try:
                # Get current time
                now = datetime.now()
                current_time = now.strftime("%H:%M")
                
                # Check if it's time to download
                if current_time == self._download_scheduler_time:
                    logger.info("Scheduled download time reached")
                    
                    # Start download in a separate thread
                    if not (self._download_thread and self._download_thread.is_alive()):
                        self._download_thread = threading.Thread(
                            target=self._download_all_cryptos,
                            daemon=True
                        )
                        self._download_thread.start()
                
                # Check if it's time to process
                if current_time == self._process_scheduler_time:
                    logger.info("Scheduled process time reached")
                    
                    # Start processing in a separate thread
                    if not (self._process_thread and self._process_thread.is_alive()):
                        self._process_thread = threading.Thread(
                            target=self._process_all_cryptos,
                            daemon=True
                        )
                        self._process_thread.start()
                
                # Sleep for a short interval before checking again
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {str(e)}")
                time.sleep(60)  # Wait longer on error
        
        logger.info("Scheduler loop stopped")
    
    def _download_all_cryptos(self) -> None:
        """
        Download data for all cryptocurrencies.
        """
        try:
            logger.info("Starting scheduled download for all cryptocurrencies")
            
            # Get available cryptocurrency folders
            crypto_folders = self.downloader.get_crypto_folders()
            
            if not crypto_folders:
                logger.warning("No cryptocurrency folders found for download")
                return
            
            # Set default date range if not specified
            start_date = self._download_start_date
            end_date = self._download_end_date
            
            if not start_date and not end_date:
                # Default to last year if no dates are specified
                end_date = date.today()
                start_date = end_date - timedelta(days=365)
                logger.info(f"No date range specified for scheduled download, defaulting to last year: {start_date} to {end_date}")
            elif not start_date:
                # If only end_date is specified, default to one year before end_date
                start_date = end_date - timedelta(days=365)
                logger.info(f"No start date specified for scheduled download, defaulting to one year before end date: {start_date}")
            elif not end_date:
                # If only start_date is specified, default to today
                end_date = date.today()
                logger.info(f"No end date specified for scheduled download, defaulting to today: {end_date}")
            
            # Download files for each cryptocurrency
            success_count = 0
            for folder in crypto_folders:
                if self._stop_event.is_set():
                    logger.info("Download operation stopped by user")
                    break
                
                success = self.downloader.download_crypto_files_consecutive(
                    folder, start_date, end_date
                )
                if success:
                    success_count += 1
                    logger.info(f"Successfully downloaded files for {folder}")
                else:
                    logger.warning(f"Failed to download files for {folder}")
            
            logger.info(f"Scheduled download completed: {success_count}/{len(crypto_folders)} folders")
            
        except Exception as e:
            logger.error(f"Error in scheduled download: {str(e)}")
    
    def _process_all_cryptos(self, start_date: Optional[date] = None, end_date: Optional[date] = None) -> None:
        """
        Process data for all cryptocurrencies.

        Args:
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files
        """
        try:
            logger.info("Starting scheduled processing for all cryptocurrencies")

            # Set default date range if not specified
            if not start_date and not end_date:
                # Default to last year if no dates are specified
                end_date = date.today()
                start_date = end_date - timedelta(days=365)
                logger.info(f"No date range specified for scheduled processing, defaulting to last year: {start_date} to {end_date}")
            elif not start_date:
                # If only end_date is specified, default to one year before end_date
                start_date = end_date - timedelta(days=365)
                logger.info(f"No start date specified for scheduled processing, defaulting to one year before end date: {start_date}")
            elif not end_date:
                # If only start_date is specified, default to today
                end_date = date.today()
                logger.info(f"No end date specified for scheduled processing, defaulting to today: {end_date}")

            # Get all cryptocurrency directories
            crypto_dirs = [d for d in os.listdir(self.processor.data_dir)
                          if os.path.isdir(os.path.join(self.processor.data_dir, d))]

            if not crypto_dirs:
                logger.warning("No cryptocurrency directories found for processing")
                return

            # Process files for each cryptocurrency
            results = {}
            for crypto_symbol in crypto_dirs:
                if self._stop_event.is_set():
                    logger.info("Processing operation stopped by user")
                    break

                result = self.processor.process_files_for_crypto(crypto_symbol, start_date, end_date)
                results[crypto_symbol] = result

                logger.info(f"Processing result for {crypto_symbol}: "
                           f"Success={result.success}, "
                           f"Files={result.files_processed}, "
                           f"Records={result.records_processed}")

            # Log summary
            successful = sum(1 for r in results.values() if r.success)
            logger.info(f"Scheduled processing completed: {successful}/{len(results)} cryptocurrencies")

        except Exception as e:
            logger.error(f"Error in scheduled processing: {str(e)}")
    
    def download_crypto_data(self, crypto_symbol: Optional[str] = None, 
                            start_date: Optional[date] = None, 
                            end_date: Optional[date] = None) -> Dict[str, Any]:
        """
        Download cryptocurrency data.
        
        Args:
            crypto_symbol: Optional cryptocurrency symbol to download
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files
            
        Returns:
            Dictionary with download status and information
        """
        if not self._initialized:
            return {'success': False, 'message': 'Application not initialized'}
        
        try:
            # Use configured dates if not specified
            if start_date is None:
                start_date = self._download_start_date
            if end_date is None:
                end_date = self._download_end_date
                
            # Set default date range if not specified
            if not start_date and not end_date:
                # Default to last year if no dates are specified
                end_date = date.today()
                start_date = end_date - timedelta(days=365)
                logger.info(f"No date range specified, defaulting to last year: {start_date} to {end_date}")
            elif not start_date:
                # If only end_date is specified, default to one year before end_date
                start_date = end_date - timedelta(days=365)
                logger.info(f"No start date specified, defaulting to one year before end date: {start_date}")
            elif not end_date:
                # If only start_date is specified, default to today
                end_date = date.today()
                logger.info(f"No end date specified, defaulting to today: {end_date}")
            
            if crypto_symbol:
                success = self.downloader.download_crypto_files_consecutive(
                    crypto_symbol, start_date, end_date
                )
                return {
                    'success': success,
                    'symbol': crypto_symbol,
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'message': f"Download for {crypto_symbol} {'completed' if success else 'failed'}"
                }
            else:
                success = self.downloader.download_all_crypto_files_threaded(
                    None, start_date, end_date
                )
                return {
                    'success': success,
                    'symbol': 'all',
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'message': f"Download for all cryptocurrencies {'completed' if success else 'failed'}"
                }
        except Exception as e:
            logger.error(f"Error downloading cryptocurrency data: {str(e)}")
            return {
                'success': False,
                'symbol': crypto_symbol or 'all',
                'message': f"Error downloading data: {str(e)}"
            }
    
    def process_crypto_data(self, crypto_symbol: Optional[str] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Any]:
        """
        Process cryptocurrency data.

        Args:
            crypto_symbol: Optional cryptocurrency symbol to process
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files

        Returns:
            Dictionary with processing status and information
        """
        if not self._initialized:
            return {'success': False, 'message': 'Application not initialized'}
        
        try:
            # Set default date range if not specified
            if not start_date and not end_date:
                # Default to last year if no dates are specified
                end_date = date.today()
                start_date = end_date - timedelta(days=365)
                logger.info(f"No date range specified for processing, defaulting to last year: {start_date} to {end_date}")
            elif not start_date:
                # If only end_date is specified, default to one year before end_date
                start_date = end_date - timedelta(days=365)
                logger.info(f"No start date specified for processing, defaulting to one year before end date: {start_date}")
            elif not end_date:
                # If only start_date is specified, default to today
                end_date = date.today()
                logger.info(f"No end date specified for processing, defaulting to today: {end_date}")

            if crypto_symbol:
                result = self.processor.process_files_for_crypto(crypto_symbol, start_date, end_date)
                return {
                    'success': result.success,
                    'symbol': crypto_symbol,
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'files_processed': result.files_processed,
                    'records_processed': result.records_processed,
                    'errors': result.errors,
                    'processing_time': result.processing_time,
                    'message': f"Processing for {crypto_symbol} {'completed' if result.success else 'failed'}"
                }
            else:
                results = self.processor.process_files_for_all_cryptos()

                # Aggregate results
                total_files = sum(r.files_processed for r in results.values())
                total_records = sum(r.records_processed for r in results.values())
                all_errors = []
                for r in results.values():
                    all_errors.extend(r.errors)

                all_successful = all(r.success for r in results.values())

                return {
                    'success': all_successful,
                    'symbol': 'all',
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'files_processed': total_files,
                    'records_processed': total_records,
                    'errors': all_errors,
                    'message': f"Processing for all cryptocurrencies {'completed' if all_successful else 'failed'}"
                }
        except Exception as e:
            logger.error(f"Error processing cryptocurrency data: {str(e)}")
            return {
                'success': False,
                'symbol': crypto_symbol or 'all',
                'message': f"Error processing data: {str(e)}"
            }
    
    def get_application_status(self) -> Dict[str, Any]:
        """
        Get the current status of the application.
        
        Returns:
            Dictionary with application status information
        """
        if not self._initialized:
            return {'initialized': False, 'running': False}
        
        try:
            # Get data statistics
            data_stats = self.web_service.get_data_statistics()
            
            # Get download progress
            download_progress = self.web_service.get_download_progress()
            
            # Get current settings
            settings = self.web_service.get_current_settings()
            
            return {
                'initialized': True,
                'running': self._running,
                'data_statistics': data_stats,
                'download_progress': download_progress,
                'settings': settings,
                'scheduler': {
                    'interval': self._scheduler_interval,
                    'download_time': self._download_scheduler_time,
                    'process_time': self._process_scheduler_time
                },
                'date_range': {
                    'start_date': self._download_start_date.isoformat() if self._download_start_date else None,
                    'end_date': self._download_end_date.isoformat() if self._download_end_date else None
                }
            }
        except Exception as e:
            logger.error(f"Error getting application status: {str(e)}")
            return {
                'initialized': True,
                'running': self._running,
                'error': str(e)
            }
    
    def update_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update application settings.
        
        Args:
            settings: Dictionary of settings to update
            
        Returns:
            Dictionary with update status
        """
        if not self._initialized:
            return {'success': False, 'message': 'Application not initialized'}
        
        try:
            # Update scheduler settings if provided
            if 'scheduler_interval' in settings:
                self._scheduler_interval = settings['scheduler_interval']
            
            if 'download_time' in settings:
                self._download_scheduler_time = settings['download_time']
            
            if 'process_time' in settings:
                self._process_scheduler_time = settings['process_time']
            
            # Update date range settings if provided
            if 'download_start_date' in settings:
                if settings['download_start_date']:
                    self._download_start_date = datetime.strptime(
                        settings['download_start_date'], "%Y-%m-%d"
                    ).date()
                else:
                    self._download_start_date = None
            
            if 'download_end_date' in settings:
                if settings['download_end_date']:
                    self._download_end_date = datetime.strptime(
                        settings['download_end_date'], "%Y-%m-%d"
                    ).date()
                else:
                    self._download_end_date = None
            
            # Update other settings through web service
            result = self.web_service.update_settings(settings)
            
            return result
        except Exception as e:
            logger.error(f"Error updating settings: {str(e)}")
            return {
                'success': False,
                'message': f"Error updating settings: {str(e)}"
            }
    
    def cleanup_old_data(self, days_to_keep: Optional[int] = None) -> Dict[str, Any]:
        """
        Clean up old data.
        
        Args:
            days_to_keep: Number of days to keep (uses default from config if not specified)
            
        Returns:
            Dictionary with cleanup status
        """
        if not self._initialized:
            return {'success': False, 'message': 'Application not initialized'}
        
        try:
            if days_to_keep is None:
                days_to_keep = DEFAULT_DATA_RETENTION_DAYS
            
            success = self.data_manager.cleanup_old_data(days_to_keep)
            
            return {
                'success': success,
                'days_to_keep': days_to_keep,
                'message': f"Data cleanup {'completed' if success else 'failed'}"
            }
        except Exception as e:
            logger.error(f"Error cleaning up old data: {str(e)}")
            return {
                'success': False,
                'days_to_keep': days_to_keep,
                'message': f"Error cleaning up data: {str(e)}"
            }
    
    def get_available_cryptocurrencies(self) -> List[str]:
        """
        Get a list of available cryptocurrencies.
        
        Returns:
            List of cryptocurrency symbols
        """
        if not self._initialized:
            return []
        
        try:
            return self.web_service.get_available_cryptocurrencies()
        except Exception as e:
            logger.error(f"Error getting available cryptocurrencies: {str(e)}")
            return []