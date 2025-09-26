"""
Database connection and session management for the cryptocurrency data processing application.
"""
import logging
import threading # Added this to resolve Pylint error in app/manager.py
from typing import Dict, Any, List, Optional
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
import config.config as config
from datetime import datetime # Import datetime
from .models import Base, RawTradeData, AggregatedMinuteData # Import Base and models
import numpy as np # Import numpy

logger = logging.getLogger(__name__)

class DatabaseService:
    """Manages database connection and operations."""

    def __init__(self, database_url: str = config.DATABASE_URL):
        self.database_url = database_url
        self._engine = None
        self._session_factory = None
        logger.info(f"DatabaseService initialized with URL: {self.database_url}")

    def initialize(self) -> bool:
        """
        Initialize the database connection and create tables.
        """
        try:
            # Create database engine with connection pooling
            self._engine = create_engine(
                self.database_url,
                pool_size=config.DB_POOL_SIZE,
                max_overflow=config.DB_MAX_OVERFLOW,
                pool_pre_ping=True,
                echo=config.DB_ECHO_SQL
            )

            # Create session factory
            self._session_factory = sessionmaker(bind=self._engine)

            # Create tables if they don't exist
            Base.metadata.create_all(bind=self._engine)
            
            logger.info("Database connection and tables initialized successfully")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to initialize database: {str(e)}", exc_info=True)
            return False

    def get_engine(self):
        """
        Get the database engine.
        """
        if self._engine is None:
            self.initialize()
        return self._engine

    def get_session_factory(self):
        """
        Get the session factory.
        """
        if self._session_factory is None:
            self.initialize()
        return self._session_factory

    @contextmanager
    def get_db_session(self):
        """
        Context manager for database sessions.
        """
        if self._session_factory is None:
            self.initialize()

        session = self._session_factory()
        try:
            yield session
            logger.debug("Committing database session")
            session.commit()
            logger.debug("Database session committed successfully")
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error, rolled back: {str(e)}", exc_info=True)
            raise
        finally:
            session.close()
            logger.debug("Database session closed")

    def log_pool_status(self) -> None:
        """
        Log the current status of the database connection pool.
        """
        try:
            engine = self.get_engine()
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
            logger.error(f"Error logging connection pool status: {str(e)}", exc_info=True)

    def create_tables(self) -> None:
        """
        Create all database tables based on the models.
        """
        try:
            Base.metadata.create_all(bind=self.get_engine())
            logger.info("Database tables created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to create database tables: {str(e)}", exc_info=True)
            raise

    def drop_tables(self) -> None:
        """
        Drop all database tables based on the models.
        """
        try:
            Base.metadata.drop_all(bind=self.get_engine())
            logger.info("Database tables dropped successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to drop database tables: {str(e)}", exc_info=True)
            raise
    def store_raw_trade_data(self, trade_data: List[Dict[str, Any]]) -> bool:
        """
        Store raw trade data in the database.
        """
        if not trade_data:
            logger.warning("No raw trade data provided to store.")
            return True # Consider it successful if nothing to store

        try:
            with self.get_db_session() as session:
                trades = [RawTradeData(**data) for data in trade_data]
                session.bulk_save_objects(trades)
            logger.info(f"Stored {len(trade_data)} raw trade records")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to store raw trade data: {str(e)}", exc_info=True)
            return False

    def store_aggregated_minute_data(self, aggregated_data: List[Dict[str, Any]]) -> bool:
        """
        Store aggregated minute-level data in the database.
        """
        if not aggregated_data:
            logger.warning("No aggregated minute data provided to store.")
            return True

        processed_data = [self._convert_numpy_types_to_python(data) for data in aggregated_data]

        try:
            with self.get_db_session() as session:
                records = [AggregatedMinuteData(**data) for data in processed_data]
                session.bulk_save_objects(records)
            logger.info(f"Stored {len(processed_data)} aggregated minute records")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to store aggregated minute data: {str(e)}", exc_info=True)
            return False

    def _convert_numpy_types_to_python(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Converts numpy types in a dictionary to native Python types.
        This is necessary because psycopg2/SQLAlchemy might not correctly handle numpy types
        when inserting into the database.
        """
        converted_data = {}
        for key, value in data.items():
            if isinstance(value, np.generic): # Check for all numpy scalar types
                converted_data[key] = value.item() # Convert to native Python type
            else:
                converted_data[key] = value
        return converted_data

    def get_raw_trade_data(self, symbol: str, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """
        Retrieve raw trade data for a specific symbol and time range.
        """
        try:
            with self.get_db_session() as session:
                query = session.query(RawTradeData).filter(
                    RawTradeData.symbol == symbol,
                    RawTradeData.timestamp >= start_time,
                    RawTradeData.timestamp <= end_time
                ).order_by(RawTradeData.timestamp)
                
                results = query.all()
                return [trade.to_dict() for trade in results] # Assuming RawTradeData has a to_dict method
        except SQLAlchemyError as e:
            logger.error(f"Failed to retrieve raw trade data: {str(e)}", exc_info=True)
            return []

    def get_aggregated_minute_data(self, symbol: str, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """
        Retrieve aggregated minute-level data for a specific symbol and time range.
        """
        try:
            with self.get_db_session() as session:
                query = session.query(AggregatedMinuteData).filter(
                    AggregatedMinuteData.symbol == symbol,
                    AggregatedMinuteData.timestamp >= start_time,
                    AggregatedMinuteData.timestamp <= end_time
                ).order_by(AggregatedMinuteData.timestamp)
                
                results = query.all()
                return [record.to_dict() for record in results] # Assuming AggregatedMinuteData has a to_dict method
        except SQLAlchemyError as e:
            logger.error(f"Failed to retrieve aggregated minute data: {str(e)}", exc_info=True)
            return []