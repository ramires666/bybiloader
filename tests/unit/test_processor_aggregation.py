import unittest
from datetime import datetime, timedelta, date
from collections import defaultdict

from app.processor.aggregation import DataAggregator
from app.models import RawTradeData, MinuteTradeData
from app.utils import round_timestamp_to_minute, calculate_trade_volume

class TestDataAggregator(unittest.TestCase):

    def setUp(self):
        self.aggregator = DataAggregator()

    def test_group_trades_by_minute_empty(self):
        self.assertEqual(self.aggregator.group_trades_by_minute([]), {})

    def test_group_trades_by_minute_single_minute_single_symbol(self):
        timestamp = datetime(2023, 1, 1, 10, 0, 30)
        trade1 = RawTradeData(timestamp=timestamp, symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=timestamp + timedelta(seconds=10), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        
        grouped = self.aggregator.group_trades_by_minute([trade1, trade2])
        expected_key = (round_timestamp_to_minute(timestamp), "BTCUSDT")
        
        self.assertIn(expected_key, grouped)
        self.assertEqual(len(grouped[expected_key]), 2)
        self.assertIn(trade1, grouped[expected_key])
        self.assertIn(trade2, grouped[expected_key])

    def test_group_trades_by_minute_multiple_minutes_multiple_symbols(self):
        trade1 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 10), symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 1, 20), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade3 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 40), symbol="ETHUSDT", side="Buy", size=2.0, price=2000.0, tick_direction='PlusTick')
        
        grouped = self.aggregator.group_trades_by_minute([trade1, trade2, trade3])
        
        expected_key_btc_10_00 = (round_timestamp_to_minute(datetime(2023, 1, 1, 10, 0, 10)), "BTCUSDT")
        expected_key_btc_10_01 = (round_timestamp_to_minute(datetime(2023, 1, 1, 10, 1, 20)), "BTCUSDT")
        expected_key_eth_10_00 = (round_timestamp_to_minute(datetime(2023, 1, 1, 10, 0, 40)), "ETHUSDT")
        
        self.assertEqual(len(grouped), 3)
        self.assertIn(trade1, grouped[expected_key_btc_10_00])
        self.assertIn(trade2, grouped[expected_key_btc_10_01])
        self.assertIn(trade3, grouped[expected_key_eth_10_00])

    def test_calculate_minute_volumes_empty(self):
        buy_vol, sell_vol, net_vol = self.aggregator.calculate_minute_volumes([])
        self.assertEqual((buy_vol, sell_vol, net_vol), (0.0, 0.0, 0.0))

    def test_calculate_minute_volumes_mixed_trades(self):
        trade1 = RawTradeData(timestamp=datetime.now(), symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=datetime.now(), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade3 = RawTradeData(timestamp=datetime.now(), symbol="BTCUSDT", side="Buy", size=0.2, price=101.0, tick_direction='PlusTick')
        
        buy_vol, sell_vol, net_vol = self.aggregator.calculate_minute_volumes([trade1, trade2, trade3])
        
        expected_buy_vol = calculate_trade_volume(1.0, 100.0) + calculate_trade_volume(0.2, 101.0)
        expected_sell_vol = calculate_trade_volume(0.5, 99.0)
        expected_net_vol = expected_buy_vol - expected_sell_vol
        
        self.assertAlmostEqual(buy_vol, expected_buy_vol)
        self.assertAlmostEqual(sell_vol, expected_sell_vol)
        self.assertAlmostEqual(net_vol, expected_net_vol)

    def test_aggregate_trades_to_minute_data_empty(self):
        self.assertEqual(self.aggregator.aggregate_trades_to_minute_data([]), [])

    def test_aggregate_trades_to_minute_data_single_minute_single_symbol(self):
        timestamp = datetime(2023, 1, 1, 10, 0, 30)
        trade1 = RawTradeData(timestamp=timestamp, symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade2 = RawTradeData(timestamp=timestamp + timedelta(seconds=10), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade3 = RawTradeData(timestamp=timestamp + timedelta(seconds=5), symbol="BTCUSDT", side="Buy", size=0.2, price=101.0, tick_direction='PlusTick')

        minute_data_list = self.aggregator.aggregate_trades_to_minute_data([trade1, trade2, trade3])
        self.assertEqual(len(minute_data_list), 1)
        
        minute_data = minute_data_list[0]
        self.assertEqual(minute_data.timestamp, round_timestamp_to_minute(timestamp))
        self.assertEqual(minute_data.symbol, "BTCUSDT")
        self.assertAlmostEqual(minute_data.buy_volume, calculate_trade_volume(1.0, 100.0) + calculate_trade_volume(0.2, 101.0))
        self.assertAlmostEqual(minute_data.sell_volume, calculate_trade_volume(0.5, 99.0))
        self.assertAlmostEqual(minute_data.net_volume, (calculate_trade_volume(1.0, 100.0) + calculate_trade_volume(0.2, 101.0)) - calculate_trade_volume(0.5, 99.0))
        self.assertEqual(minute_data.open_price, 100.0) # First trade price
        self.assertEqual(minute_data.high_price, 101.0) # Max price
        self.assertEqual(minute_data.low_price, 99.0) # Min price
        self.assertEqual(minute_data.close_price, 99.0) # Last trade price

    def test_fill_missing_minutes_empty(self):
        self.assertEqual(self.aggregator.fill_missing_minutes([]), [])

    def test_fill_missing_minutes_no_missing(self):
        minute_data1 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100)
        minute_data2 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 1), symbol="BTCUSDT", buy_volume=12, sell_volume=6, net_volume=6, open_price=100, high_price=101, low_price=99, close_price=100)
        
        filled_data = self.aggregator.fill_missing_minutes([minute_data1, minute_data2])
        self.assertEqual(len(filled_data), 2)
        self.assertEqual(filled_data[0].timestamp, datetime(2023, 1, 1, 10, 0))
        self.assertEqual(filled_data[1].timestamp, datetime(2023, 1, 1, 10, 1))

    def test_fill_missing_minutes_with_missing(self):
        minute_data1 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100)
        minute_data3 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 2), symbol="BTCUSDT", buy_volume=12, sell_volume=6, net_volume=6, open_price=100, high_price=101, low_price=99, close_price=100)
        
        filled_data = self.aggregator.fill_missing_minutes([minute_data1, minute_data3])
        self.assertEqual(len(filled_data), 3)
        self.assertEqual(filled_data[0].timestamp, datetime(2023, 1, 1, 10, 0))
        self.assertEqual(filled_data[1].timestamp, datetime(2023, 1, 1, 10, 1))
        self.assertEqual(filled_data[1].buy_volume, 0.0) # Missing minute should have zero volume
        self.assertEqual(filled_data[2].timestamp, datetime(2023, 1, 1, 10, 2))

    def test_fill_missing_minutes_multiple_symbols(self):
        minute_data_btc_0 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100)
        minute_data_eth_0 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="ETHUSDT", buy_volume=20, sell_volume=10, net_volume=10, open_price=100, high_price=101, low_price=99, close_price=100)
        minute_data_btc_2 = MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 2), symbol="BTCUSDT", buy_volume=15, sell_volume=7, net_volume=8, open_price=100, high_price=101, low_price=99, close_price=100)

        filled_data = self.aggregator.fill_missing_minutes([minute_data_btc_0, minute_data_eth_0, minute_data_btc_2])
        self.assertEqual(len(filled_data), 5) # BTCUSDT (10:00, 10:01, 10:02), ETHUSDT (10:00, 10:01)
        
        # Check for BTCUSDT 10:01 (missing)
        btc_10_01 = next(d for d in filled_data if d.timestamp == datetime(2023, 1, 1, 10, 1) and d.symbol == "BTCUSDT")
        self.assertEqual(btc_10_01.buy_volume, 0.0)
        
        # Check for ETHUSDT 10:01 (missing)
        eth_10_01 = next(d for d in filled_data if d.timestamp == datetime(2023, 1, 1, 10, 1) and d.symbol == "ETHUSDT")
        self.assertEqual(eth_10_01.buy_volume, 0.0)
        
    def test_aggregate_multiple_symbols_empty(self):
        self.assertEqual(self.aggregator.aggregate_multiple_symbols({}), {})

    def test_aggregate_multiple_symbols_success(self):
        trade_btc1 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 10), symbol="BTCUSDT", side="Buy", size=1.0, price=100.0, tick_direction='PlusTick')
        trade_btc2 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 20), symbol="BTCUSDT", side="Sell", size=0.5, price=99.0, tick_direction='MinusTick')
        trade_eth1 = RawTradeData(timestamp=datetime(2023, 1, 1, 10, 0, 30), symbol="ETHUSDT", side="Buy", size=2.0, price=2000.0, tick_direction='PlusTick')

        raw_trades_by_symbol = {
            "BTCUSDT": [trade_btc1, trade_btc2],
            "ETHUSDT": [trade_eth1]
        }

        result = self.aggregator.aggregate_multiple_symbols(raw_trades_by_symbol)
        self.assertIn("BTCUSDT", result)
        self.assertIn("ETHUSDT", result)
        self.assertEqual(len(result["BTCUSDT"]), 1)
        self.assertEqual(len(result["ETHUSDT"]), 1)
        self.assertEqual(result["BTCUSDT"][0].symbol, "BTCUSDT")
        self.assertEqual(result["ETHUSDT"][0].symbol, "ETHUSDT")

    def test_consolidate_minute_data_empty(self):
        self.assertEqual(self.aggregator.consolidate_minute_data({}), [])

    def test_consolidate_minute_data_success(self):
        minute_data_btc = [
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100)
        ]
        minute_data_eth = [
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="ETHUSDT", buy_volume=20, sell_volume=10, net_volume=10, open_price=100, high_price=101, low_price=99, close_price=100)
        ]

        consolidated = self.aggregator.consolidate_minute_data({
            "BTCUSDT": minute_data_btc,
            "ETHUSDT": minute_data_eth
        })
        self.assertEqual(len(consolidated), 2)
        self.assertEqual(consolidated[0].symbol, "BTCUSDT") # Sorted by symbol after timestamp
        self.assertEqual(consolidated[1].symbol, "ETHUSDT")

    def test_calculate_volume_statistics_empty(self):
        self.assertEqual(self.aggregator.calculate_volume_statistics([]), {})

    def test_calculate_volume_statistics_success(self):
        minute_data = [
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100),
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 1), symbol="BTCUSDT", buy_volume=20, sell_volume=10, net_volume=10, open_price=100, high_price=101, low_price=99, close_price=100),
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="ETHUSDT", buy_volume=30, sell_volume=15, net_volume=15, open_price=100, high_price=101, low_price=99, close_price=100)
        ]

        stats = self.aggregator.calculate_volume_statistics(minute_data)
        self.assertIn("BTCUSDT", stats)
        self.assertIn("ETHUSDT", stats)

        btc_stats = stats["BTCUSDT"]
        self.assertAlmostEqual(btc_stats['total_buy_volume'], 30)
        self.assertAlmostEqual(btc_stats['total_sell_volume'], 15)
        self.assertAlmostEqual(btc_stats['total_net_volume'], 15)
        self.assertAlmostEqual(btc_stats['avg_buy_volume_per_minute'], 15)

        eth_stats = stats["ETHUSDT"]
        self.assertAlmostEqual(eth_stats['total_buy_volume'], 30)
        self.assertAlmostEqual(eth_stats['total_sell_volume'], 15)

if __name__ == '__main__':
    unittest.main()