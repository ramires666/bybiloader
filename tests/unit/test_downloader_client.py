import unittest
from unittest.mock import patch, MagicMock
import datetime

from app.downloader.client import BybitClient
import config.config as config

class TestBybitClient(unittest.TestCase):

    def setUp(self):
        self.base_url = "http://test.bybit.com/trading"
        self.client = BybitClient(self.base_url)

    @patch('requests.Session.get')
    def test_get_crypto_folders(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.text = """
            <a href="../">../</a>
            <a href="BTCUSDT/">BTCUSDT/</a>
            <a href="ETHUSDT/">ETHUSDT/</a>
            <a href="some_file.txt">some_file.txt</a>
        """
        mock_get.return_value = mock_response

        folders = self.client.get_crypto_folders()
        self.assertEqual(folders, ["BTCUSDT", "ETHUSDT"])
        mock_get.assert_called_once_with(self.base_url, timeout=config.DOWNLOAD_TIMEOUT)

    @patch('requests.Session.get')
    def test_get_csv_gz_files(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.text = """
            <a href="../">../</a>
            <a href="BTCUSDT2023-01-01.csv.gz">BTCUSDT2023-01-01.csv.gz</a>
            <a href="BTCUSDT2023-01-02.csv.gz">BTCUSDT2023-01-02.csv.gz</a>
            <a href="some_other_file.csv">some_other_file.csv</a>
        """
        mock_get.return_value = mock_response

        files = self.client.get_csv_gz_files("BTCUSDT")
        self.assertEqual(files, ["BTCUSDT2023-01-01.csv.gz", "BTCUSDT2023-01-02.csv.gz"])
        mock_get.assert_called_once_with(f"{self.base_url}/BTCUSDT/", timeout=config.DOWNLOAD_TIMEOUT)

    @patch('requests.Session.get')
    def test_get_csv_gz_files_with_date_filter(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.text = """
            <a href="BTCUSDT2023-01-01.csv.gz">BTCUSDT2023-01-01.csv.gz</a>
            <a href="BTCUSDT2023-01-02.csv.gz">BTCUSDT2023-01-02.csv.gz</a>
            <a href="BTCUSDT2023-01-03.csv.gz">BTCUSDT2023-01-03.csv.gz</a>
        """
        mock_get.return_value = mock_response

        start_date = datetime.date(2023, 1, 2)
        end_date = datetime.date(2023, 1, 2)
        files = self.client.get_csv_gz_files("BTCUSDT", start_date, end_date)
        self.assertEqual(files, ["BTCUSDT2023-01-02.csv.gz"])

    def test_extract_date_from_filename(self):
        filename = "BTCUSDT2023-01-15.csv.gz"
        expected_date = datetime.date(2023, 1, 15)
        self.assertEqual(self.client._extract_date_from_filename(filename), expected_date)

        filename_no_date = "BTCUSDT.csv.gz"
        self.assertIsNone(self.client._extract_date_from_filename(filename_no_date))

        filename_invalid_date = "BTCUSDT2023/01/15.csv.gz"
        self.assertIsNone(self.client._extract_date_from_filename(filename_invalid_date))
