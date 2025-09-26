import unittest
import os
import tempfile
import shutil
from datetime import datetime, date, timedelta
from unittest.mock import patch, MagicMock, call
import threading

from app.processor.processor import DataProcessor
from app.processor.reader import CsvReader
from app.processor.parser import TradeParser
from app.processor.aggregator import NumbaAggregator
from app.processor.saver import ResultSaver
from app.models import RawTradeData, MinuteTradeData, ProcessingResult

class TestDataProcessor(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.test_dir, "data")
        os.makedirs(self.data_dir)

        self.mock_csv_reader = MagicMock(spec=CsvReader)
        self.mock_trade_parser = MagicMock(spec=TradeParser)
        self.mock_numba_aggregator = MagicMock(spec=NumbaAggregator)
        self.mock_result_saver = MagicMock(spec=ResultSaver)
        self.mock_db_service = MagicMock()

        with (patch('app.processor.processor.CsvReader', return_value=self.mock_csv_reader),
              patch('app.processor.processor.TradeParser', return_value=self.mock_trade_parser),
              patch('app.processor.processor.NumbaAggregator', return_value=self.mock_numba_aggregator),
              patch('app.processor.processor.ResultSaver', return_value=self.mock_result_saver)):
            self.processor = DataProcessor(data_dir=self.data_dir, db_service=self.mock_db_service, max_workers=1)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def _create_dummy_file(self, crypto_symbol, file_date):
        crypto_dir = os.path.join(self.data_dir, crypto_symbol)
        os.makedirs(crypto_dir, exist_ok=True)
        file_name = f"{crypto_symbol}{file_date.strftime('%Y-%m-%d')}.csv.gz"
        file_path = os.path.join(crypto_dir, file_name)
        with open(file_path, 'w') as f:
            f.write("dummy content")
        return file_path

    def test_get_files_in_date_range(self):
        crypto_symbol = "BTCUSDT"
        self._create_dummy_file(crypto_symbol, date(2023, 1, 1))
        self._create_dummy_file(crypto_symbol, date(2023, 1, 2))
        self._create_dummy_file(crypto_symbol, date(2023, 1, 3))

        start_date = date(2023, 1, 1)
        end_date = date(2023, 1, 2)

        files = self.processor._get_files_in_date_range(os.path.join(self.data_dir, crypto_symbol), crypto_symbol, start_date, end_date)
        self.assertEqual(len(files), 2)
        self.assertIn("BTCUSDT2023-01-01.csv.gz", files)
        self.assertIn("BTCUSDT2023-01-02.csv.gz", files)

    def test_process_files_for_crypto_success(self):
        crypto_symbol = "BTCUSDT"
        file_date = datetime.date(2023, 1, 1)
        self._create_dummy_file(crypto_symbol, file_date)

        mock_csv_data = [{'timestamp': '2023-01-01 00:00:00', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 1, 'price': 100}]
        mock_raw_trades = [RawTradeData(timestamp=datetime(2023,1,1), symbol='BTCUSDT', side='Buy', size=1, price=100, tick_direction='PlusTick')]
        mock_minute_data = [MinuteTradeData(timestamp=datetime(2023,1,1), symbol='BTCUSDT', buy_volume=100, sell_volume=0, net_volume=100, open_price=100, high_price=100, low_price=100, close_price=100)]

        self.mock_csv_reader.read_and_decompress.return_value = mock_csv_data
        self.mock_trade_parser.parse_csv_data.return_value = mock_raw_trades
        self.mock_numba_aggregator.aggregate_to_minute_data.return_value = mock_minute_data

        result = self.processor.process_files_for_crypto(crypto_symbol, file_date, file_date)

        self.assertTrue(result.success)
        self.assertEqual(result.files_processed, 1)
        self.assertEqual(result.records_processed, 1)
        self.assertEqual(result.errors, [])
        self.mock_csv_reader.read_and_decompress.assert_called_once()
        self.mock_trade_parser.parse_csv_data.assert_called_once()
        self.mock_numba_aggregator.aggregate_to_minute_data.assert_called_once()
        self.mock_db_service.bulk_insert_aggregated_data.assert_called_once()
        self.mock_result_saver.save_aggregated_data.assert_called_once()

    def test_process_files_for_crypto_no_files(self):
        crypto_symbol = "BTCUSDT"
        file_date = datetime.date(2023, 1, 1)
        # No dummy files created

        result = self.processor.process_files_for_crypto(crypto_symbol, file_date, file_date)

        self.assertFalse(result.success)
        self.assertEqual(result.files_processed, 0)
        self.assertEqual(result.records_processed, 0)
        self.assertEqual(result.errors, [])
        self.mock_csv_reader.read_and_decompress.assert_not_called()

    @patch('app.processor.processor.DataProcessor._get_files_in_date_range')
    def test_process_files_for_crypto_error_in_reading(self, mock_get_files):
        crypto_symbol = "BTCUSDT"
        file_date = date(2023, 1, 1)
        mock_get_files.return_value = [f"{crypto_symbol}{file_date.strftime('%Y-%m-%d')}.csv.gz"]

        self.mock_csv_reader.read_and_decompress.side_effect = Exception("Read error")

        result = self.processor.process_files_for_crypto(crypto_symbol, file_date, file_date)

        self.assertFalse(result.success)
        self.assertEqual(result.files_processed, 0)
        self.assertEqual(result.records_processed, 0)
        self.assertIn("Read error", result.errors[0])

    @patch('os.listdir', return_value=['BTCUSDT', 'ETHUSDT', 'aggregated'])
    @patch('concurrent.futures.ProcessPoolExecutor')
    def test_process_files_for_all_cryptos_success(self, mock_executor_class, mock_listdir):
        # Capture self.data_dir in the closure for the side_effect
        data_dir_for_patch = self.data_dir
        
        with patch('os.path.isdir', side_effect=lambda x: x != os.path.join(data_dir_for_patch, 'aggregated')) as mock_isdir:
            # Create mock futures with their results and completion status
            mock_future_btc = MagicMock()
            mock_future_btc.result.return_value = ProcessingResult(True, 1, 100, [], 1.0)
            mock_future_btc.done.return_value = True

            mock_future_eth = MagicMock()
            mock_future_eth.result.return_value = ProcessingResult(True, 1, 200, [], 2.0)
            mock_future_eth.done.return_value = True

            # Create a mock executor instance
            mock_executor_instance = MagicMock()
            # Configure the mock executor's submit method
            mock_executor_instance.submit.side_effect = [mock_future_btc, mock_future_eth]
            
            # Configure the mock executor's as_completed method to yield our mock futures
            # This directly simulates the iteration over completed futures
            mock_executor_instance.as_completed.return_value = iter([mock_future_btc, mock_future_eth])

            # When ProcessPoolExecutor is instantiated, return our mock instance
            mock_executor_class.return_value.__enter__.return_value = mock_executor_instance
            mock_executor_class.return_value.__exit__.return_value = None # Ensure context manager exits cleanly

            start_date = date(2023, 1, 1)
            end_date = date(2023, 1, 1)

            results = self.processor.process_files_for_all_cryptos(start_date, end_date)

            self.assertIn("BTCUSDT", results)
            self.assertIn("ETHUSDT", results)
            self.assertTrue(results["BTCUSDT"].success)
            self.assertTrue(results["ETHUSDT"].success)
            self.assertEqual(results["BTCUSDT"].records_processed, 100)
            self.assertEqual(results["ETHUSDT"].records_processed, 200)

            # Assert that submit was called for each crypto symbol
            mock_executor_instance.submit.assert_has_calls([
                call(DataProcessor._process_single_crypto_task, 'BTCUSDT', start_date, end_date, self.data_dir, None),
                call(DataProcessor._process_single_crypto_task, 'ETHUSDT', start_date, end_date, self.data_dir, None)
            ], any_order=True)

    @patch('os.listdir', return_value=['BTCUSDT'])
    @patch('os.path.isdir', return_value=True)
    @patch('concurrent.futures.ProcessPoolExecutor')
    def test_process_files_for_all_cryptos_with_stop_event(self, mock_executor, mock_isdir, mock_listdir):
        stop_event = threading.Event()
        mock_future_btc = MagicMock()
        mock_future_btc.result.return_value = ProcessingResult(True, 1, 100, [], 1.0)

        mock_executor_instance = MagicMock()
        mock_executor_instance.__enter__.return_value.submit.return_value = mock_future_btc
        mock_executor_instance.__enter__.return_value.as_completed.return_value = [mock_future_btc]
        mock_executor.return_value = mock_executor_instance

        start_date = date(2023, 1, 1)
        end_date = date(2023, 1, 1)

        # Set stop event immediately
        stop_event.set()

        results = self.processor.process_files_for_all_cryptos(start_date, end_date, stop_event)

        # Expect no results as processing should be cancelled early
        self.assertEqual(len(results), 0)

if __name__ == '__main__':
    unittest.main()