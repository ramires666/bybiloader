import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime

from app.web.services.data_service import DataService
from app.storage.service import DatabaseService
from app.downloader.downloader import CryptoDataDownloader
from app.downloader.client import BybitClient

class TestDataService(unittest.TestCase):

    def setUp(self):
        self.mock_db_service = MagicMock(spec=DatabaseService)
        self.mock_downloader = MagicMock(spec=CryptoDataDownloader)
        self.mock_downloader.client = MagicMock(spec=BybitClient) # Mock the client attribute
        self.service = DataService(self.mock_db_service, self.mock_downloader)

    def test_get_available_cryptocurrencies_success(self):
        self.mock_db_service.get_available_symbols.return_value = ["BTCUSDT", "ETHUSDT"]
        self.mock_downloader.client.get_crypto_folders.return_value = ["ETHUSDT", "LTCUSDT"]

        symbols = self.service.get_available_cryptocurrencies()

        self.assertEqual(symbols, ["BTCUSDT", "ETHUSDT", "LTCUSDT"])
        self.mock_db_service.get_available_symbols.assert_called_once()
        self.mock_downloader.client.get_crypto_folders.assert_called_once()

    def test_get_available_cryptocurrencies_empty(self):
        self.mock_db_service.get_available_symbols.return_value = []
        self.mock_downloader.client.get_crypto_folders.return_value = []

        symbols = self.service.get_available_cryptocurrencies()

        self.assertEqual(symbols, [])

    def test_get_available_cryptocurrencies_exception(self):
        self.mock_db_service.get_available_symbols.side_effect = Exception("DB error")

        symbols = self.service.get_available_cryptocurrencies()

        self.assertEqual(symbols, [])

    def test_get_data_statistics_success(self):
        self.mock_db_service.get_data_statistics.return_value = {'raw_count': 100}

        stats = self.service.get_data_statistics()

        self.assertEqual(stats, {'raw_count': 100})
        self.mock_db_service.get_data_statistics.assert_called_once()

    def test_get_data_statistics_exception(self):
        self.mock_db_service.get_data_statistics.side_effect = Exception("DB error")

        stats = self.service.get_data_statistics()

        self.assertEqual(stats, {})

    def test_get_raw_trade_data_success(self):
        start = datetime(2023, 1, 1)
        end = datetime(2023, 1, 2)
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.return_value = [{'symbol': 'BTCUSDT'}]

        data = self.service.get_raw_trade_data("BTCUSDT", start, end, limit=10)

        self.assertEqual(data, [{'symbol': 'BTCUSDT'}])
        self.mock_db_service.get_raw_trades_by_symbol_and_timerange.assert_called_once_with("BTCUSDT", start, end, 10)

    def test_get_aggregated_data_success(self):
        start = datetime(2023, 1, 1)
        end = datetime(2023, 1, 2)
        self.mock_db_service.get_aggregated_data_by_symbol_and_timerange.return_value = [{'symbol': 'BTCUSDT'}]

        data = self.service.get_aggregated_data("BTCUSDT", start, end, limit=10)

        self.assertEqual(data, [{'symbol': 'BTCUSDT'}])
        self.mock_db_service.get_aggregated_data_by_symbol_and_timerange.assert_called_once_with("BTCUSDT", start, end, 10)

if __name__ == '__main__':
    unittest.main()