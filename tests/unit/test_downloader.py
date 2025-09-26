import unittest
import os
import requests
import datetime
from unittest.mock import patch, MagicMock
from bs4 import BeautifulSoup

from app.downloader.client import BybitClient
from config.config import DOWNLOAD_TIMEOUT

class TestBybitClient(unittest.TestCase):

    def setUp(self):
        self.base_url = "http://test.bybit.com"
        self.client = BybitClient(self.base_url)

    @patch('requests.Session.get')
    def test_get_crypto_folders_success(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
            <a href="../">../</a>
            <a href="BTCUSDT/">BTCUSDT/</a>
            <a href="ETHUSDT/">ETHUSDT/</a>
            <a href="file.txt">file.txt</a>
        '''
        mock_get.return_value = mock_response

        folders = self.client.get_crypto_folders()
        self.assertEqual(folders, ["BTCUSDT", "ETHUSDT"])
        mock_get.assert_called_once_with(self.base_url, timeout=DOWNLOAD_TIMEOUT)

    @patch('requests.Session.get')
    def test_get_crypto_folders_no_folders(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
            <a href="../">../</a>
            <a href="file.txt">file.txt</a>
        '''
        mock_get.return_value = mock_response

        folders = self.client.get_crypto_folders()
        self.assertEqual(folders, [])

    @patch('requests.Session.get')
    def test_get_crypto_folders_network_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.RequestException("Network error")

        folders = self.client.get_crypto_folders()
        self.assertEqual(folders, [])

    @patch('requests.Session.get')
    def test_get_csv_gz_files_success_no_date_filter(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
            <a href="../">../</a>
            <a href="BTCUSDT2023-01-01.csv.gz">BTCUSDT2023-01-01.csv.gz</a>
            <a href="BTCUSDT2023-01-02.csv.gz">BTCUSDT2023-01-02.csv.gz</a>
            <a href="other_file.txt">other_file.txt</a>
        '''
        mock_get.return_value = mock_response

        files = self.client.get_csv_gz_files("BTCUSDT")
        self.assertEqual(files, ["BTCUSDT2023-01-01.csv.gz", "BTCUSDT2023-01-02.csv.gz"])
        mock_get.assert_called_once_with(f"{self.base_url}/BTCUSDT/", timeout=DOWNLOAD_TIMEOUT)

    @patch('requests.Session.get')
    def test_get_csv_gz_files_success_with_date_filter(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
            <a href="BTCUSDT2023-01-01.csv.gz">BTCUSDT2023-01-01.csv.gz</a>
            <a href="BTCUSDT2023-01-02.csv.gz">BTCUSDT2023-01-02.csv.gz</a>
            <a href="BTCUSDT2023-01-03.csv.gz">BTCUSDT2023-01-03.csv.gz</a>
        '''
        mock_get.return_value = mock_response

        start_date = datetime.date(2023, 1, 2)
        end_date = datetime.date(2023, 1, 2)
        files = self.client.get_csv_gz_files("BTCUSDT", start_date, end_date)
        self.assertEqual(files, ["BTCUSDT2023-01-02.csv.gz"])

    @patch('requests.Session.get')
    def test_get_csv_gz_files_network_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.RequestException("Network error")

        files = self.client.get_csv_gz_files("BTCUSDT")
        self.assertEqual(files, [])

    def test_extract_date_from_filename_valid(self):
        filename = "BTCUSDT2023-01-15.csv.gz"
        date_obj = self.client._extract_date_from_filename(filename)
        self.assertEqual(date_obj, datetime.date(2023, 1, 15))

    def test_extract_date_from_filename_invalid_format(self):
        filename = "BTCUSDT2023/01/15.csv.gz"
        date_obj = self.client._extract_date_from_filename(filename)
        self.assertIsNone(date_obj)

    def test_extract_date_from_filename_no_date(self):
        filename = "BTCUSDT.csv.gz"
        date_obj = self.client._extract_date_from_filename(filename)
        self.assertIsNone(date_obj)

if __name__ == '__main__':
    unittest.main()