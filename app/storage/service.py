"""
Database service class for managing database operations.
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import func, desc, and_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import DatabaseService as CoreDatabaseService # Import the new class-based DatabaseService
from .models import RawTradeData, AggregatedMinuteData, Base

logger = logging.getLogger(__name__)


class DatabaseService:
    """
    Service class for database operations.
    """
    
    def __init__(self, core_db_service: Optional[CoreDatabaseService] = None):
        """
        Initialize the database service.
        """
        self.core_db_service = core_db_service or CoreDatabaseService()
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize the database and create tables.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self._initialized = self.core_db_service.initialize()
            if self._initialized:
                logger.info("Database service initialized successfully")
            else:
                logger.error("Failed to initialize core database service")
            return self._initialized
        except Exception as e:
            logger.error(f"Failed to initialize database service: {str(e)}", exc_info=True)
            return False
    
    def create_tables(self) -> None:
        """
        Create all database tables based on the models.
        """
        # Tables are now created during CoreDatabaseService initialization
        logger.info("Tables are created during CoreDatabaseService initialization. No action needed here.")
        pass
    
    def bulk_insert_raw_trades(self, trade_data: List[Dict[str, Any]]) -> bool:
        """
        Bulk insert raw trade data.
        
        Args:
            trade_data: List of trade data dictionaries
            
        Returns:
            True if successful, False otherwise
        """
        if not trade_data:
            return True
        
        try:
            return self.core_db_service.store_raw_trade_data(trade_data)
        except SQLAlchemyError as e:
            logger.error(f"Failed to bulk insert raw trade data: {str(e)}", exc_info=True)
            return False
    
    def bulk_insert_aggregated_data(self, aggregated_data: List[Dict[str, Any]]) -> bool:
        """
        Bulk insert aggregated minute-level data.

        Args:
            aggregated_data: List of aggregated data dictionaries

        Returns:
            True if successful, False otherwise
        """
        if not aggregated_data:
            logger.info("No aggregated data to insert, returning True")
            return True

        logger.info(f"Starting bulk insert of {len(aggregated_data)} aggregated records")
        logger.info(f"Sample data: {aggregated_data[0] if aggregated_data else 'None'}")
        try:
            return self.core_db_service.store_aggregated_minute_data(aggregated_data)
        except SQLAlchemyError as e:
            logger.error(f"Failed to bulk insert aggregated data: {str(e)}", exc_info=True)
            logger.error(f"SQLAlchemy error type: {type(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            raise # Re-raise the exception for full traceback
    
    def get_raw_trades_by_symbol_and_timerange(
        self, 
        symbol: str, 
        start_time: datetime, 
        end_time: datetime,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get raw trade data by symbol and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            limit: Maximum number of records to return
            
        Returns:
            List of trade data dictionaries
        """
        try:
            return self.core_db_service.get_raw_trade_data(symbol, start_time, end_time)
        except SQLAlchemyError as e:
            logger.error(f"Failed to get raw trades: {str(e)}", exc_info=True)
            return []
    
    def get_aggregated_data_by_symbol_and_timerange(
        self, 
        symbol: str, 
        start_time: datetime, 
        end_time: datetime,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get aggregated minute-level data by symbol and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            limit: Maximum number of records to return
            
        Returns:
            List of aggregated data dictionaries
        """
        logger.info(f"get_aggregated_data_by_symbol_and_timerange called with symbol={symbol}, start_time={start_time}, end_time={end_time}, limit={limit}")
        try:
            return self.core_db_service.get_aggregated_minute_data(symbol, start_time, end_time)
        except SQLAlchemyError as e:
            logger.error(f"Failed to get aggregated data: {str(e)}", exc_info=True)
            return []
    
    def get_available_symbols(self) -> List[str]:
        """
        Get list of available symbols in the database.
        
        Returns:
            List of symbol strings
        """
        try:
            return self.core_db_service.get_available_symbols()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get available symbols: {str(e)}", exc_info=True)
            return []
    
    def get_data_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored data.
        
        Returns:
            Dictionary with statistics
        """
        try:
            return self.core_db_service.get_data_statistics()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get data statistics: {str(e)}", exc_info=True)
            return {}
    
    def check_if_data_exists(
        self, 
        symbol: str, 
        start_time: datetime, 
        end_time: datetime,
        data_type: str = 'raw'
    ) -> bool:
        """
        Check if data exists for a specific symbol and time range.
        
        Args:
            symbol: Cryptocurrency symbol
            start_time: Start time
            end_time: End time
            data_type: Type of data ('raw' or 'aggregated')
            
        Returns:
            True if data exists, False otherwise
        """
        try:
            if data_type == 'raw':
                return bool(self.core_db_service.get_raw_trade_data(symbol, start_time, end_time))
            else:
                return bool(self.core_db_service.get_aggregated_minute_data(symbol, start_time, end_time))
        except SQLAlchemyError as e:
            logger.error(f"Failed to check if data exists: {str(e)}", exc_info=True)
            return False
    
    def delete_old_data(self, days_to_keep: int = 30) -> bool:
        """
        Delete data older than specified number of days.

        Args:
            days_to_keep: Number of days to keep

        Returns:
            True if successful, False otherwise
        """
        try:
            return self.core_db_service.delete_old_data(days_to_keep)
        except SQLAlchemyError as e:
            logger.error(f"Failed to delete old data: {str(e)}", exc_info=True)
            return False

    def _verify_bulk_insert_success(self, expected_count: int) -> int:
        """
        Verify that bulk insert was successful by counting records in database.

        Args:
            expected_count: Expected number of records

        Returns:
            Actual count of records in database
        """
        try:
            # This method needs to be implemented in CoreDatabaseService if needed for verification
            logger.warning("Verification method _verify_bulk_insert_success not implemented in CoreDatabaseService")
            return expected_count # Placeholder
        except Exception as e:
            logger.error(f"Failed to verify bulk insert success: {str(e)}", exc_info=True)
            return 0