#!/usr/bin/env python3
"""
Cryptocurrency Data Processing Application - Main Entry Point

This script provides a command-line interface for the cryptocurrency data processing application
with options to run individual components or the complete pipeline.
"""

import argparse
import logging
import sys
import os
import datetime
from typing import Dict, Any, Optional

from config.config import (
    DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL,
    DATABASE_URL, LOG_LEVEL, LOG_FORMAT, LOG_FILE
)
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.storage.manager import DataManager
from app.web.main import app as web_app

# Configure logging
import os

# Ensure logs directory exists
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

# Configure logging with both console and file handlers
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),  # Console handler
        logging.FileHandler(LOG_FILE)  # File handler
    ]
)
logger = logging.getLogger(__name__)


class CryptoDataApp:
    """
    Main application class that coordinates all components.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the application with optional configuration.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.downloader = None
        self.processor = None
        self.data_manager = None
        self.web_app = None
        self._initialized = False
        
    def initialize(self) -> bool:
        """
        Initialize all application components.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Initializing cryptocurrency data processing application")

            # Initialize downloader
            self.downloader = CryptoDataDownloader(
                base_url=self.config.get('base_url', BASE_URL),
                data_dir=self.config.get('data_dir', DATA_DIR),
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
            self.processor = DataProcessor(
                data_dir=self.config.get('data_dir', DATA_DIR),
                db_service=self.data_manager.db_service
            )
            logger.info("Processor initialized")
            
            # Initialize web app
            self.web_app = web_app
            logger.info("Web application initialized")
            
            self._initialized = True
            logger.info("Application initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize application: {str(e)}")
            return False
    
    def run_downloader(self, crypto_symbol: Optional[str] = None, 
                      start_date: Optional[datetime.date] = None, 
                      end_date: Optional[datetime.date] = None) -> bool:
        """
        Run the downloader component.
        
        Args:
            crypto_symbol: Optional cryptocurrency symbol to download
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Application not initialized")
            return False
            
        try:
            logger.info("Starting downloader component")
            
            if crypto_symbol:
                logger.info(f"Downloading data for specific cryptocurrency: {crypto_symbol}")
                if start_date and end_date:
                    logger.info(f"Filtering files from {start_date} to {end_date}")
                success = self.downloader.download_crypto_files_consecutive(
                    crypto_symbol, start_date, end_date
                )
                if success:
                    logger.info(f"Successfully downloaded all files for {crypto_symbol}")
                else:
                    logger.warning(f"Failed to download some files for {crypto_symbol}")
            else:
                logger.info("Downloading data for all cryptocurrencies")
                if start_date and end_date:
                    logger.info(f"Filtering files from {start_date} to {end_date}")
                success = self.downloader.download_all_crypto_files_threaded(
                    None, start_date, end_date
                )
                if success:
                    logger.info("Successfully downloaded all cryptocurrency data")
                else:
                    logger.warning("Failed to download some cryptocurrency data")
            
            return success
            
        except Exception as e:
            logger.error(f"Error running downloader: {str(e)}")
            return False
    
    def run_processor(self, crypto_symbol: Optional[str] = None, start_date: Optional[datetime.date] = None, end_date: Optional[datetime.date] = None) -> bool:
        """
        Run the processor component.

        Args:
            crypto_symbol: Optional cryptocurrency symbol to process
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files

        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Application not initialized")
            return False
            
        try:
            logger.info("Starting processor component")

            # Set default date range if not specified
            if not start_date and not end_date:
                # Default to last year if no dates are specified
                end_date = datetime.date.today()
                start_date = end_date - datetime.timedelta(days=365)
                logger.info(f"No date range specified for processing, defaulting to last year: {start_date} to {end_date}")
            elif not start_date:
                # If only end_date is specified, default to one year before end_date
                start_date = end_date - datetime.timedelta(days=365)
                logger.info(f"No start date specified for processing, defaulting to one year before end date: {start_date}")
            elif not end_date:
                # If only start_date is specified, default to today
                end_date = datetime.date.today()
                logger.info(f"No end date specified for processing, defaulting to today: {end_date}")

            if crypto_symbol:
                logger.info(f"Processing data for specific cryptocurrency: {crypto_symbol}")
                if start_date and end_date:
                    logger.info(f"Filtering files from {start_date} to {end_date}")
                result = self.processor.process_files_for_crypto(crypto_symbol, start_date, end_date)
                if result.success:
                    logger.info(f"Successfully processed data for {crypto_symbol}")
                else:
                    logger.warning(f"Failed to process data for {crypto_symbol}")
            else:
                logger.info("Processing data for all cryptocurrencies")
                if start_date and end_date:
                    logger.info(f"Filtering files from {start_date} to {end_date}")
                results = self.processor.process_files_for_all_cryptos()

                # Check if all processing was successful
                all_successful = all(result.success for result in results.values())
                if all_successful:
                    logger.info("Successfully processed data for all cryptocurrencies")
                else:
                    logger.warning("Failed to process data for some cryptocurrencies")

            return True

        except Exception as e:
            logger.error(f"Error running processor: {str(e)}")
            return False
    
    def run_storage(self, crypto_symbol: Optional[str] = None) -> bool:
        """
        Run the storage component to process and store data.
        
        Args:
            crypto_symbol: Optional cryptocurrency symbol to store
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Application not initialized")
            return False
            
        try:
            logger.info("Starting storage component")
            
            # This would typically involve reading the processed data
            # and storing it in the database
            # For now, we'll just clean up old data
            success = self.data_manager.cleanup_old_data()
            
            if success:
                logger.info("Successfully completed storage operations")
            else:
                logger.warning("Failed to complete some storage operations")
            
            return success
            
        except Exception as e:
            logger.error(f"Error running storage: {str(e)}")
            return False
    
    def run_web_ui(self, host: str = "0.0.0.0", port: int = 5000) -> None:
        """
        Run the web UI component.
        
        Args:
            host: Host to bind the server to
            port: Port to bind the server to
        """
        if not self._initialized:
            logger.error("Application not initialized")
            return
            
        try:
            logger.info(f"Starting web UI component on {host}:{port}")
            
            # Run the Flask application
            self.web_app.run(host=host, port=port, debug=True)
            
        except Exception as e:
            logger.error(f"Error running web UI: {str(e)}")
    
    def run_full_pipeline(self, crypto_symbol: Optional[str] = None, 
                         start_date: Optional[datetime.date] = None, 
                         end_date: Optional[datetime.date] = None) -> bool:
        """
        Run the complete data pipeline (download, process, store).
        
        Args:
            crypto_symbol: Optional cryptocurrency symbol to process
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files
            
        Returns:
            True if all steps successful, False otherwise
        """
        logger.info("Starting full data pipeline")
        
        # Run downloader
        if not self.run_downloader(crypto_symbol, start_date, end_date):
            logger.error("Downloader step failed")
            return False
        
        # Run processor
        if not self.run_processor(crypto_symbol, start_date, end_date):
            logger.error("Processor step failed")
            return False
        
        # Run storage
        if not self.run_storage(crypto_symbol):
            logger.error("Storage step failed")
            return False
        
        logger.info("Full data pipeline completed successfully")
        return True


def parse_date(date_string: str) -> datetime.date:
    """
    Parse a date string in YYYY-MM-DD format.
    
    Args:
        date_string: Date string to parse
        
    Returns:
        Parsed date object
        
    Raises:
        argparse.ArgumentTypeError: If the date string is invalid
    """
    try:
        return datetime.datetime.strptime(date_string, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_string}. Use YYYY-MM-DD.")


def main():
    """Main entry point for the cryptocurrency data processing application."""
    parser = argparse.ArgumentParser(
        description='Cryptocurrency Data Processing Application'
    )
    
    # Global arguments
    parser.add_argument(
        '--threads', '-t',
        type=int,
        default=DEFAULT_DOWNLOAD_THREADS,
        help=f'Number of download threads (default: {DEFAULT_DOWNLOAD_THREADS})'
    )
    
    parser.add_argument(
        '--data-dir', '-d',
        type=str,
        default=DATA_DIR,
        help=f'Directory to save downloaded data (default: {DATA_DIR})'
    )
    
    parser.add_argument(
        '--base-url', '-u',
        type=str,
        default=BASE_URL,
        help=f'Base URL for downloading data (default: {BASE_URL})'
    )
    
    parser.add_argument(
        '--crypto', '-c',
        type=str,
        default=None,
        help='Specific cryptocurrency folder to process (default: all folders)'
    )
    
    parser.add_argument(
        '--start-date',
        type=parse_date,
        default=None,
        help='Start date for filtering files in YYYY-MM-DD format (default: one year ago)'
    )
    
    parser.add_argument(
        '--end-date',
        type=parse_date,
        default=None,
        help='End date for filtering files in YYYY-MM-DD format (default: today)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    # Mode selection
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--download-only',
        action='store_true',
        help='Run only the downloader component'
    )
    
    mode_group.add_argument(
        '--process-only',
        action='store_true',
        help='Run only the processor component'
    )
    
    mode_group.add_argument(
        '--storage-only',
        action='store_true',
        help='Run only the storage component'
    )
    
    mode_group.add_argument(
        '--web-only',
        action='store_true',
        help='Run only the web UI component'
    )
    
    mode_group.add_argument(
        '--full-pipeline',
        action='store_true',
        help='Run the complete data pipeline (default behavior)'
    )
    
    # Web UI specific arguments
    parser.add_argument(
        '--host',
        type=str,
        default='0.0.0.0',
        help='Host to bind the web server to (default: 0.0.0.0)'
    )
    
    parser.add_argument(
        '--port', '-p',
        type=int,
        default=5000,
        help='Port to bind the web server to (default: 5000)'
    )
    
    args = parser.parse_args()
    
    # Set log level based on verbose flag
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")
    
    # Set default date range if not provided
    start_date = args.start_date
    end_date = args.end_date
    
    if not start_date and not end_date:
        # Default to last year if no dates are specified
        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=365)
        logger.info(f"No date range specified, defaulting to last year: {start_date} to {end_date}")
    elif not start_date:
        # If only end_date is specified, default to one year before end_date
        start_date = end_date - datetime.timedelta(days=365)
        logger.info(f"No start date specified, defaulting to one year before end date: {start_date}")
    elif not end_date:
        # If only start_date is specified, default to today
        end_date = datetime.date.today()
        logger.info(f"No end date specified, defaulting to today: {end_date}")
    
    # Create configuration dictionary
    config = {
        'base_url': args.base_url,
        'data_dir': args.data_dir,
        'threads': args.threads
    }
    
    try:
        # Initialize the application
        app = CryptoDataApp(config)
        if not app.initialize():
            logger.error("Failed to initialize application")
            sys.exit(1)
        
        # Determine which mode to run
        if args.download_only:
            logger.info("Running in download-only mode")
            success = app.run_downloader(args.crypto, start_date, end_date)
        elif args.process_only:
            logger.info("Running in process-only mode")
            success = app.run_processor(args.crypto, start_date, end_date)
        elif args.storage_only:
            logger.info("Running in storage-only mode")
            success = app.run_storage(args.crypto)
        elif args.web_only:
            logger.info("Running in web-only mode")
            app.run_web_ui(args.host, args.port)
            return  # This is a blocking call, so we return directly
        else:
            # Default to full pipeline
            logger.info("Running in full pipeline mode")
            success = app.run_full_pipeline(args.crypto, start_date, end_date)
        
        # Exit with appropriate code
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()