"""
Data aggregation module for cryptocurrency trade data.

This module provides a class to handle the aggregation logic for cryptocurrency trade data,
including methods to group trades by minute intervals and calculate buy/sell volumes.
"""

import logging
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from app.models import RawTradeData, MinuteTradeData
from app.utils import round_timestamp_to_minute, calculate_trade_volume

logger = logging.getLogger(__name__)


class DataAggregator:
    """
    Class to handle the aggregation logic for cryptocurrency trade data.
    """
    
    def __init__(self):
        """Initialize the DataAggregator."""
        logger.info("Initialized DataAggregator")
    
    def group_trades_by_minute(self, raw_trades: List[RawTradeData]) -> Dict[Tuple[datetime, str], List[RawTradeData]]:
        """
        Group trades by minute intervals and symbol.
        
        Args:
            raw_trades: List of RawTradeData instances
            
        Returns:
            Dictionary mapping (minute, symbol) tuples to lists of RawTradeData instances
        """
        if not raw_trades:
            logger.warning("No raw trade data to group")
            return {}
        
        logger.info(f"Grouping {len(raw_trades)} trades by minute and symbol")
        
        # Group trades by minute and symbol
        trades_by_minute_and_symbol = defaultdict(list)
        
        for trade in raw_trades:
            minute_key = round_timestamp_to_minute(trade.timestamp)
            symbol = trade.symbol
            
            key = (minute_key, symbol)
            trades_by_minute_and_symbol[key].append(trade)
        
        logger.info(f"Grouped trades into {len(trades_by_minute_and_symbol)} minute-symbol buckets")
        return dict(trades_by_minute_and_symbol)
    
    def calculate_minute_volumes(self, trades: List[RawTradeData]) -> Tuple[float, float, float]:
        """
        Calculate buy, sell, and net volumes for a list of trades.
        
        Args:
            trades: List of RawTradeData instances for the same minute and symbol
            
        Returns:
            Tuple of (buy_volume, sell_volume, net_volume)
        """
        if not trades:
            logger.warning("No trades provided for volume calculation")
            return 0.0, 0.0, 0.0
        
        buy_volume = 0.0
        sell_volume = 0.0
        
        for trade in trades:
            volume = calculate_trade_volume(trade.size, trade.side)
            
            if trade.side == 'Buy':
                buy_volume += volume
            elif trade.side == 'Sell':
                sell_volume += volume
        
        net_volume = buy_volume - sell_volume
        
        return buy_volume, sell_volume, net_volume
    
    def aggregate_trades_to_minute_data(self, raw_trades: List[RawTradeData]) -> List[MinuteTradeData]:
        """
        Aggregate raw trade data to minute-level data.
        
        Args:
            raw_trades: List of RawTradeData instances
            
        Returns:
            List of MinuteTradeData instances
        """
        if not raw_trades:
            logger.warning("No raw trade data to aggregate")
            return []
        
        logger.info(f"Aggregating {len(raw_trades)} raw trades to minute-level data")
        
        # Group trades by minute and symbol
        grouped_trades = self.group_trades_by_minute(raw_trades)
        
        # Calculate aggregated data for each minute and symbol
        minute_data_list = []
        
        for (minute, symbol), trades in grouped_trades.items():
            # Sort trades by timestamp for OHLC calculation
            sorted_trades = sorted(trades, key=lambda t: t.timestamp)

            buy_volume, sell_volume, net_volume = self.calculate_minute_volumes(sorted_trades)

            # Calculate OHLC prices
            if sorted_trades:
                prices = [trade.price for trade in sorted_trades]
                open_price = prices[0]
                high_price = max(prices)
                low_price = min(prices)
                close_price = prices[-1]
            else:
                open_price = high_price = low_price = close_price = 0.0

            minute_data = MinuteTradeData(
                timestamp=minute,
                symbol=symbol,
                buy_volume=buy_volume,
                sell_volume=sell_volume,
                net_volume=net_volume,
                open_price=open_price,
                high_price=high_price,
                low_price=low_price,
                close_price=close_price
            )
            minute_data_list.append(minute_data)
        
        # Sort by timestamp
        minute_data_list.sort(key=lambda x: (x.timestamp, x.symbol))
        
        logger.info(f"Successfully aggregated data into {len(minute_data_list)} minute records")
        return minute_data_list
    
    def fill_missing_minutes(self, minute_data: List[MinuteTradeData], 
                             start_time: Optional[datetime] = None, 
                             end_time: Optional[datetime] = None) -> List[MinuteTradeData]:
        """
        Fill missing minutes in the aggregated data with zero volumes.
        
        Args:
            minute_data: List of MinuteTradeData instances
            start_time: Start time for the range (optional, defaults to first timestamp)
            end_time: End time for the range (optional, defaults to last timestamp)
            
        Returns:
            List of MinuteTradeData instances with missing minutes filled
        """
        if not minute_data:
            logger.warning("No minute data provided for filling missing minutes")
            return []
        
        logger.info("Filling missing minutes in aggregated data")
        
        # Get unique symbols
        symbols = set(data.symbol for data in minute_data)
        
        # Determine time range
        if start_time is None:
            start_time = min(data.timestamp for data in minute_data)
        
        if end_time is None:
            end_time = max(data.timestamp for data in minute_data)
        
        # Create a dictionary for quick lookup
        data_dict = {(data.timestamp, data.symbol): data for data in minute_data}
        
        # Generate all minute-symbol combinations in the range
        filled_data = []
        current_time = start_time
        
        while current_time <= end_time:
            for symbol in symbols:
                key = (current_time, symbol)
                
                if key in data_dict:
                    filled_data.append(data_dict[key])
                else:
                    # Create a new MinuteTradeData with zero volumes
                    filled_data.append(MinuteTradeData(
                        timestamp=current_time,
                        symbol=symbol,
                        buy_volume=0.0,
                        sell_volume=0.0,
                        net_volume=0.0,
                        open_price=0.0,
                        high_price=0.0,
                        low_price=0.0,
                        close_price=0.0
                    ))
            
            current_time += timedelta(minutes=1)
        
        # Sort by timestamp and symbol
        filled_data.sort(key=lambda x: (x.timestamp, x.symbol))
        
        logger.info(f"Filled missing minutes: {len(minute_data)} -> {len(filled_data)} records")
        return filled_data
    
    def aggregate_multiple_symbols(self, raw_trades_by_symbol: Dict[str, List[RawTradeData]]) -> Dict[str, List[MinuteTradeData]]:
        """
        Aggregate raw trade data for multiple symbols.
        
        Args:
            raw_trades_by_symbol: Dictionary mapping symbols to lists of RawTradeData instances
            
        Returns:
            Dictionary mapping symbols to lists of MinuteTradeData instances
        """
        if not raw_trades_by_symbol:
            logger.warning("No raw trade data provided for multiple symbols")
            return {}
        
        logger.info(f"Aggregating data for {len(raw_trades_by_symbol)} symbols")
        
        results = {}
        
        for symbol, raw_trades in raw_trades_by_symbol.items():
            logger.info(f"Aggregating data for symbol: {symbol} ({len(raw_trades)} trades)")
            
            if not raw_trades:
                logger.warning(f"No trades provided for symbol: {symbol}")
                results[symbol] = []
                continue
            
            # Aggregate trades for this symbol
            minute_data = self.aggregate_trades_to_minute_data(raw_trades)
            results[symbol] = minute_data
            
            logger.info(f"Aggregated {len(raw_trades)} trades for {symbol} into {len(minute_data)} minute records")
        
        return results
    
    def consolidate_minute_data(self, minute_data_by_symbol: Dict[str, List[MinuteTradeData]]) -> List[MinuteTradeData]:
        """
        Consolidate minute-level data from multiple symbols into a single list.
        
        Args:
            minute_data_by_symbol: Dictionary mapping symbols to lists of MinuteTradeData instances
            
        Returns:
            Consolidated list of MinuteTradeData instances
        """
        if not minute_data_by_symbol:
            logger.warning("No minute data provided for consolidation")
            return []
        
        logger.info(f"Consolidating minute data from {len(minute_data_by_symbol)} symbols")
        
        consolidated_data = []
        
        for symbol, minute_data in minute_data_by_symbol.items():
            consolidated_data.extend(minute_data)
        
        # Sort by timestamp and symbol
        consolidated_data.sort(key=lambda x: (x.timestamp, x.symbol))
        
        logger.info(f"Consolidated {sum(len(data) for data in minute_data_by_symbol.values())} records into {len(consolidated_data)} records")
        return consolidated_data
    
    def calculate_volume_statistics(self, minute_data: List[MinuteTradeData]) -> Dict[str, Dict[str, float]]:
        """
        Calculate volume statistics for the aggregated minute data.
        
        Args:
            minute_data: List of MinuteTradeData instances
            
        Returns:
            Dictionary mapping symbols to dictionaries of statistics
        """
        if not minute_data:
            logger.warning("No minute data provided for statistics calculation")
            return {}
        
        logger.info("Calculating volume statistics for aggregated data")
        
        # Group data by symbol
        data_by_symbol = defaultdict(list)
        for data in minute_data:
            data_by_symbol[data.symbol].append(data)
        
        # Calculate statistics for each symbol
        stats_by_symbol = {}
        
        for symbol, data in data_by_symbol.items():
            buy_volumes = [d.buy_volume for d in data]
            sell_volumes = [d.sell_volume for d in data]
            net_volumes = [d.net_volume for d in data]
            
            stats = {
                'total_buy_volume': sum(buy_volumes),
                'total_sell_volume': sum(sell_volumes),
                'total_net_volume': sum(net_volumes),
                'avg_buy_volume_per_minute': sum(buy_volumes) / len(buy_volumes) if buy_volumes else 0,
                'avg_sell_volume_per_minute': sum(sell_volumes) / len(sell_volumes) if sell_volumes else 0,
                'avg_net_volume_per_minute': sum(net_volumes) / len(net_volumes) if net_volumes else 0,
                'max_buy_volume': max(buy_volumes) if buy_volumes else 0,
                'max_sell_volume': max(sell_volumes) if sell_volumes else 0,
                'max_net_volume': max(net_volumes) if net_volumes else 0,
                'min_buy_volume': min(buy_volumes) if buy_volumes else 0,
                'min_sell_volume': min(sell_volumes) if sell_volumes else 0,
                'min_net_volume': min(net_volumes) if net_volumes else 0,
            }
            
            stats_by_symbol[symbol] = stats
            
            logger.info(f"Calculated statistics for {symbol}: "
                       f"Total Buy={stats['total_buy_volume']:.2f}, "
                       f"Total Sell={stats['total_sell_volume']:.2f}, "
                       f"Total Net={stats['total_net_volume']:.2f}")
        
        return stats_by_symbol