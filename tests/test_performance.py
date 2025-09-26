import unittest
import os
import time
from unittest.mock import patch, MagicMock, call
import numpy as np
from datetime import datetime, date
import pandas as pd
import gzip
from datetime import timedelta

from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.processor.aggregator import NumbaAggregator, _aggregate_core # Import NumbaAggregator
from app.processor.reader import CsvReader
from app.processor.parser import TradeParser
from app.models import RawTradeData, MinuteTradeData, ProcessingResult

class TestPerformance(unittest.TestCase):

    def setUp(self):
        self.test_data_dir = 'test_data'
        os.makedirs(self.test_data_dir, exist_ok=True)
        self.mock_db_service = MagicMock()
        self.processor = DataProcessor(data_dir=self.test_data_dir, db_service=self.mock_db_service)
        self.csv_reader = CsvReader()
        self.trade_parser = TradeParser()
        self.numba_aggregator = NumbaAggregator()

        # Create a dummy CSV.GZ file for testing
        self.dummy_csv_content = "trdMatchID,RPI,timestamp,symbol,side,size,price,tickDirection,grossValue,homeNotional,foreignNotional\n"
        for i in range(1000):
            ts = (datetime(2023, 1, 1, 10, 0, 0) + timedelta(seconds=i)).isoformat(timespec='seconds') + "Z"
            side = "Buy" if i % 2 == 0 else "Sell"
            self.dummy_csv_content += f"1,0,{ts},BTCUSDT,{side},0.1,10000.0,PlusTick,1000.0,0.1,1000.0\n"
        self.dummy_gz_filepath = os.path.join(self.test_data_dir, "BTCUSDT", "BTCUSDT2023-01-01.csv.gz")
        os.makedirs(os.path.dirname(self.dummy_gz_filepath), exist_ok=True)
        with gzip.open(self.dummy_gz_filepath, 'wb') as f:
            f.write(self.dummy_csv_content.encode('utf-8'))

    def tearDown(self):
        import shutil
        if os.path.exists(self.test_data_dir):
            shutil.rmtree(self.test_data_dir)

    @patch('app.downloader.client.BybitClient.get_csv_gz_files')
    @patch('app.downloader.downloader.CryptoDataDownloader.download_file')
    def test_parallel_downloader_performance(self, mock_download_file, mock_get_csv_gz_files):
        mock_get_csv_gz_files.return_value = [f'file{i}.csv.gz' for i in range(100)] # Simulate 100 files
        mock_download_file.return_value = True

        downloader = CryptoDataDownloader(data_dir=self.test_data_dir, max_threads=10)
        
        crypto_folders = ['BTCUSDT', 'ETHUSDT']
        start_time = time.perf_counter()
        downloader.download_files_in_parallel(crypto_folders=crypto_folders)
        end_time = time.perf_counter()
        duration = end_time - start_time

        self.assertEqual(mock_download_file.call_count, 200) # 2 folders * 100 files
        print(f"\nParallel Downloader (100 files/folder, 10 threads): {duration:.4f} seconds")

    def test_csv_reader_performance(self):
        start_time = time.perf_counter()
        data = self.csv_reader.read_and_decompress(self.dummy_gz_filepath)
        end_time = time.perf_counter()
        duration = end_time - start_time
        self.assertEqual(len(data), 1000)
        print(f"\nCsvReader (1000 records): {duration:.4f} seconds")

    def test_trade_parser_performance(self):
        csv_data = self.csv_reader.read_and_decompress(self.dummy_gz_filepath)
        start_time = time.perf_counter()
        raw_trades = self.trade_parser.parse_csv_data(csv_data)
        end_time = time.perf_counter()
        duration = end_time - start_time
        self.assertEqual(len(raw_trades), 1000)
        print(f"TradeParser (1000 records): {duration:.4f} seconds")

    def test_numba_aggregator_performance(self):
        csv_data = self.csv_reader.read_and_decompress(self.dummy_gz_filepath)
        raw_trades = self.trade_parser.parse_csv_data(csv_data)
        start_time = time.perf_counter()
        minute_data = self.numba_aggregator.aggregate_to_minute_data(raw_trades)
        end_time = time.perf_counter()
        duration = end_time - start_time
        self.assertGreater(len(minute_data), 0)
        print(f"NumbaAggregator (1000 raw trades): {duration:.4f} seconds")

    @patch('app.processor.saver.ResultSaver.save_aggregated_data', return_value=True)
    @patch('app.storage.service.DatabaseService.bulk_insert_aggregated_data', return_value=True)
    def test_data_processor_end_to_end_performance(self, mock_db_insert, mock_save_csv):
        # Simulate multiple files for a crypto
        crypto_dir = os.path.join(self.test_data_dir, "TESTCRYPTO")
        os.makedirs(crypto_dir, exist_ok=True)
        for i in range(5):
            filepath = os.path.join(crypto_dir, f"TESTCRYPTO2023-01-0{i+1}.csv.gz")
            with gzip.open(filepath, 'wb') as f:
                f.write(self.dummy_csv_content.encode('utf-8'))

        start_time = time.perf_counter()
        result = self.processor.process_files_for_crypto("TESTCRYPTO", date(2023,1,1), date(2023,1,5))
        end_time = time.perf_counter()
        duration = end_time - start_time

        self.assertTrue(result.success)
        self.assertEqual(result.files_processed, 5)
        self.assertEqual(result.records_processed, 5000) # 5 files * 1000 records/file
        mock_db_insert.assert_called_once()
        mock_save_csv.assert_called_once()
        print(f"DataProcessor (5 files, 5000 records): {duration:.4f} seconds")

    def test_numba_aggregation_core(self):
        timestamps = np.array([1672567200.0, 1672567200.0, 1672567260.0, 1672567260.0])
        sides = np.array([1, 0, 1, 1], dtype=np.int8)
        sizes = np.array([0.5, 0.2, 0.1, 0.3], dtype=np.float64)
        prices = np.array([100.0, 101.0, 102.0, 103.0], dtype=np.float64)

        result = _aggregate_core(timestamps, sides, sizes, prices)

        self.assertEqual(result.shape[0], 2)

        self.assertEqual(result[0, 0], 1672567200.0)
        self.assertAlmostEqual(result[0, 1], 0.5 * 100.0 + 0.2 * 101.0) # buy_volume
        self.assertAlmostEqual(result[0, 2], 0.0) # sell_volume
        self.assertAlmostEqual(result[0, 3], 0.5 * 100.0 + 0.2 * 101.0) # net_volume
        self.assertAlmostEqual(result[0, 4], 100.0) # open_price
        self.assertAlmostEqual(result[0, 5], 101.0) # high_price
        self.assertAlmostEqual(result[0, 6], 100.0) # low_price
        self.assertAlmostEqual(result[0, 7], 101.0) # close_price

        self.assertEqual(result[1, 0], 1672567260.0)
        self.assertAlmostEqual(result[1, 1], 0.1 * 102.0 + 0.3 * 103.0) # buy_volume
        self.assertAlmostEqual(result[1, 2], 0.0) # sell_volume
        self.assertAlmostEqual(result[1, 3], 0.1 * 102.0 + 0.3 * 103.0) # net_volume
        self.assertAlmostEqual(result[1, 4], 102.0) # open_price
        self.assertAlmostEqual(result[1, 5], 103.0) # high_price
        self.assertAlmostEqual(result[1, 6], 102.0) # low_price
        self.assertAlmostEqual(result[1, 7], 103.0) # close_price

    @patch('app.processor.aggregator.NumbaAggregator.aggregate_to_minute_data')
    def test_numba_wrapper_aggregation(self, mock_aggregate_to_minute_data):
        processor = DataProcessor()
        raw_trades = [
            RawTradeData.from_dict({'timestamp': '2023-01-01T10:00:05Z', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 0.5, 'price': 100.0, 'tick_direction': 'PlusTick'}),
            RawTradeData.from_dict({'timestamp': '2023-01-01T10:00:15Z', 'symbol': 'BTCUSDT', 'side': 'Sell', 'size': 0.2, 'price': 101.0, 'tick_direction': 'MinusTick'}),
            RawTradeData.from_dict({'timestamp': '2023-01-01T10:01:05Z', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 0.1, 'price': 102.0, 'tick_direction': 'PlusTick'}),
            RawTradeData.from_dict({'timestamp': '2023-01-01T10:01:25Z', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 0.3, 'price': 103.0, 'tick_direction': 'ZeroPlusTick'}),
        ]

        mock_aggregate_to_minute_data.return_value = [
            MagicMock(spec=MinuteTradeData, timestamp=datetime(2023, 1, 1, 10, 0), symbol='BTCUSDT', buy_volume=0.5, sell_volume=0.2, net_volume=0.3),
            MagicMock(spec=MinuteTradeData, timestamp=datetime(2023, 1, 1, 10, 1), symbol='BTCUSDT', buy_volume=0.4, sell_volume=0.0, net_volume=0.4)
        ]

        minute_data = processor.aggregator.aggregate_to_minute_data(raw_trades)

        self.assertEqual(len(minute_data), 2)
        
        self.assertEqual(minute_data[0].timestamp, datetime(2023, 1, 1, 10, 0))
        self.assertAlmostEqual(minute_data[0].buy_volume, 0.5)
        self.assertAlmostEqual(minute_data[0].sell_volume, 0.2)
        self.assertAlmostEqual(minute_data[0].net_volume, 0.3)

        self.assertEqual(minute_data[1].timestamp, datetime(2023, 1, 1, 10, 1))
        self.assertAlmostEqual(minute_data[1].buy_volume, 0.4)
        self.assertAlmostEqual(minute_data[1].sell_volume, 0.0)
        self.assertAlmostEqual(minute_data[1].net_volume, 0.4)

if __name__ == '__main__':
    unittest.main()
