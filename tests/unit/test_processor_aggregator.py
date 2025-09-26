import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
import numpy as np

from app.processor.aggregator import NumbaAggregator, _aggregate_core
from app.models import RawTradeData, MinuteTradeData
from app.utils import round_timestamp_to_minute

class TestNumbaAggregator(unittest.TestCase):

    def setUp(self):
        self.aggregator = NumbaAggregator()

    def test_aggregate_to_minute_data_empty(self):
        self.assertEqual(self.aggregator.aggregate_to_minute_data([]), [])

    def test_aggregate_to_minute_data_single_minute_single_symbol(self):
        timestamp = datetime(2023, 1, 1, 10, 0, 30)
        trade1 = RawTradeData(timestamp=timestamp, symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=timestamp + timedelta(seconds=10), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade3 = RawTradeData(timestamp=timestamp + timedelta(seconds=5), symbol="BTCUSDT", side="Buy", size=0.2, price=101.0, tick_direction='PlusTick')

        raw_trades = [trade1, trade2, trade3]
        minute_data_list = self.aggregator.aggregate_to_minute_data(raw_trades)

        self.assertEqual(len(minute_data_list), 1)
        minute_data = minute_data_list[0]

        self.assertEqual(minute_data.timestamp, round_timestamp_to_minute(timestamp))
        self.assertEqual(minute_data.symbol, "BTCUSDT")
        self.assertAlmostEqual(minute_data.buy_volume, 1.0 * 100.0 + 0.2 * 101.0) # size * price for buy
        self.assertAlmostEqual(minute_data.sell_volume, 0.5 * 99.0) # size * price for sell
        self.assertAlmostEqual(minute_data.net_volume, (1.0 * 100.0 + 0.2 * 101.0) - (0.5 * 99.0))
        self.assertEqual(minute_data.open_price, 100.0)
        self.assertEqual(minute_data.high_price, 101.0)
        self.assertEqual(minute_data.low_price, 99.0)
        self.assertEqual(minute_data.close_price, 99.0)

    def test_aggregate_to_minute_data_multiple_minutes(self):
        trade1 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 10), symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 1, 20), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade3 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 40), symbol="BTCUSDT", side="Buy", size=0.2, price=101.0, tick_direction='PlusTick')

        raw_trades = [trade1, trade2, trade3]
        minute_data_list = self.aggregator.aggregate_to_minute_data(raw_trades)

        self.assertEqual(len(minute_data_list), 2)
        # Check sorting by timestamp
        self.assertEqual(minute_data_list[0].timestamp, datetime(2023, 1, 1, 10, 0))
        self.assertEqual(minute_data_list[1].timestamp, datetime(2023, 1, 1, 10, 1))

        # Check first minute (10:00)
        minute0 = minute_data_list[0]
        self.assertEqual(minute0.symbol, "BTCUSDT")
        self.assertAlmostEqual(minute0.buy_volume, 1.0 * 100.0 + 0.2 * 101.0)
        self.assertAlmostEqual(minute0.sell_volume, 0.0)
        self.assertEqual(minute0.open_price, 100.0)
        self.assertEqual(minute0.high_price, 101.0)
        self.assertEqual(minute0.low_price, 100.0)
        self.assertEqual(minute0.close_price, 101.0)

        # Check second minute (10:01)
        minute1 = minute_data_list[1]
        self.assertEqual(minute1.symbol, "BTCUSDT")
        self.assertAlmostEqual(minute1.buy_volume, 0.0)
        self.assertAlmostEqual(minute1.sell_volume, 0.5 * 99.0)
        self.assertEqual(minute1.open_price, 99.0)
        self.assertEqual(minute1.high_price, 99.0)
        self.assertEqual(minute1.low_price, 99.0)
        self.assertEqual(minute1.close_price, 99.0)

    def test_aggregate_core_function(self):
        # Test the Numba JIT compiled function directly
        timestamps_dt = [
            datetime(2023, 1, 1, 10, 0, 10),
            datetime(2023, 1, 1, 10, 0, 20),
            datetime(2023, 1, 1, 10, 1, 0),
            datetime(2023, 1, 1, 10, 1, 30)
        ]
        timestamps = np.array([round_timestamp_to_minute(t).timestamp() for t in timestamps_dt], dtype=np.float64)
        sides = np.array([1, 0, 1, 0], dtype=np.int8) # 1 for Buy, 0 for Sell
        sizes = np.array([1.0, 0.5, 2.0, 1.0], dtype=np.float64)
        prices = np.array([100.0, 99.0, 200.0, 198.0], dtype=np.float64)

        # Sort by timestamp to match how NumbaAggregator prepares data
        sort_indices = np.argsort(timestamps)
        timestamps = timestamps[sort_indices]
        sides = sides[sort_indices]
        sizes = sizes[sort_indices]
        prices = prices[sort_indices]

        results = _aggregate_core(timestamps, sides, sizes, prices)

        self.assertEqual(len(results), 2) # Two distinct minutes

        # First minute (10:00)
        self.assertAlmostEqual(results[0, 0], datetime(2023, 1, 1, 10, 0).timestamp())
        self.assertAlmostEqual(results[0, 1], 1.0 * 100.0) # Buy volume
        self.assertAlmostEqual(results[0, 2], 0.5 * 99.0) # Sell volume
        self.assertAlmostEqual(results[0, 3], (1.0 * 100.0) - (0.5 * 99.0)) # Net volume
        self.assertAlmostEqual(results[0, 4], 100.0) # Open
        self.assertAlmostEqual(results[0, 5], 101.0) # High
        self.assertAlmostEqual(results[0, 6], 99.0) # Low
        self.assertAlmostEqual(results[0, 7], 99.0) # Close

        # Second minute (10:01)
        self.assertAlmostEqual(results[1, 0], datetime(2023, 1, 1, 10, 1).timestamp())
        self.assertAlmostEqual(results[1, 1], 2.0 * 200.0) # Buy volume
        self.assertAlmostEqual(results[1, 2], 1.0 * 198.0) # Sell volume
        self.assertAlmostEqual(results[1, 3], (2.0 * 200.0) - (1.0 * 198.0)) # Net volume
        self.assertAlmostEqual(results[1, 4], 200.0) # Open
        self.assertAlmostEqual(results[1, 5], 200.0) # High
        self.assertAlmostEqual(results[1, 6], 198.0) # Low
        self.assertAlmostEqual(results[1, 7], 198.0) # Close

if __name__ == '__main__':
    unittest.main()