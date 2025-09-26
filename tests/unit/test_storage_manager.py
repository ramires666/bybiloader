import unittest
from unittest.mock import patch, MagicMock, call
from datetime import datetime, timedelta

from app.storage.manager import DataManager
from app.storage.service import DatabaseService
from app.processor.aggregation import DataAggregator
from app.models import RawTradeData, MinuteTradeData

class TestDataManager(unittest.TestCase):

    def setUp(self):
        self.mock_db_service = MagicMock(spec=DatabaseService)
        self.mock_aggregator = MagicMock(spec=DataAggregator)

        with patch('app.storage.manager.DatabaseService', return_value=self.mock_db_service), \
             patch('app.storage.manager.DataAggregator', return_value=self.mock_aggregator):
            self.manager = DataManager()

    def test_initialize_success(self):
        self.mock_db_service.initialize.return_value = True
        result = self.manager.initialize()
        self.assertTrue(result)
        self.assertTrue(self.manager._initialized)
        self.mock_db_service.initialize.assert_called_once()

    def test_initialize_failure(self):
        self.mock_db_service.initialize.return_value = False
        result = self.manager.initialize()
        self.assertFalse(result)
        self.assertFalse(self.manager._initialized)

    def test_process_and_store_raw_data_not_initialized(self):
        self.manager._initialized = False
        result = self.manager.process_and_store_raw_data([{}])
        self.assertFalse(result)
        self.mock_db_service.bulk_insert_raw_trades.assert_not_called()

    def test_process_and_store_raw_data_empty(self):
        self.manager._initialized = True
        result = self.manager.process_and_store_raw_data([])
        self.assertTrue(result)
        self.mock_db_service.bulk_insert_raw_trades.assert_not_called()

    def test_process_and_store_raw_data_success(self):
        self.manager._initialized = True
        raw_data = [
            {'timestamp': '2023-01-01T10:00:00', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 1.0, 'price': 100.0, 'trdMatchID': '123', 'RPI': '456'}
        ]
        expected_filtered_data = [
            {'timestamp': '2023-01-01T10:00:00', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 1.0, 'price': 100.0}
        ]
        self.mock_db_service.bulk_insert_raw_trades.return_value = True

        result = self.manager.process_and_store_raw_data(raw_data)

        self.assertTrue(result)
        self.mock_db_service.bulk_insert_raw_trades.assert_called_once_with(expected_filtered_data)

    def test_process_and_store_aggregated_data_not_initialized(self):
        self.manager._initialized = False
        result = self.manager.process_and_store_aggregated_data("BTCUSDT", datetime.now(), datetime.now())
        self.assertFalse(result)
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_not_called()

    @patch('app.storage.manager.RawTradeData')
    def test_process_and_store_aggregated_data_success(self, mock_raw_trade_data_cls):
        self.manager._initialized = True
        symbol = "BTCUSDT"
        start = datetime(2023, 1, 1)
        end = datetime(2023, 1, 2)

        mock_raw_data_dicts = [{'timestamp': start.isoformat(), 'symbol': symbol, 'side': 'Buy', 'size': 1, 'price': 100}]
        mock_raw_trade_objects = [MagicMock(spec=RawTradeData)]
        mock_minute_data_objects = [MagicMock(spec=MinuteTradeData, to_dict=lambda: {'symbol': symbol})]

        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.return_value = mock_raw_data_dicts
        mock_raw_trade_data_cls.from_dict.side_effect = mock_raw_trade_objects
        self.mock_aggregator.aggregate_trades_to_minute_data.return_value = mock_minute_data_objects
        self.mock_db_service.bulk_insert_aggregated_data.return_value = True

        result = self.manager.process_and_store_aggregated_data(symbol, start, end)

        self.assertTrue(result)
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_called_once_with(symbol, start, end)
        mock_raw_trade_data_cls.from_dict.assert_called_once_with(mock_raw_data_dicts[0])
        self.mock_aggregator.aggregate_trades_to_minute_data.assert_called_once_with(mock_raw_trade_objects)
        self.mock_db_service.bulk_insert_aggregated_data.assert_called_once_with([{'symbol': symbol}])

    def test_check_data_exists(self):
        self.manager._initialized = True
        self.mock_db_service.check_if_data_exists.return_value = True
        result = self.manager.check_data_exists("BTCUSDT", datetime.now(), datetime.now(), 'raw')
        self.assertTrue(result)
        self.mock_db_service.check_if_data_exists.assert_called_once()

    def test_get_data_for_analysis_raw(self):
        self.manager._initialized = True
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.return_value = [{'symbol': 'BTCUSDT'}]
        result = self.manager.get_data_for_analysis("BTCUSDT", datetime.now(), datetime.now(), 'raw')
        self.assertEqual(result, [{'symbol': 'BTCUSDT'}])
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_called_once()

    def test_get_data_for_analysis_aggregated(self):
        self.manager._initialized = True
        self.mock_db_service.get_aggregated_data_by_symbol_and_timerange.return_value = [{'symbol': 'BTCUSDT'}]
        result = self.manager.get_data_for_analysis("BTCUSDT", datetime.now(), datetime.now(), 'aggregated')
        self.assertEqual(result, [{'symbol': 'BTCUSDT'}])
        self.mock_db_service.get_aggregated_data_by_symbol_and_timerange.assert_called_once()

    @patch('app.storage.manager.config')
    def test_cleanup_old_data(self, mock_config):
        self.manager._initialized = True
        mock_config.DEFAULT_DATA_RETENTION_DAYS = 30
        self.mock_db_service.delete_old_data.return_value = True
        result = self.manager.cleanup_old_data()
        self.assertTrue(result)
        self.mock_db_service.delete_old_data.assert_called_once_with(30)

    def test_get_data_statistics(self):
        self.manager._initialized = True
        self.mock_db_service.get_data_statistics.return_value = {'count': 100}
        result = self.manager.get_data_statistics()
        self.assertEqual(result, {'count': 100})
        self.mock_db_service.get_data_statistics.assert_called_once()

    def test_get_available_symbols(self):
        self.manager._initialized = True
        self.mock_db_service.get_available_symbols.return_value = ['BTCUSDT']
        result = self.manager.get_available_symbols()
        self.assertEqual(result, ['BTCUSDT'])
        self.mock_db_service.get_available_symbols.assert_called_once()

    def test_ensure_data_for_timerange_raw_exists_agg_exists(self):
        self.manager._initialized = True
        self.mock_db_service.check_if_data_exists.side_effect = [True, True] # raw exists, agg exists
        result = self.manager.ensure_data_for_timerange("BTCUSDT", datetime.now(), datetime.now())
        self.assertTrue(result)
        self.assertEqual(self.mock_db_service.check_if_data_exists.call_count, 2)
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_not_called()

    def test_ensure_data_for_timerange_raw_exists_agg_missing(self):
        self.manager._initialized = True
        self.mock_db_service.check_if_data_exists.side_effect = [True, False] # raw exists, agg missing
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.return_value = [{'symbol': 'BTCUSDT'}]
        # Mock aggregate_trades_to_minute_data to return a list of dictionaries directly
        # This simulates the output of MinuteTradeData.to_dict()
        self.mock_aggregator.aggregate_trades_to_minute_data.return_value = [
            {'symbol': 'BTCUSDT', 'timestamp': datetime(2023, 1, 1, 0, 0, 0), 'buy_volume': 10.0, 'sell_volume': 5.0,
             'net_volume': 5.0, 'open_price': 100.0, 'high_price': 101.0, 'low_price': 99.0, 'close_price': 100.0}
        ]
        self.mock_db_service.bulk_insert_aggregated_data.return_value = True

        result = self.manager.ensure_data_for_timerange("BTCUSDT", datetime.now(), datetime.now())
        self.assertTrue(result)
        self.assertEqual(self.mock_db_service.check_if_data_exists.call_count, 2)
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_called_once()
        self.mock_aggregator.aggregate_trades_to_minute_data.assert_called_once()
        self.mock_db_service.bulk_insert_aggregated_data.assert_called_once()

if __name__ == '__main__':
    unittest.main()