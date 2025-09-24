"""
Web service class for integrating with other application components.

This service provides methods to get data from the database for display,
trigger and monitor data downloads, format data for API responses,
and handle user settings and preferences.
"""

import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta, date

from app.storage.service import DatabaseService
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from config.config import DEFAULT_DOWNLOAD_THREADS, DEFAULT_DATA_RETENTION_DAYS, DATA_DIR

logger = logging.getLogger(__name__)


class WebService:
    """
    Service class for web interface operations.
    """
    
    def __init__(self, database_url: str = None):
        """
        Initialize the web service.
        
        Args:
            database_url: URL for the database connection
        """
        self.db_service = DatabaseService()
        self.downloader = CryptoDataDownloader(
            data_dir=DATA_DIR,
            max_threads=DEFAULT_DOWNLOAD_THREADS
        )
        self.processor = DataProcessor(data_dir=DATA_DIR, db_service=self.db_service)
        self._initialized = False
        
        # Date range settings
        self._download_start_date = None
        # Date range settings
        self._download_start_date = None
        self._download_end_date = None
        
        # Initialize database immediately
        self.initialize_database()
        self._download_end_date = None
        
    def initialize_database(self) -> bool:
        """
        Initialize the database service and create tables.

        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            success = self.db_service.initialize()
            if success:
                # Create database tables
                try:
                    self.db_service.create_tables()
                    logger.info("Database tables created successfully")
                except Exception as e:
                    logger.error(f"Failed to create database tables: {str(e)}")
                    return False
            self._initialized = success
            return success
        return True
    
    def get_available_cryptocurrencies(self) -> List[str]:
        """
        Get a list of available cryptocurrencies.
        
        Returns:
            List of cryptocurrency symbols
        """
        if not self.initialize_database():
            return []
        
        try:
            logger.info(f"Getting symbols from database and downloader")
            # Get symbols from the database
            db_symbols = self.db_service.get_available_symbols()
            logger.info(f"Database symbols: {db_symbols}")
            
            # Also get symbols from the downloader (available for download)
            download_symbols = self.downloader.get_crypto_folders()
            logger.info(f"Downloader symbols: {download_symbols}")
            
            # Combine and deduplicate
            all_symbols = list(set(db_symbols + download_symbols))
            logger.info(f"Combined symbols: {all_symbols}")
            
            return sorted(all_symbols)
        except Exception as e:
            logger.error(f"Error getting available cryptocurrencies: {str(e)}")
            return []
    
    def get_data_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the stored data.
        
        Returns:
            Dictionary with data statistics
        """
        if not self.initialize_database():
            return {}
        
        try:
            return self.db_service.get_data_statistics()
        except Exception as e:
            logger.error(f"Error getting data statistics: {str(e)}")
            return {}
    
    def get_raw_trade_data(
        self, 
        symbol: str, 
        start_time: datetime, 
        end_time: datetime,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get raw trade data for a specific symbol and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start of time range
            end_time: End of time range
            limit: Maximum number of records to return
            
        Returns:
            List of raw trade data dictionaries
        """
        if not self.initialize_database():
            return []
        
        try:
            return self.db_service.get_raw_trades_by_symbol_and_timerange(
                symbol, start_time, end_time, limit
            )
        except Exception as e:
            logger.error(f"Error getting raw trade data: {str(e)}")
            return []
    
    def get_aggregated_data(
        self, 
        symbol: str, 
        start_time: datetime, 
        end_time: datetime,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get aggregated minute-level data for a specific symbol and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start of time range
            end_time: End of time range
            limit: Maximum number of records to return
            
        Returns:
            List of aggregated data dictionaries
        """
        if not self.initialize_database():
            return []
        
        try:
            return self.db_service.get_aggregated_data_by_symbol_and_timerange(
                symbol, start_time, end_time, limit
            )
        except Exception as e:
            logger.error(f"Error getting aggregated data: {str(e)}")
            return []
    
    def trigger_data_download(
        self, 
        symbol: str = None, 
        start_date: Optional[date] = None, 
        end_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Trigger data download for a specific cryptocurrency or all cryptocurrencies.
        
        Args:
            symbol: Cryptocurrency symbol (if None, download all)
            start_date: Optional start date for filtering files
            end_date: Optional end date for filtering files
            
        Returns:
            Dictionary with download status and information
        """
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
            
            if symbol:
                # Download for a specific cryptocurrency with resumability
                success = self.downloader.download(
                    crypto_folder=symbol,
                    start_date=start_date,
                    end_date=end_date,
                    threaded=True,
                    resume=True
                )
                # If download was successful, automatically process the downloaded data
                if success:
                    logger.info("Download completed successfully, starting automatic processing")
                    process_success = self.process_downloaded_data(symbol, start_date, end_date)
                    if process_success:
                        logger.info("Automatic processing completed successfully")
                    else:
                        logger.warning("Automatic processing failed")

                return {
                    'success': success,
                    'symbol': symbol,
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'message': f"Download for {symbol} {'completed' if success else 'failed'}"
                }
            else:
                # Download for all cryptocurrencies with resumability
                success = self.downloader.download(
                    crypto_folders=None,  # Will get all folders
                    start_date=start_date,
                    end_date=end_date,
                    threaded=True,
                    resume=True
                )
                # If download was successful, automatically process the downloaded data
                if success:
                    logger.info("Download completed successfully, starting automatic processing")
                    process_success = self.process_downloaded_data(symbol or None, start_date, end_date)
                    if process_success:
                        logger.info("Automatic processing completed successfully")
                    else:
                        logger.warning("Automatic processing failed")

                return {
                    'success': success,
                    'symbol': symbol or 'all',
                    'start_date': start_date.isoformat() if start_date else None,
                    'end_date': end_date.isoformat() if end_date else None,
                    'message': f"Download for {symbol or 'all'} cryptocurrencies {'completed' if success else 'failed'}"
                }
        except Exception as e:
            logger.error(f"Error triggering data download: {str(e)}")
            return {
                'success': False,
                'symbol': symbol or 'all',
                'message': f"Error triggering download: {str(e)}"
            }
    
    def get_download_progress(self) -> Dict[str, Any]:
        """
        Get the current download progress from the downloader's progress tracking.

        Returns:
            Dictionary with download progress information
        """
        try:
            # Get progress from downloader's progress tracking
            progress_data = self.downloader.current_progress

            # Get available cryptocurrencies for reference
            symbols = self.get_available_cryptocurrencies()

            # Check which symbols have data in the database
            symbols_with_data = []
            if self.initialize_database():
                db_symbols = self.db_service.get_available_symbols()
                symbols_with_data = db_symbols

            # Calculate progress based on completed files
            total_files = len(progress_data.get('completed_files', [])) + len(progress_data.get('failed_files', []))
            completed_files = len(progress_data.get('completed_files', []))

            # If we have crypto folders specified, use those for total count
            crypto_folders = progress_data.get('crypto_folders', [])
            if crypto_folders:
                # Estimate total files based on folders (rough estimate)
                total_symbols = len(crypto_folders)
                downloaded_symbols = len([s for s in crypto_folders if any(f.startswith(s + '/') for f in progress_data.get('completed_files', []))])
            else:
                # Fallback to database-based calculation
                total_symbols = len(symbols)
                downloaded_symbols = len(symbols_with_data)

            progress_percent = (completed_files / total_files * 100) if total_files > 0 else 0

            return {
                'total_symbols': total_symbols,
                'downloaded_symbols': downloaded_symbols,
                'progress_percent': round(progress_percent, 2),
                'symbols_with_data': symbols_with_data,
                'completed_files': len(progress_data.get('completed_files', [])),
                'failed_files': len(progress_data.get('failed_files', [])),
                'in_progress_files': len(progress_data.get('in_progress_files', [])),
                'start_time': progress_data.get('start_time'),
                'end_time': progress_data.get('end_time')
            }
        except Exception as e:
            logger.error(f"Error getting download progress: {str(e)}")
            return {
                'total_symbols': 0,
                'downloaded_symbols': 0,
                'progress_percent': 0,
                'symbols_with_data': [],
                'completed_files': 0,
                'failed_files': 0,
                'in_progress_files': 0,
                'start_time': None,
                'end_time': None
            }

    def process_downloaded_data(self, symbol: str = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> bool:
        """
        Process downloaded cryptocurrency data and insert into database.

        Args:
            symbol: Specific cryptocurrency symbol to process (None for all)
            start_date: Start date for filtering files
            end_date: End date for filtering files

        Returns:
            bool: True if processing was successful, False otherwise
        """
        # Initialize database service
        if not self.initialize_database():
            logger.error("Failed to initialize database for processing")
            return False
        
        try:
            logger.info(f"Starting data processing for {'all cryptocurrencies' if symbol is None else symbol}")

            # Process the downloaded files
            if symbol:
                # Process specific cryptocurrency
                result = self.processor.process_files_for_crypto(symbol, start_date, end_date)
                success = result.success if hasattr(result, 'success') else bool(result)
                if success:
                    logger.info(f"Successfully processed data for {symbol}")
                else:
                    logger.error(f"Failed to process data for {symbol}")
                return success
            else:
                # Process all cryptocurrencies
                results = self.processor.process_files_for_all_cryptos()

                if not results:
                    logger.warning("No processing results returned")
                    return False

                success_count = 0
                for crypto_symbol, result in results.items():
                    try:
                        success = result.success if hasattr(result, 'success') else bool(result)
                        if success:
                            success_count += 1
                            logger.info(f"Successfully processed data for {crypto_symbol}")
                        else:
                            logger.warning(f"Failed to process data for {crypto_symbol}")
                    except Exception as e:
                        logger.error(f"Error processing {crypto_symbol}: {str(e)}")

                logger.info(f"Processed data for {success_count}/{len(results)} cryptocurrencies")
                return success_count > 0

        except Exception as e:
            logger.error(f"Error in process_downloaded_data: {str(e)}")
            return False
    
    def update_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update application settings.
        
        Args:
            settings: Dictionary of settings to update
            
        Returns:
            Dictionary with update status
        """
        try:
            updated_settings = {}
            
            # Update download threads if specified
            if 'download_threads' in settings:
                threads = settings['download_threads']
                if isinstance(threads, int) and threads > 0:
                    self.downloader.max_threads = threads
                    updated_settings['download_threads'] = threads
            
            # Update data retention policy if specified
            if 'data_retention_days' in settings:
                days = settings['data_retention_days']
                if isinstance(days, int) and days > 0:
                    # Apply retention policy
                    if self.initialize_database():
                        self.db_service.delete_old_data(days)
                    updated_settings['data_retention_days'] = days
            
            # Update download start date if specified
            if 'download_start_date' in settings:
                if settings['download_start_date']:
                    try:
                        self._download_start_date = datetime.strptime(
                            settings['download_start_date'], "%Y-%m-%d"
                        ).date()
                        updated_settings['download_start_date'] = settings['download_start_date']
                    except ValueError:
                        logger.error(f"Invalid download_start_date format: {settings['download_start_date']}")
                else:
                    self._download_start_date = None
                    updated_settings['download_start_date'] = None
            
            # Update download end date if specified
            if 'download_end_date' in settings:
                if settings['download_end_date']:
                    try:
                        self._download_end_date = datetime.strptime(
                            settings['download_end_date'], "%Y-%m-%d"
                        ).date()
                        updated_settings['download_end_date'] = settings['download_end_date']
                    except ValueError:
                        logger.error(f"Invalid download_end_date format: {settings['download_end_date']}")
                else:
                    self._download_end_date = None
                    updated_settings['download_end_date'] = None
            
            return {
                'success': True,
                'updated_settings': updated_settings,
                'message': 'Settings updated successfully'
            }
        except Exception as e:
            logger.error(f"Error updating settings: {str(e)}")
            return {
                'success': False,
                'updated_settings': {},
                'message': f"Error updating settings: {str(e)}"
            }
    
    def get_current_settings(self) -> Dict[str, Any]:
        """
        Get current application settings.
        
        Returns:
            Dictionary with current settings
        """
        try:
            return {
                'download_threads': self.downloader.max_threads,
                'data_retention_days': DEFAULT_DATA_RETENTION_DAYS,
                'data_dir': DATA_DIR,
                'download_start_date': self._download_start_date.isoformat() if self._download_start_date else None,
                'download_end_date': self._download_end_date.isoformat() if self._download_end_date else None
            }
        except Exception as e:
            logger.error(f"Error getting current settings: {str(e)}")
            return {}