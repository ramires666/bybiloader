import unittest
import pandas as pd
from datetime import datetime
from unittest.mock import patch

from app.processor.parser import TradeParser, handle_missing_data, camel_to_snake
from app.models import RawTradeData

class TestTradeParser(unittest.TestCase):

    def setUp(self):
        self.parser = TradeParser()

    def test_handle_missing_data_all_present(self):
        data = {
            'timestamp': '2023-01-01 10:00:00',
            'symbol': 'BTCUSDT',
            'side': 'Buy',
            'size': 1.0,
            'price': 100.0,
            'tickDirection': 'PlusTick',
            'grossValue': 100.0,
            'homeNotional': 1.0,
            'foreignNotional': 100.0
        }
        processed = handle_missing_data(data)
        self.assertEqual(processed, data)

    def test_handle_missing_data_some_missing(self):
        data = {
            'timestamp': '2023-01-01 10:00:00',
            'symbol': 'BTCUSDT',
            'side': 'Sell',
            'size': None,
            'price': 99.0
        }
        processed = handle_missing_data(data)
        self.assertEqual(processed['size'], 0.0)
        self.assertEqual(processed['tickDirection'], '')
        self.assertEqual(processed['grossValue'], 0.0)

    def test_handle_missing_data_invalid_numeric(self):
        data = {
            'timestamp': '2023-01-01 10:00:00',
            'symbol': 'BTCUSDT',
            'side': 'Buy',
            'size': 'abc',
            'price': 100.0
        }
        processed = handle_missing_data(data)
        self.assertEqual(processed['size'], 0.0)

    def test_handle_missing_data_invalid_side(self):
        data = {
            'timestamp': '2023-01-01 10:00:00',
            'symbol': 'BTCUSDT',
            'side': 'Invalid',
            'size': 1.0,
            'price': 100.0
        }
        processed = handle_missing_data(data)
        self.assertEqual(processed['side'], '')

    def test_camel_to_snake(self):
        self.assertEqual(camel_to_snake("camelCase"), "camel_case")
        self.assertEqual(camel_to_snake("PascalCase"), "pascal_case")
        self.assertEqual(camel_to_snake("snake_case"), "snake_case")
        self.assertEqual(camel_to_snake("timestamp"), "timestamp")

    def test_parse_csv_data_empty(self):
        self.assertEqual(self.parser.parse_csv_data([]), [])

    def test_parse_csv_data_success(self):
        csv_data = [
            {
                'timestamp': '2023-01-01T10:00:00Z',
                'symbol': 'BTCUSDT',
                'side': 'Buy',
                'size': 1.0,
                'price': 100.0,
                'tickDirection': 'PlusTick',
                'grossValue': 100.0,
                'homeNotional': 1.0,
                'foreignNotional': 100.0
            },
            {
                'timestamp': '2023-01-01T10:00:01Z',
                'symbol': 'ETHUSDT',
                'side': 'Sell',
                'size': 0.5,
                'price': 2000.0,
                'tickDirection': 'MinusTick',
                'grossValue': 1000.0,
                'homeNotional': 0.5,
                'foreignNotional': 1000.0
            }
        ]
        parsed_trades = self.parser.parse_csv_data(csv_data)
        self.assertEqual(len(parsed_trades), 2)
        self.assertIsInstance(parsed_trades[0], RawTradeData)
        self.assertEqual(parsed_trades[0].symbol, "BTCUSDT")
        self.assertEqual(parsed_trades[1].symbol, "ETHUSDT")

    def test_parse_csv_data_with_missing_fields(self):
        csv_data = [
            {
                'timestamp': '2023-01-01T10:00:00Z',
                'symbol': 'BTCUSDT',
                'side': 'Buy',
                'price': 100.0 # size is missing
            }
        ]
        parsed_trades = self.parser.parse_csv_data(csv_data)
        self.assertEqual(len(parsed_trades), 1)
        self.assertEqual(parsed_trades[0].size, 0.0)

    def test_parse_csv_data_with_invalid_timestamp(self):
        csv_data = [
            {
                'timestamp': 'invalid-timestamp',
                'symbol': 'BTCUSDT',
                'side': 'Buy',
                'size': 1.0,
                'price': 100.0
            }
        ]
        parsed_trades = self.parser.parse_csv_data(csv_data)
        self.assertEqual(len(parsed_trades), 0) # Invalid timestamp should cause row to be skipped

if __name__ == '__main__':
    unittest.main()