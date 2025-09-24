"""
Database connection and session management for the cryptocurrency data processing application.
"""
import logging
from typing import Dict, Any, List, Optional
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
import config.config as config

logger = logging.getLogger(__name__)

# Database engine and session factory
_engine = None
_session_factory = None


def initialize_database() -> None:
    """
    Initialize the database connection and create tables.
    """
    global _engine, _session_factory
    
    try:
        # Create database engine with connection pooling
        _engine = create_engine(
            config.DATABASE_URL,
            pool_size=config.DB_POOL_SIZE,
            max_overflow=config.DB_MAX_OVERFLOW,
            pool_pre_ping=True,
            echo=config.DB_ECHO_SQL
        )
        
        # Create session factory
        _session_factory = sessionmaker(bind=_engine)
        
        logger.info("Database connection initialized successfully")
    except SQLAlchemyError as e:
        logger.error(f"Failed to initialize database: {str(e)}")
        raise


def get_engine():
    """
    Get the database engine.
    
    Returns:
        SQLAlchemy engine instance
    """
    if _engine is None:
        initialize_database()
    return _engine


def get_session_factory():
    """
    Get the session factory.
    
    Returns:
        SQLAlchemy session factory
    """
    if _session_factory is None:
        initialize_database()
    return _session_factory


@contextmanager
def get_db_session():
    """
    Context manager for database sessions.

    Yields:
        SQLAlchemy session
    """
    if _session_factory is None:
        initialize_database()

    session = _session_factory()
    try:
        yield session
        logger.info("Committing database session")
        session.commit()
        logger.info("Database session committed successfully")
    except Exception as e:
        session.rollback()
        logger.error(f"Database session error, rolled back: {str(e)}")
        raise
    finally:
        session.close()
        logger.info("Database session closed")



def log_pool_status() -> None:
    """
    Log the current status of the database connection pool.
    
    This function provides information about the connection pool status
    including total connections, available connections, connections in use,
    and overflow connections. It replaces the previous implementation that
    tried to call the non-existent invalid() method.
    """
    try:
        engine = get_engine()
        if engine and engine.pool:
            pool = engine.pool
            logger.info(
                f"Connection pool status - "
                f"Size: {pool.size()}, "
                f"Checked in: {pool.checkedin()}, "
                f"Checked out: {pool.checkedout()}, "
                f"Overflow: {pool.overflow()}"
            )
        else:
            logger.warning("Database engine or pool not available for status logging")
    except Exception as e:
        logger.error(f"Error logging connection pool status: {str(e)}")

def create_tables() -> None:
    """
    Create all database tables based on the models.
    """
    try:
        from .models import Base
        
        # Import all models to ensure they are registered with SQLAlchemy
        from .models import RawTradeData, AggregatedMinuteData
        
        Base.metadata.create_all(bind=get_engine())
        logger.info("Database tables created successfully")
    except SQLAlchemyError as e:
        logger.error(f"Failed to create database tables: {str(e)}")
        raise


def store_raw_trade_data(trade_data: List[Dict[str, Any]]) -> bool:
    """
    Store raw trade data in the database.
    
    Args:
        trade_data: List of trade data dictionaries
        
    Returns:
        True if successful, False otherwise
    """
    try:
        from .models import RawTradeData
        
        with get_db_session() as session:
            # Create model instances
            trades = [
                RawTradeData(
                    timestamp=data.get('timestamp'),
                    symbol=data.get('symbol'),
                    side=data.get('side'),
                    size=data.get('size'),
                    price=data.get('price'),
                    tick_direction=data.get('tickDirection'),
                    gross_value=data.get('grossValue'),
                    home_notional=data.get('homeNotional'),
                    foreign_notional=data.get('foreignNotional')
                )
                for data in trade_data
            ]
            
            # Bulk insert
            session.bulk_save_objects(trades)
            
        logger.info(f"Stored {len(trade_data)} raw trade records")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to store raw trade data: {str(e)}")
        return False


def store_aggregated_minute_data(aggregated_data: List[Dict[str, Any]]) -> bool:
    """
    Store aggregated minute-level data in the database.
    
    Args:
        aggregated_data: List of aggregated data dictionaries
        
    Returns:
        True if successful, False otherwise
    """
    try:
        from .models import AggregatedMinuteData
        
        with get_db_session() as session:
            # Create model instances
            records = [
                AggregatedMinuteData(
                    timestamp=data.get('timestamp'),
                    symbol=data.get('symbol'),
                    buy_volume=data.get('buy_volume'),
                    sell_volume=data.get('sell_volume'),
                    net_volume=data.get('net_volume'),
                    open_price=data.get('open_price'),
                    high_price=data.get('high_price'),
                    low_price=data.get('low_price'),
                    close_price=data.get('close_price')
                )
                for data in aggregated_data
            ]
            
            # Bulk insert
            session.bulk_save_objects(records)
            
        logger.info(f"Stored {len(aggregated_data)} aggregated minute records")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Failed to store aggregated minute data: {str(e)}")
        return False


def get_raw_trade_data(symbol: str, start_time: str, end_time: str) -> List[Dict[str, Any]]:
    """
    Retrieve raw trade data for a specific symbol and time range.
    
    Args:
        symbol: Cryptocurrency symbol
        start_time: Start time in ISO format
        end_time: End time in ISO format
        
    Returns:
        List of trade data dictionaries
    """
    try:
        from .models import RawTradeData
        
        with get_db_session() as session:
            query = session.query(RawTradeData).filter(
                RawTradeData.symbol == symbol,
                RawTradeData.timestamp >= start_time,
                RawTradeData.timestamp <= end_time
            ).order_by(RawTradeData.timestamp)
            
            results = query.all()
            
            # Convert to dictionaries
            return [
                {
                    'timestamp': trade.timestamp,
                    'symbol': trade.symbol,
                    'side': trade.side,
                    'size': trade.size,
                    'price': trade.price,
                    'tick_direction': trade.tick_direction,
                    'gross_value': trade.gross_value,
                    'home_notional': trade.home_notional,
                    'foreign_notional': trade.foreign_notional
                }
                for trade in results
            ]
    except SQLAlchemyError as e:
        logger.error(f"Failed to retrieve raw trade data: {str(e)}")
        return []


def get_aggregated_minute_data(symbol: str, start_time: str, end_time: str) -> List[Dict[str, Any]]:
    """
    Retrieve aggregated minute-level data for a specific symbol and time range.
    
    Args:
        symbol: Cryptocurrency symbol
        start_time: Start time in ISO format
        end_time: End time in ISO format
        
    Returns:
        List of aggregated data dictionaries
    """
    try:
        from .models import AggregatedMinuteData
        
        with get_db_session() as session:
            query = session.query(AggregatedMinuteData).filter(
                AggregatedMinuteData.symbol == symbol,
                AggregatedMinuteData.timestamp >= start_time,
                AggregatedMinuteData.timestamp <= end_time
            ).order_by(AggregatedMinuteData.timestamp)
            
            results = query.all()
            
            # Convert to dictionaries
            return [
                {
                    'timestamp': record.timestamp,
                    'symbol': record.symbol,
                    'buy_volume': record.buy_volume,
                    'sell_volume': record.sell_volume,
                    'net_volume': record.net_volume,
                    'open_price': record.open_price,
                    'high_price': record.high_price,
                    'low_price': record.low_price,
                    'close_price': record.close_price
                }
                for record in results
            ]
    except SQLAlchemyError as e:
        logger.error(f"Failed to retrieve aggregated minute data: {str(e)}")
        return []