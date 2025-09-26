"""
SQLAlchemy models for the cryptocurrency data processing application.
"""
import logging
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, Integer, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

logger = logging.getLogger(__name__)


class RawTradeData(Base):
    """
    Model for storing raw trade data.
    """
    __tablename__ = 'raw_trade_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(String(10), nullable=False)  # 'Buy' or 'Sell'
    size = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    tick_direction = Column(String(15), nullable=False)
    gross_value = Column(Float, nullable=False)
    home_notional = Column(Float, nullable=False)
    foreign_notional = Column(Float, nullable=False)
    
    # Create composite index for efficient querying by symbol and timestamp
    __table_args__ = (
        Index('idx_symbol_timestamp', 'symbol', 'timestamp'),
    )
    
    def to_dict(self) -> dict:
        """
        Convert model instance to dictionary.
        
        Returns:
            Dictionary representation of the model
        """
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'symbol': self.symbol,
            'side': self.side,
            'size': self.size,
            'price': self.price,
            'tick_direction': self.tick_direction,
            'gross_value': self.gross_value,
            'home_notional': self.home_notional,
            'foreign_notional': self.foreign_notional
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'RawTradeData':
        """
        Create model instance from dictionary.

        Args:
            data: Dictionary containing trade data

        Returns:
            RawTradeData instance
        """
        # Debug logging for incoming data
        logger.debug(f"RawTradeData.from_dict called with data keys: {list(data.keys())}")
        logger.debug(f"RawTradeData.from_dict data: {data}")

        # Parse timestamp if it's a string
        timestamp = data.get('timestamp')
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        tick_direction = data.get('tick_direction')
        if tick_direction is None:
            logger.warning(f"tickDirection is None, checking for tick_direction: {data.get('tick_direction')}")

        return cls(
            timestamp=timestamp,
            symbol=data.get('symbol'),
            side=data.get('side'),
            size=data.get('size'),
            price=data.get('price'),
            tick_direction=data.get('tick_direction'),
            gross_value=data.get('grossValue'),
            home_notional=data.get('homeNotional'),
            foreign_notional=data.get('foreignNotional')
        )
    
    def __repr__(self) -> str:
        return f"<RawTradeData(symbol='{self.symbol}', timestamp='{self.timestamp}', side='{self.side}')>"


class AggregatedMinuteData(Base):
    """
    Model for storing aggregated minute-level data.
    """
    __tablename__ = 'aggregated_minute_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    buy_volume = Column(Float, nullable=False)
    sell_volume = Column(Float, nullable=False)
    net_volume = Column(Float, nullable=False)
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    
    # Create composite index for efficient querying by symbol and timestamp
    __table_args__ = (
        Index('idx_agg_symbol_timestamp', 'symbol', 'timestamp'),
        UniqueConstraint('timestamp', 'symbol', name='uq_agg_timestamp_symbol'),
    )
    
    def to_dict(self) -> dict:
        """
        Convert model instance to dictionary.

        Returns:
            Dictionary representation of the model
        """
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'symbol': self.symbol,
            'buy_volume': self.buy_volume,
            'sell_volume': self.sell_volume,
            'net_volume': self.net_volume,
            'open_price': self.open_price,
            'high_price': self.high_price,
            'low_price': self.low_price,
            'close_price': self.close_price
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'AggregatedMinuteData':
        print(f"DEBUG: AggregatedMinuteData.from_dict called with data: {data}")
        """
        Create model instance from dictionary.

        Args:
            data: Dictionary containing aggregated data

        Returns:
            AggregatedMinuteData instance
        """
        # Parse timestamp if it's a string
        timestamp = data.get('timestamp')
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        return cls(
            timestamp=timestamp,
            symbol=data.get('symbol', None),
            buy_volume=data.get('buy_volume', None),
            sell_volume=data.get('sell_volume', None),
            net_volume=data.get('net_volume', None),
            open_price=data.get('open_price', None),
            high_price=data.get('high_price', None),
            low_price=data.get('low_price', None),
            close_price=data.get('close_price', None)
        )
    
    def __repr__(self) -> str:
        return f"<AggregatedMinuteData(symbol='{self.symbol}', timestamp='{self.timestamp}')>"