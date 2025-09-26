import unittest
from unittest.mock import patch, MagicMock, call
from datetime import date, timedelta

from app.web.services.download_service import DownloadService
from app.downloader.downloader import CryptoDataDownloader
from app.downloader.progress import ProgressManager
from app.processor.processor import DataProcessor
from app.models import ProcessingResult

class TestDownloadService(unittest.TestCase):

    def setUp(self):
        self.mock_downloader = MagicMock(spec=CryptoDataDownloader)
        self.mock_downloader.progress_manager = MagicMock(spec=ProgressManager) # Mock the progress_manager attribute
        self.mock_processor = MagicMock(spec=DataProcessor)
        self.service = DownloadService(self.mock_downloader, self.mock_processor)

    @patch('app.web.services.download_service.date')
    def test_trigger_data_download_no_dates_provided(self, mock_date):
        mock_date.today.return_value = date(2023, 1, 31)
        mock_date.side_effect = lambda *args, **kw: date(*args, **kw)

        self.mock_downloader.download.return_value = True
        self.mock_processor.process_files_for_crypto.return_value = ProcessingResult(True, 1, 100, [], 1.0)

        result = self.service.trigger_data_download("BTCUSDT")

        self.assertTrue(result['success'])
        self.assertEqual(result['symbol'], "BTCUSDT")
        self.mock_downloader.download.assert_called_once_with(
            crypto_folder="BTCUSDT",
            start_date=date(2022, 1, 31),
            end_date=date(2023, 1, 31)
        )
        self.mock_processor.process_files_for_crypto.assert_called_once_with(
            "BTCUSDT", date(2022, 1, 31), date(2023, 1, 31)
        )

    def test_trigger_data_download_with_dates_provided(self):
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)
        self.mock_downloader.download.return_value = True
        self.mock_processor.process_files_for_crypto.return_value = ProcessingResult(True, 1, 100, [], 1.0)

        result = self.service.trigger_data_download("BTCUSDT", start_date=start, end_date=end)

        self.assertTrue(result['success'])
        self.assertEqual(result['symbol'], "BTCUSDT")
        self.mock_downloader.download.assert_called_once_with(
            crypto_folder="BTCUSDT",
            start_date=start,
            end_date=end
        )
        self.mock_processor.process_files_for_crypto.assert_called_once_with(
            "BTCUSDT", start, end
        )

    def test_trigger_data_download_downloader_fails(self):
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)
        self.mock_downloader.download.return_value = False

        result = self.service.trigger_data_download("BTCUSDT", start_date=start, end_date=end)

        self.assertFalse(result['success'])
        self.mock_downloader.download.assert_called_once()
        self.mock_processor.process_files_for_crypto.assert_not_called()

    def test_trigger_data_download_exception(self):
        self.mock_downloader.download.side_effect = Exception("Download error")

        result = self.service.trigger_data_download("BTCUSDT")

        self.assertFalse(result['success'])
        self.assertIn("Download error", result['message'])

    def test_get_download_progress_success(self):
        self.mock_downloader.progress_manager.current_progress = {'completed': 5}

        progress = self.service.get_download_progress()

        self.assertEqual(progress, {'completed': 5})

    def test_get_download_progress_exception(self):
        self.mock_downloader.progress_manager.current_progress.side_effect = Exception("Progress error")

        progress = self.service.get_download_progress()

        self.assertEqual(progress, {})

if __name__ == '__main__':
    unittest.main()