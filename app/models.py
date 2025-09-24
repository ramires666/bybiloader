"""
Data models for the cryptocurrency data processing application.

This module defines data structures for raw trade data and aggregated minute-level data.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Union
import pandas as pd
from app.utils import round_timestamp_to_minute
import pandas as pd


@dataclass
class RawTradeData:
    """
    Model for raw trade data (excluding 'trdMatchID' and 'RPI').
    
    Attributes:
        timestamp: Trade timestamp in datetime format
        symbol: Cryptocurrency symbol (e.g., 'BTCUSD')
        side: Trade side ('Buy' or 'Sell')
        size: Trade size
        price: Trade price
        tick_direction: Tick direction indicator
    """
    timestamp: datetime
    symbol: str
    side: str
    size: float
    price: float
    tick_direction: str
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'RawTradeData':
        """
        Create a RawTradeData instance from a dictionary.
        
        Args:
            data: Dictionary containing trade data
            
        Returns:
            RawTradeData instance
        """
        return cls(
            timestamp=pd.to_datetime(data['timestamp'], unit='s'),
            symbol=data['symbol'],
            side=data['side'],
            size=float(data['size']),
            price=float(data['price']),
            tick_direction=data['tick_direction']
        )
    
    def to_dict(self) -> Dict:
        """
        Convert RawTradeData instance to a dictionary.
        
        Returns:
            Dictionary representation of the trade data
        """
        return {
            'timestamp': self.timestamp,
            'symbol': self.symbol,
            'side': self.side,
            'size': self.size,
            'price': self.price,
            'tick_direction': self.tick_direction
        }


@dataclass
class MinuteTradeData:
    """
    Model for aggregated minute-level trade data.

    Attributes:
        timestamp: Minute timestamp in datetime format
        symbol: Cryptocurrency symbol (e.g., 'BTCUSD')
        buy_volume: Total buy volume for the minute
        sell_volume: Total sell volume for the minute
        net_volume: Net volume (buy_volume - sell_volume) for the minute
        open_price: Opening price (first trade price) for the minute
        high_price: Highest price in the minute
        low_price: Lowest price in the minute
        close_price: Closing price (last trade price) for the minute
    """
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    net_volume: float
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    
    @classmethod
    def from_raw_trades(cls, trades: List[RawTradeData], symbol: str) -> 'MinuteTradeData':
        """
        Create a MinuteTradeData instance from a list of raw trades.

        Args:
            trades: List of RawTradeData instances
            symbol: Cryptocurrency symbol

        Returns:
            MinuteTradeData instance
        """
        if not trades:
            raise ValueError("Cannot create MinuteTradeData from empty trade list")

        # Sort trades by timestamp to ensure chronological order
        sorted_trades = sorted(trades, key=lambda t: t.timestamp)

        # Use the timestamp of the first trade, rounded to the nearest minute
        timestamp = round_timestamp_to_minute(sorted_trades[0].timestamp)

        # Calculate buy and sell volumes
        buy_volume = sum(trade.size for trade in sorted_trades if trade.side == 'Buy')
        sell_volume = sum(trade.size for trade in sorted_trades if trade.side == 'Sell')
        net_volume = buy_volume - sell_volume

        # Calculate OHLC prices
        prices = [trade.price for trade in sorted_trades]
        open_price = prices[0]  # First trade price
        high_price = max(prices)  # Highest price
        low_price = min(prices)  # Lowest price
        close_price = prices[-1]  # Last trade price

        return cls(
            timestamp=timestamp,
            symbol=symbol,
            buy_volume=buy_volume,
            sell_volume=sell_volume,
            net_volume=net_volume,
            open_price=open_price,
            high_price=high_price,
            low_price=low_price,
            close_price=close_price
        )
    
    def to_dict(self) -> Dict:
        """
        Convert MinuteTradeData instance to a dictionary.

        Returns:
            Dictionary representation of the minute trade data
        """
        return {
            'timestamp': self.timestamp,
            'symbol': self.symbol,
            'buy_volume': self.buy_volume,
            'sell_volume': self.sell_volume,
            'net_volume': self.net_volume,
            'open_price': self.open_price,
            'high_price': self.high_price,
            'low_price': self.low_price,
            'close_price': self.close_price
        }


@dataclass
class ProcessingResult:
    """
    Model for processing result metadata.
    
    Attributes:
        success: Whether processing was successful
        files_processed: Number of files processed
        records_processed: Number of records processed
        errors: List of error messages encountered during processing
        processing_time: Time taken for processing in seconds
    """
    success: bool
    files_processed: int
    records_processed: int
    errors: List[str]
    processing_time: float
    
    def to_dict(self) -> Dict:
        """
        Convert ProcessingResult instance to a dictionary.
        
        Returns:
            Dictionary representation of the processing result
        """
        return {
            'success': self.success,
            'files_processed': self.files_processed,
            'records_processed': self.records_processed,
            'errors': self.errors,
            'processing_time': self.processing_time
        }


def convert_raw_to_minute_data(raw_trades: List[RawTradeData], symbol: str) -> List[MinuteTradeData]:
    """
    Convert a list of raw trade data to aggregated minute-level data.

    Args:
        raw_trades: List of RawTradeData instances
        symbol: Cryptocurrency symbol

    Returns:
        List of MinuteTradeData instances
    """
    if not raw_trades:
        return []

    # Group trades by minute
    trades_by_minute = {}

    for trade in raw_trades:
        minute_key = round_timestamp_to_minute(trade.timestamp)
        if minute_key not in trades_by_minute:
            trades_by_minute[minute_key] = []
        trades_by_minute[minute_key].append(trade)

    # Create MinuteTradeData for each minute
    minute_data_list = []
    for minute, trades in trades_by_minute.items():
        minute_data = MinuteTradeData.from_raw_trades(trades, symbol)
        minute_data_list.append(minute_data)

    # Sort by timestamp
    minute_data_list.sort(key=lambda x: x.timestamp)

    return minute_data_list