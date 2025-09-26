"""
High-performance trade data aggregation using Numba.
"""
import logging
import numpy as np
from numba import jit
from datetime import datetime
from typing import List

from app.models import RawTradeData, MinuteTradeData
from app.utils import round_timestamp_to_minute

logger = logging.getLogger(__name__)

@jit(nopython=True)
def _aggregate_core(timestamps, sides, sizes, prices):
    if not len(timestamps):
        return np.empty((0, 8), dtype=np.float64)

    unique_minutes = np.unique(timestamps)
    results = np.zeros((len(unique_minutes), 8), dtype=np.float64)

    for i, minute in enumerate(unique_minutes):
        results[i, 0] = minute
        indices = np.where(timestamps == minute)[0]
        
        if len(indices) == 0:
            continue

        minute_sides = sides[indices]
        minute_sizes = sizes[indices]
        minute_prices = prices[indices]

        buy_volume = 0.0
        sell_volume = 0.0
        
        for j in range(len(minute_sides)):
            if minute_sides[j] == 1:
                buy_volume += minute_sizes[j] * minute_prices[j]
            else:
                sell_volume += minute_sizes[j] * minute_prices[j]

        results[i, 1] = buy_volume
        results[i, 2] = sell_volume
        results[i, 3] = buy_volume - sell_volume
        results[i, 4] = minute_prices[0]
        results[i, 5] = np.max(minute_prices)
        results[i, 6] = np.min(minute_prices)
        results[i, 7] = minute_prices[-1]

    return results

class NumbaAggregator:
    """Aggregates trade data using a Numba-optimized core function."""

    def aggregate_to_minute_data(self, raw_trades: List[RawTradeData]) -> List[MinuteTradeData]:
        if not raw_trades:
            logger.warning("No raw trade data to aggregate")
            return []
        
        try:
            logger.info(f"Aggregating {len(raw_trades)} trade records by minute using Numba.")
            symbol = raw_trades[0].symbol if raw_trades else ''
            
            # Sort raw trades by their original timestamp to ensure correct open/close prices
            raw_trades.sort(key=lambda x: x.timestamp)

            timestamps = np.array([round_timestamp_to_minute(t.timestamp).timestamp() for t in raw_trades], dtype=np.float64)
            sides = np.array([1 if t.side == 'Buy' else 0 for t in raw_trades], dtype=np.int8)
            sizes = np.array([t.size for t in raw_trades], dtype=np.float64)
            prices = np.array([t.price for t in raw_trades], dtype=np.float64)

            logger.debug(f"NumbaAggregator: Input arrays shapes - timestamps: {timestamps.shape}, sides: {sides.shape}, sizes: {sizes.shape}, prices: {prices.shape}")

            aggregated_results = _aggregate_core(timestamps, sides, sizes, prices)
            logger.debug(f"NumbaAggregator: _aggregate_core returned results with shape: {aggregated_results.shape}")

            minute_data_list = []
            for row in aggregated_results:
                minute_data = MinuteTradeData(
                    timestamp=datetime.fromtimestamp(row[0]),
                    symbol=symbol,
                    buy_volume=row[1],
                    sell_volume=row[2],
                    net_volume=row[3],
                    open_price=row[4],
                    high_price=row[5],
                    low_price=row[6],
                    close_price=row[7]
                )
                minute_data_list.append(minute_data)

            logger.info(f"Successfully aggregated data into {len(minute_data_list)} minute records using Numba.")
            return minute_data_list
            
        except Exception as e:
            logger.error(f"Error aggregating trade data with Numba: {str(e)}", exc_info=True)
            raise
