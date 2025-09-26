import unittest
from unittest.mock import MagicMock, patch
import datetime

from app.cli.runner import CliRunner
from app.manager import ApplicationManager

class TestCliRunner(unittest.TestCase):

    def setUp(self):
        self.mock_app_manager = MagicMock(spec=ApplicationManager)
        # Explicitly mock the service attributes that ApplicationManager would have
        self.mock_app_manager.download_service = MagicMock()
        self.mock_app_manager.processing_service = MagicMock()
        self.mock_app_manager.settings_service = MagicMock()
        self.runner = CliRunner(self.mock_app_manager)

    def test_run_downloader(self):
        self.mock_app_manager.download_service.trigger_data_download.return_value = {'success': True}
        result = self.runner.run_downloader("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))
        self.assertTrue(result)
        self.mock_app_manager.download_service.trigger_data_download.assert_called_once_with("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))

    def test_run_processor(self):
        self.mock_app_manager.processing_service.process_downloaded_data.return_value = True
        result = self.runner.run_processor("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))
        self.assertTrue(result)
        self.mock_app_manager.processing_service.process_downloaded_data.assert_called_once_with("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))

    def test_run_storage(self):
        self.mock_app_manager.settings_service.update_settings.return_value = {'success': True}
        result = self.runner.run_storage("BTCUSDT")
        self.assertTrue(result)
        self.mock_app_manager.settings_service.update_settings.assert_called_once_with({'data_retention_days': 30})

    @patch('app.cli.runner.create_web_app')
    def test_run_web_ui(self, mock_create_web_app):
        mock_app = MagicMock()
        mock_create_web_app.return_value = mock_app
        self.runner.run_web_ui("127.0.0.1", 8080)
        mock_create_web_app.assert_called_once_with(self.mock_app_manager)
        mock_app.run.assert_called_once_with(host="127.0.0.1", port=8080, debug=True)

    def test_run_full_pipeline_success(self):
        self.mock_app_manager.download_service.trigger_data_download.return_value = {'success': True}
        self.mock_app_manager.processing_service.process_downloaded_data.return_value = True
        self.mock_app_manager.settings_service.update_settings.return_value = {'success': True}

        result = self.runner.run_full_pipeline("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))
        self.assertTrue(result)
        self.mock_app_manager.download_service.trigger_data_download.assert_called_once()
        self.mock_app_manager.processing_service.process_downloaded_data.assert_called_once()
        self.mock_app_manager.settings_service.update_settings.assert_called_once()

    def test_run_full_pipeline_download_fail(self):
        self.mock_app_manager.download_service.trigger_data_download.return_value = {'success': False}
        result = self.runner.run_full_pipeline("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))
        self.assertFalse(result)
        self.mock_app_manager.download_service.trigger_data_download.assert_called_once()
        self.mock_app_manager.processing_service.process_downloaded_data.assert_not_called()

    def test_run_full_pipeline_process_fail(self):
        self.mock_app_manager.download_service.trigger_data_download.return_value = {'success': True}
        self.mock_app_manager.processing_service.process_downloaded_data.return_value = False
        result = self.runner.run_full_pipeline("BTCUSDT", datetime.date(2023,1,1), datetime.date(2023,1,2))
        self.assertFalse(result)
        self.mock_app_manager.download_service.trigger_data_download.assert_called_once()
        self.mock_app_manager.processing_service.process_downloaded_data.assert_called_once()
        self.mock_app_manager.settings_service.update_settings.assert_not_called()
