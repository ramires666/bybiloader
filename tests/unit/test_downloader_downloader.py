import unittest
import os
import tempfile
import shutil
import datetime
from unittest.mock import patch, MagicMock, call
import threading
import requests

from app.downloader.downloader import CryptoDataDownloader
from app.downloader.client import BybitClient
from app.downloader.progress import ProgressManager
from app.downloader.validator import FileValidator
from config.config import BASE_URL, DEFAULT_DOWNLOAD_THREADS, MAX_RETRY_ATTEMPTS, DATA_DIR

class TestCryptoDataDownloader(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.test_dir, "data")
        self.progress_file = os.path.join(self.data_dir, ".download_progress.json")

        # Mock dependencies
        self.mock_bybit_client = MagicMock(spec=BybitClient)
        self.mock_bybit_client.base_url = BASE_URL
        self.mock_progress_manager = MagicMock(spec=ProgressManager)
        self.mock_file_validator = MagicMock(spec=FileValidator)

        with (patch('app.downloader.downloader.BybitClient', return_value=self.mock_bybit_client),
              patch('app.downloader.downloader.ProgressManager', return_value=self.mock_progress_manager),
              patch('app.downloader.downloader.FileValidator', return_value=self.mock_file_validator)):
            self.downloader = CryptoDataDownloader(base_url=BASE_URL, data_dir=self.data_dir, max_threads=1)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    @patch('requests.Session.get')
    @patch('builtins.open', new_callable=MagicMock)
    @patch('os.rename')
    @patch('os.path.exists', return_value=False) # Keep this to ensure it's a fresh download
    def test_download_file_success(self, mock_exists, mock_rename, mock_open, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {'content-length': '100'}
        mock_response.iter_content.return_value = [b'chunk1', b'chunk2']
        mock_get.return_value = mock_response

        self.mock_progress_manager.is_file_completed.return_value = False
        self.mock_progress_manager.is_file_in_progress.return_value = False
        # Simulate a fresh download that is immediately valid
        self.mock_file_validator.validate_integrity.return_value = True

        result = self.downloader.download_file("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")

        self.assertTrue(result)
        self.mock_progress_manager.mark_file_in_progress.assert_called_once() # Should be called once now
        self.mock_progress_manager.mark_file_completed.assert_called_once()
        mock_rename.assert_called_once()
        self.mock_progress_manager.reset_mock() # Reset mock after assertion

    @patch('requests.Session.get')
    @patch('builtins.open', new_callable=MagicMock)
    @patch('os.rename')
    @patch('os.path.exists', return_value=True)
    def test_download_file_already_completed_and_valid(self, mock_exists, mock_rename, mock_open, mock_get):
        self.mock_progress_manager.is_file_completed.return_value = True
        self.mock_file_validator.validate_integrity.return_value = True

        result = self.downloader.download_file("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")

        self.assertTrue(result)
        self.mock_progress_manager.is_file_completed.assert_called_once_with("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")
        self.mock_file_validator.validate_integrity.assert_called_once()
        mock_get.assert_not_called()

    @patch('requests.Session.get')
    @patch('builtins.open', new_callable=MagicMock)
    @patch('os.rename')
    @patch('os.path.exists', return_value=True)
    def test_download_file_corrupt_exists_redownload(self, mock_exists, mock_rename, mock_open, mock_get):
        self.mock_progress_manager.is_file_completed.return_value = False
        self.mock_progress_manager.is_file_in_progress.return_value = False
        self.mock_file_validator.validate_integrity.side_effect = [False, True] # Existing is corrupt, redownload is valid

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {'content-length': '100'}
        mock_response.iter_content.return_value = [b'chunk1', b'chunk2']
        mock_get.return_value = mock_response

        result = self.downloader.download_file("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")

        self.assertTrue(result)
        self.mock_file_validator.cleanup_corrupt_file.assert_called_once()
        self.mock_progress_manager.mark_file_completed.assert_called_once()

    @patch('requests.Session.get')
    def test_download_file_max_retries_reached(self, mock_get):
        mock_get.side_effect = requests.exceptions.RequestException("Network error")
        self.mock_progress_manager.is_file_completed.return_value = False
        self.mock_progress_manager.is_file_in_progress.return_value = False

        result = self.downloader.download_file("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")

        self.assertFalse(result)
        self.assertEqual(mock_get.call_count, MAX_RETRY_ATTEMPTS + 1)
        self.assertEqual(self.mock_progress_manager.mark_file_failed.call_count, MAX_RETRY_ATTEMPTS + 1)
        self.mock_progress_manager.reset_mock() # Reset mock after assertion

    @patch('app.downloader.downloader.CryptoDataDownloader.download_file', return_value=True)
    def test_download_files_in_parallel_success(self, mock_download_file):
        self.mock_bybit_client.get_crypto_folders.return_value = ["BTCUSDT", "ETHUSDT"]
        self.mock_bybit_client.get_csv_gz_files.side_effect = [
            ["BTCUSDT2023-01-01.csv.gz", "BTCUSDT2023-01-02.csv.gz"],
            ["ETHUSDT2023-01-01.csv.gz"]
        ]

        result = self.downloader.download_files_in_parallel()

        self.assertTrue(result)
        self.assertEqual(mock_download_file.call_count, 3)

    @patch('app.downloader.downloader.CryptoDataDownloader.download_file', return_value=False)
    def test_download_files_in_parallel_failure(self, mock_download_file):
        self.mock_bybit_client.get_crypto_folders.return_value = ["BTCUSDT"]
        self.mock_bybit_client.get_csv_gz_files.return_value = ["BTCUSDT2023-01-01.csv.gz"]

        result = self.downloader.download_files_in_parallel()

        self.assertFalse(result)
        self.assertEqual(mock_download_file.call_count, 1)

    @patch('app.downloader.downloader.CryptoDataDownloader.download_files_in_parallel', return_value=True)
    @patch('app.downloader.downloader.CryptoDataDownloader._get_default_date_range', return_value=(datetime.date(2023,1,1), datetime.date(2023,1,31)))
    def test_download_threaded_success(self, mock_get_default_date_range, mock_download_files_in_parallel):
        self.mock_progress_manager.should_reset_progress.return_value = True
        self.mock_bybit_client.get_crypto_folders.return_value = ["BTCUSDT"]

        result = self.downloader.download()

        self.assertTrue(result)
        self.mock_progress_manager.reset_progress.assert_called_once()
        mock_download_files_in_parallel.assert_called_once()

    @patch('app.downloader.downloader.CryptoDataDownloader.download_crypto_files_consecutive', return_value=True)
    @patch('app.downloader.downloader.CryptoDataDownloader._get_default_date_range', return_value=(datetime.date(2023,1,1), datetime.date(2023,1,31)))
    def test_download_consecutive_success(self, mock_get_default_date_range, mock_download_crypto_files_consecutive):
        self.mock_progress_manager.should_reset_progress.return_value = True
        self.mock_bybit_client.get_crypto_folders.return_value = ["BTCUSDT", "ETHUSDT"]

        result = self.downloader.download(threaded=False)

        self.assertTrue(result)
        self.mock_progress_manager.reset_progress.assert_called_once()
        self.assertEqual(mock_download_crypto_files_consecutive.call_count, 2)

    def test_get_default_date_range(self):
        with patch('app.downloader.downloader.datetime') as mock_dt:
            mock_dt.date.today.return_value = datetime.date(2024, 9, 26)
            mock_dt.date.side_effect = lambda *args, **kw: datetime.date(*args, **kw)
            mock_dt.timedelta = datetime.timedelta # Ensure timedelta is available

            start_date, end_date = self.downloader._get_default_date_range()

            self.assertEqual(start_date, datetime.date(2023, 1, 1))
            self.assertEqual(end_date, datetime.date(2023, 12, 31))

if __name__ == '__main__':
    unittest.main()