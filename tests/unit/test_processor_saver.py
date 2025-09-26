import unittest
import os
import tempfile
import shutil
import pandas as pd
from datetime import datetime

from app.processor.saver import ResultSaver
from app.models import MinuteTradeData

class TestResultSaver(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.output_dir = os.path.join(self.test_dir, "data")
        self.saver = ResultSaver(self.output_dir)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_init_creates_output_dir(self):
        expected_path = os.path.join(self.output_dir, "aggregated")
        self.assertTrue(os.path.exists(expected_path))

    def test_save_aggregated_data_success(self):
        crypto_symbol = "BTCUSDT"
        minute_data = [
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 0), symbol="BTCUSDT", buy_volume=10, sell_volume=5, net_volume=5, open_price=100, high_price=101, low_price=99, close_price=100),
            MinuteTradeData(timestamp=datetime(2023, 1, 1, 10, 1), symbol="BTCUSDT", buy_volume=20, sell_volume=10, net_volume=10, open_price=100, high_price=101, low_price=99, close_price=100)
        ]

        result = self.saver.save_aggregated_data(crypto_symbol, minute_data)
        self.assertTrue(result)

        expected_file = os.path.join(self.output_dir, "aggregated", f"{crypto_symbol}_aggregated.csv")
        self.assertTrue(os.path.exists(expected_file))

        df = pd.read_csv(expected_file)
        self.assertEqual(len(df), 2)
        self.assertEqual(df['symbol'].iloc[0], "BTCUSDT")
        self.assertEqual(df['buy_volume'].iloc[0], 10)

    def test_save_aggregated_data_empty_list(self):
        crypto_symbol = "ETHUSDT"
        minute_data = []

        result = self.saver.save_aggregated_data(crypto_symbol, minute_data)
        self.assertTrue(result) # Should return True as it's not an error to save empty data

        expected_file = os.path.join(self.output_dir, "aggregated", f"{crypto_symbol}_aggregated.csv")
        self.assertFalse(os.path.exists(expected_file)) # No file should be created for empty data

    def test_save_aggregated_data_invalid_data(self):
        crypto_symbol = "LTCUSDT"
        # Simulate invalid data that cannot be converted to DataFrame
        minute_data = ["not a MinuteTradeData object"]

        result = self.saver.save_aggregated_data(crypto_symbol, minute_data)
        self.assertFalse(result)

        expected_file = os.path.join(self.output_dir, "aggregated", f"{crypto_symbol}_aggregated.csv")
        self.assertFalse(os.path.exists(expected_file))

if __name__ == '__main__':
    unittest.main()