import unittest
from unittest.mock import patch, MagicMock, call
import os
import threading

from app.manager import ApplicationManager
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.storage.manager import DataManager
from app.jobs import JobManager
from app.web.services.data_service import DataService
from app.web.services.download_service import DownloadService
from app.web.services.processing_service import ProcessingService
from app.web.services.settings_service import SettingsService

class TestApplicationManager(unittest.TestCase):

    @patch('app.manager.os.makedirs')
    @patch('app.manager.CryptoDataDownloader')
    @patch('app.manager.DataManager')
    @patch('app.manager.DataProcessor')
    @patch('app.manager.JobManager')
    @patch('app.manager.DataService')
    @patch('app.manager.DownloadService')
    @patch('app.manager.ProcessingService')
    @patch('app.manager.SettingsService')
    def setUp(self, MockSettingsService, MockProcessingService, MockDownloadService, MockDataService, MockJobManager, MockDataProcessor, MockDataManager, MockCryptoDataDownloader, mock_makedirs):
        self.mock_downloader_instance = MockCryptoDataDownloader.return_value
        self.mock_data_manager_instance = MockDataManager.return_value
        self.mock_data_manager_instance.initialize.return_value = True
        self.mock_processor_instance = MockDataProcessor.return_value
        self.mock_job_manager_instance = MockJobManager.return_value
        self.mock_data_service_instance = MockDataService.return_value
        self.mock_download_service_instance = MockDownloadService.return_value
        self.mock_processing_service_instance = MockProcessingService.return_value
        self.mock_settings_service_instance = MockSettingsService.return_value

        self.app_manager = ApplicationManager()
        self.app_manager.initialize()
        # Ensure app_manager uses the mocked service instances for assertions
        self.app_manager.download_service = self.mock_download_service_instance
        self.app_manager.processing_service = self.mock_processing_service_instance

    def test_initialization_success(self):
        self.assertTrue(self.app_manager._initialized)
        self.assertIsNotNone(self.app_manager.downloader)
        self.assertIsNotNone(self.app_manager.processor)
        self.assertIsNotNone(self.app_manager.data_manager)
        self.assertIsNotNone(self.app_manager.job_manager)
        self.assertIsNotNone(self.app_manager.data_service)
        self.assertIsNotNone(self.app_manager.download_service)
        self.assertIsNotNone(self.app_manager.processing_service)
        self.assertIsNotNone(self.app_manager.settings_service)

        self.mock_data_manager_instance.initialize.assert_called_once()

    @patch('app.manager.DataManager')
    def test_initialization_data_manager_failure(self, MockDataManager):
        mock_data_manager_instance = MockDataManager.return_value
        mock_data_manager_instance.initialize.return_value = False

        manager = ApplicationManager()
        result = manager.initialize()

        self.assertFalse(result)
        self.assertFalse(manager._initialized)
        mock_data_manager_instance.initialize.assert_called_once()

    def test_jobs_registered(self):
        self.mock_job_manager_instance.register_job.assert_has_calls([
            call(name="download", target=self.app_manager._download_all_cryptos),
            call(name="process", target=self.app_manager._process_all_cryptos)
        ], any_order=True)

    def test_download_all_cryptos_calls_service(self):
        mock_stop_event = MagicMock(spec=threading.Event)
        self.app_manager._download_all_cryptos(mock_stop_event, symbol="BTCUSDT")
        self.mock_download_service_instance.trigger_data_download.assert_called_once_with(stop_event=mock_stop_event, symbol="BTCUSDT")

    def test_process_all_cryptos_calls_service(self):
        mock_stop_event = MagicMock(spec=threading.Event)
        self.app_manager._process_all_cryptos(mock_stop_event, symbol="ETHUSDT")
        self.mock_processing_service_instance.process_downloaded_data.assert_called_once_with(stop_event=mock_stop_event, symbol="ETHUSDT")

if __name__ == '__main__':
    unittest.main()