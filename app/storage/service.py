"""
Database service class for managing database operations.
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy import func, desc, and_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import get_db_session, get_engine
from .models import RawTradeData, AggregatedMinuteData, Base

logger = logging.getLogger(__name__)


class DatabaseService:
    """
    Service class for database operations.
    """
    
    def __init__(self):
        """
        Initialize the database service.
        """
        self._engine = None
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize the database and create tables.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self._engine = get_engine()
            self.create_tables()
            self._initialized = True
            logger.info("Database service initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize database service: {str(e)}")
            return False
    
    def create_tables(self) -> None:
        """
        Create all database tables based on the models.
        """
        try:
            Base.metadata.create_all(bind=self._engine)
            logger.info("Database tables created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to create database tables: {str(e)}")
            raise
    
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
            with get_db_session() as session:
                # Create model instances
                trades = [
                    RawTradeData.from_dict(data)
                    for data in trade_data
                ]
                
                # Bulk insert
                session.bulk_save_objects(trades)
                
            logger.info(f"Bulk inserted {len(trade_data)} raw trade records")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to bulk insert raw trade data: {str(e)}")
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
            with get_db_session() as session:
                logger.info("Got database session for bulk insert")
                # Create model instances
                records = [
                    AggregatedMinuteData.from_dict(data)
                    for data in aggregated_data
                ]
                logger.info(f"Created {len(records)} AggregatedMinuteData model instances")
                logger.info(f"Sample record: {records[0] if records else 'None'}")

                # Bulk insert
                session.bulk_save_objects(records)
                logger.info("Called session.bulk_save_objects")

                # Explicit flush for bulk operations
                session.flush()
                logger.info("Called session.flush() after bulk_save_objects")

                # Verify data is in session
                logger.info(f"Session new objects count: {len(session.new)}")
                logger.info(f"Session dirty objects count: {len(session.dirty)}")

            logger.info(f"Bulk inserted {len(aggregated_data)} aggregated minute records")

            # Verify data was actually committed to database
            verification_count = self._verify_bulk_insert_success(len(aggregated_data))
            logger.info(f"Verification: found {verification_count} records in database after bulk insert")

            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to bulk insert aggregated data: {str(e)}")
            logger.error(f"SQLAlchemy error type: {type(e)}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return False
    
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
            with get_db_session() as session:
                query = session.query(RawTradeData).filter(
                    RawTradeData.symbol == symbol,
                    RawTradeData.timestamp >= start_time,
                    RawTradeData.timestamp <= end_time
                ).order_by(RawTradeData.timestamp)
                
                if limit:
                    query = query.limit(limit)
                
                results = query.all()
                
                # Convert to dictionaries
                return [trade.to_dict() for trade in results]
        except SQLAlchemyError as e:
            logger.error(f"Failed to get raw trades: {str(e)}")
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
        try:
            with get_db_session() as session:
                query = session.query(AggregatedMinuteData).filter(
                    AggregatedMinuteData.symbol == symbol,
                    AggregatedMinuteData.timestamp >= start_time,
                    AggregatedMinuteData.timestamp <= end_time
                ).order_by(AggregatedMinuteData.timestamp)
                
                if limit:
                    query = query.limit(limit)
                
                results = query.all()
                
                # Convert to dictionaries
                return [record.to_dict() for record in results]
        except SQLAlchemyError as e:
            logger.error(f"Failed to get aggregated data: {str(e)}")
            return []
    
    def get_available_symbols(self) -> List[str]:
        """
        Get list of available symbols in the database.
        
        Returns:
            List of symbol strings
        """
        try:
            with get_db_session() as session:
                # Get unique symbols from raw trade data
                symbols = session.query(RawTradeData.symbol).distinct().all()
                return [symbol[0] for symbol in symbols]
        except SQLAlchemyError as e:
            logger.error(f"Failed to get available symbols: {str(e)}")
            return []
    
    def get_data_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored data.
        
        Returns:
            Dictionary with statistics
        """
        try:
            with get_db_session() as session:
                # Count raw trade records
                raw_trade_count = session.query(func.count(RawTradeData.id)).scalar()
                
                # Count aggregated records
                aggregated_count = session.query(func.count(AggregatedMinuteData.id)).scalar()
                
                # Get date range for raw trades
                raw_dates = session.query(
                    func.min(RawTradeData.timestamp).label('min_date'),
                    func.max(RawTradeData.timestamp).label('max_date')
                ).first()
                
                # Get date range for aggregated data
                agg_dates = session.query(
                    func.min(AggregatedMinuteData.timestamp).label('min_date'),
                    func.max(AggregatedMinuteData.timestamp).label('max_date')
                ).first()
                
                # Get unique symbol count
                symbol_count = session.query(func.count(func.distinct(RawTradeData.symbol))).scalar()
                
                return {
                    'raw_trade_count': raw_trade_count,
                    'aggregated_count': aggregated_count,
                    'symbol_count': symbol_count,
                    'raw_trade_date_range': {
                        'min': raw_dates.min_date.isoformat() if raw_dates.min_date else None,
                        'max': raw_dates.max_date.isoformat() if raw_dates.max_date else None
                    },
                    'aggregated_date_range': {
                        'min': agg_dates.min_date.isoformat() if agg_dates.min_date else None,
                        'max': agg_dates.max_date.isoformat() if agg_dates.max_date else None
                    }
                }
        except SQLAlchemyError as e:
            logger.error(f"Failed to get data statistics: {str(e)}")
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
            with get_db_session() as session:
                if data_type == 'raw':
                    count = session.query(func.count(RawTradeData.id)).filter(
                        RawTradeData.symbol == symbol,
                        RawTradeData.timestamp >= start_time,
                        RawTradeData.timestamp <= end_time
                    ).scalar()
                else:  # aggregated
                    count = session.query(func.count(AggregatedMinuteData.id)).filter(
                        AggregatedMinuteData.symbol == symbol,
                        AggregatedMinuteData.timestamp >= start_time,
                        AggregatedMinuteData.timestamp <= end_time
                    ).scalar()
                
                return count > 0
        except SQLAlchemyError as e:
            logger.error(f"Failed to check if data exists: {str(e)}")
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
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)

            with get_db_session() as session:
                # Delete old raw trade data
                raw_deleted = session.query(RawTradeData).filter(
                    RawTradeData.timestamp < cutoff_date
                ).delete()

                # Delete old aggregated data
                agg_deleted = session.query(AggregatedMinuteData).filter(
                    AggregatedMinuteData.timestamp < cutoff_date
                ).delete()

            logger.info(f"Deleted {raw_deleted} raw trade records and {agg_deleted} aggregated records older than {days_to_keep} days")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to delete old data: {str(e)}")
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
            with get_db_session() as session:
                count = session.query(func.count(AggregatedMinuteData.id)).scalar()
                logger.info(f"Database verification: found {count} total aggregated records (expected recent addition of {expected_count})")
                return count
        except SQLAlchemyError as e:
            logger.error(f"Failed to verify bulk insert success: {str(e)}")
            return 0