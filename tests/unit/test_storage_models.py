import unittest
from datetime import datetime

from app.storage.models import RawTradeData, AggregatedMinuteData

class TestModels(unittest.TestCase):

    def test_raw_trade_data_to_dict(self):
        timestamp = datetime(2023, 1, 1, 10, 0, 0)
        trade = RawTradeData(
            id=1,
            timestamp=timestamp,
            symbol="BTCUSDT",
            side="Buy",
            size=1.0,
            price=100.0,
            tick_direction="PlusTick",
            gross_value=100.0,
            home_notional=1.0,
            foreign_notional=100.0
        )
        expected_dict = {
            'id': 1,
            'timestamp': timestamp.isoformat(),
            'symbol': "BTCUSDT",
            'side': "Buy",
            'size': 1.0,
            'price': 100.0,
            'tick_direction': "PlusTick",
            'gross_value': 100.0,
            'home_notional': 1.0,
            'foreign_notional': 100.0
        }
        self.assertEqual(trade.to_dict(), expected_dict)

    def test_raw_trade_data_from_dict(self):
        timestamp_str = "2023-01-01T10:00:00"
        data_dict = {
            'timestamp': timestamp_str,
            'symbol': "BTCUSDT",
            'side': "Buy",
            'size': 1.0,
            'price': 100.0,
            'tick_direction': "PlusTick",
            'grossValue': 100.0,
            'homeNotional': 1.0,
            'foreignNotional': 100.0
        }
        trade = RawTradeData.from_dict(data_dict)
        self.assertIsInstance(trade, RawTradeData)
        self.assertEqual(trade.timestamp, datetime.fromisoformat(timestamp_str))
        self.assertEqual(trade.symbol, "BTCUSDT")
        self.assertEqual(trade.tick_direction, "PlusTick")
        self.assertEqual(trade.gross_value, 100.0)

    def test_raw_trade_data_from_dict_with_none_tick_direction(self):
        timestamp_str = "2023-01-01T10:00:00"
        data_dict = {
            'timestamp': timestamp_str,
            'symbol': "BTCUSDT",
            'side': "Buy",
            'size': 1.0,
            'price': 100.0,
            'grossValue': 100.0,
            'homeNotional': 1.0,
            'foreignNotional': 100.0
        }
        trade = RawTradeData.from_dict(data_dict)
        self.assertIsInstance(trade, RawTradeData)
        self.assertIsNone(trade.tick_direction)

    def test_aggregated_minute_data_to_dict(self):
        timestamp = datetime(2023, 1, 1, 10, 0, 0)
        agg_data = AggregatedMinuteData(
            id=1,
            timestamp=timestamp,
            symbol="BTCUSDT",
            buy_volume=10.0,
            sell_volume=5.0,
            net_volume=5.0,
            open_price=99.0,
            high_price=101.0,
            low_price=98.0,
            close_price=100.0
        )
        expected_dict = {
            'id': 1,
            'timestamp': timestamp.isoformat(),
            'symbol': "BTCUSDT",
            'buy_volume': 10.0,
            'sell_volume': 5.0,
            'net_volume': 5.0,
            'open_price': 99.0,
            'high_price': 101.0,
            'low_price': 98.0,
            'close_price': 100.0
        }
        self.assertEqual(agg_data.to_dict(), expected_dict)

    def test_aggregated_minute_data_from_dict(self):
        timestamp_str = "2023-01-01T10:00:00"
        data_dict = {
            'timestamp': timestamp_str,
            'symbol': "BTCUSDT",
            'buy_volume': 10.0,
            'sell_volume': 5.0,
            'net_volume': 5.0,
            'open_price': 99.0,
            'high_price': 101.0,
            'low_price': 98.0,
            'close_price': 100.0
        }
        agg_data = AggregatedMinuteData.from_dict(data_dict)
        self.assertIsInstance(agg_data, AggregatedMinuteData)
        self.assertEqual(agg_data.timestamp, datetime.fromisoformat(timestamp_str))
        self.assertEqual(agg_data.symbol, "BTCUSDT")
        self.assertEqual(agg_data.buy_volume, 10.0)

if __name__ == '__main__':
    unittest.main()