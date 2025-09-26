"""
Data manager class for coordinating between data processing and storage.
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta

from .database import DatabaseService # Updated import from .service to .database
from ..processor.aggregation import DataAggregator
from ..models import RawTradeData
import config.config as config

logger = logging.getLogger(__name__)


class DataManager:
    """
    Manager class for coordinating data processing and storage operations.
    """
    
    def __init__(self):
        """
        Initialize the data manager.
        """
        self.db_service = DatabaseService()
        self.aggregator = DataAggregator()
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize the data manager and database service.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Initialize database service
            if not self.db_service.initialize():
                logger.error("Failed to initialize database service")
                return False
            
            self._initialized = True
            logger.info("Data manager initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize data manager: {str(e)}")
            return False
    
    def process_and_store_raw_data(self, raw_data: List[Dict[str, Any]]) -> bool:
        """
        Process and store raw trade data.
        
        Args:
            raw_data: List of raw trade data dictionaries
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return False
        
        if not raw_data:
            logger.warning("No raw data to process")
            return True
        
        try:
            # Filter out trdMatchID and RPI fields as required
            filtered_data = []
            for record in raw_data:
                # Create a new dictionary excluding the specified fields
                filtered_record = {k: v for k, v in record.items()
                                 if k not in ['trdMatchID', 'RPI']}
                filtered_data.append(filtered_record)
            
            # Store the filtered raw data
            success = self.db_service.store_raw_trade_data(filtered_data) # Changed to store_raw_trade_data
            
            if success:
                logger.info(f"Successfully processed and stored {len(filtered_data)} raw trade records")
            else:
                logger.error("Failed to store raw trade data")
            
            return success
        except Exception as e:
            logger.error(f"Error processing raw data: {str(e)}", exc_info=True)
            return False
    
    def process_and_store_aggregated_data(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime
    ) -> bool:
        """
        Process raw data into aggregated minute-level data and store it.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time for aggregation
            end_time: End time for aggregation
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return False
        
        try:
            # Get raw data for the specified symbol and time range
            raw_data_dicts = self.db_service.get_raw_trade_data( # Changed to get_raw_trade_data
                symbol, start_time, end_time
            )
            
            if not raw_data_dicts:
                logger.warning(f"No raw data found for {symbol} between {start_time} and {end_time}")
                return True
            
            # Convert raw data dictionaries to RawTradeData objects
            raw_trade_objects = [RawTradeData.from_dict(data) for data in raw_data_dicts]

            # Aggregate the raw data
            aggregated_objects = self.aggregator.aggregate_trades_to_minute_data(raw_trade_objects)

            if not aggregated_objects:
                logger.warning("No aggregated data generated")
                return True

            # Convert to dictionaries for storage
            aggregated_data = [obj.to_dict() for obj in aggregated_objects]
            logger.debug(f"Aggregated data prepared for insertion. Sample: {aggregated_data[0] if aggregated_data else 'No data'}")

            # Store the aggregated data
            success = self.db_service.store_aggregated_minute_data(aggregated_data) # Changed to store_aggregated_minute_data
            
            if success:
                logger.info(f"Successfully processed and stored {len(aggregated_data)} aggregated minute records")
            else:
                logger.error("Failed to store aggregated data")
            
            return success
        except Exception as e:
            logger.error(f"Error processing aggregated data: {str(e)}", exc_info=True)
            return False
    
    def check_data_exists(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
        data_type: str = 'raw'
    ) -> bool:
        """
        Check if data exists for a specific cryptocurrency and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            data_type: Type of data ('raw' or 'aggregated')
            
        Returns:
            True if data exists, False otherwise
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return False
        
        try:
            if data_type == 'raw':
                return bool(self.db_service.get_raw_trade_data(symbol, start_time, end_time)) # Use get_raw_trade_data
            else:
                return bool(self.db_service.get_aggregated_minute_data(symbol, start_time, end_time)) # Use get_aggregated_minute_data
        except Exception as e:
            logger.error(f"Error checking if data exists: {str(e)}", exc_info=True)
            return False
    
    def get_data_for_analysis(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
        data_type: str = 'raw'
    ) -> List[Dict[str, Any]]:
        """
        Get data for analysis.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            data_type: Type of data ('raw' or 'aggregated')
            
        Returns:
            List of data dictionaries
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return []
        
        try:
            if data_type == 'raw':
                return self.db_service.get_raw_trade_data( # Changed to get_raw_trade_data
                    symbol, start_time, end_time
                )
            else:  # aggregated
                return self.db_service.get_aggregated_minute_data( # Changed to get_aggregated_minute_data
                    symbol, start_time, end_time
                )
        except Exception as e:
            logger.error(f"Error getting data for analysis: {str(e)}", exc_info=True)
            return []
    
    def cleanup_old_data(self, days_to_keep: Optional[int] = None) -> bool:
        """
        Clean up or archive old data.
        
        Args:
            days_to_keep: Number of days to keep (uses default from config if not specified)
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return False
        
        try:
            if days_to_keep is None:
                days_to_keep = config.DEFAULT_DATA_RETENTION_DAYS
            
            # Assuming DatabaseService now has a delete_old_data method
            # This method needs to be implemented in DatabaseService
            return self.db_service.delete_old_data(days_to_keep)
        except Exception as e:
            logger.error(f"Error cleaning up old data: {str(e)}", exc_info=True)
            return False
    
    def get_data_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored data.
        
        Returns:
            Dictionary with statistics
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return {}
        
        try:
            # Assuming DatabaseService now has a get_data_statistics method
            return self.db_service.get_data_statistics()
        except Exception as e:
            logger.error(f"Error getting data statistics: {str(e)}", exc_info=True)
            return {}
    
    def get_available_symbols(self) -> List[str]:
        """
        Get list of available symbols in the database.
        
        Returns:
            List of symbol strings
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return []
        
        try:
            # Assuming DatabaseService now has a get_available_symbols method
            return self.db_service.get_available_symbols()
        except Exception as e:
            logger.error(f"Error getting available symbols: {str(e)}", exc_info=True)
            return []
    
    def ensure_data_for_timerange(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime
    ) -> bool:
        """
        Ensure that data exists for a specific symbol and time range.
        If raw data exists but aggregated data doesn't, create aggregated data.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            
        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            logger.error("Data manager not initialized")
            return False
        
        try:
            # Check if raw data exists
            raw_exists = self.check_data_exists(symbol, start_time, end_time, 'raw')
            
            if not raw_exists:
                logger.info(f"No raw data found for {symbol} between {start_time} and {end_time}")
                return True
            
            # Check if aggregated data exists
            agg_exists = self.check_data_exists(symbol, start_time, end_time, 'aggregated')
            
            if not agg_exists:
                logger.info(f"Raw data exists but aggregated data missing for {symbol} between {start_time} and {end_time}")
                return self.process_and_store_aggregated_data(symbol, start_time, end_time)
            
            return True
        except Exception as e:
            logger.error(f"Error ensuring data for time range: {str(e)}", exc_info=True)
            return False