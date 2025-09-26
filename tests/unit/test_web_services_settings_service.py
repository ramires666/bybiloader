import unittest
from unittest.mock import patch, MagicMock, call

from app.web.services.settings_service import SettingsService
from app.downloader.downloader import CryptoDataDownloader
from app.storage.service import DatabaseService
from config.config import DEFAULT_DATA_RETENTION_DAYS, DATA_DIR

class TestSettingsService(unittest.TestCase):

    def setUp(self):
        self.mock_downloader = MagicMock(spec=CryptoDataDownloader)
        self.mock_downloader.max_threads = 1 # Default value for testing
        self.mock_db_service = MagicMock(spec=DatabaseService)
        self.service = SettingsService(self.mock_downloader, self.mock_db_service)

    def test_update_settings_download_threads_success(self):
        settings = {'download_threads': 5}
        result = self.service.update_settings(settings)

        self.assertTrue(result['success'])
        self.assertEqual(result['updated_settings']['download_threads'], 5)
        self.assertEqual(self.mock_downloader.max_threads, 5)

    def test_update_settings_download_threads_invalid(self):
        original_threads = self.mock_downloader.max_threads
        settings = {'download_threads': -1}
        result = self.service.update_settings(settings)

        self.assertTrue(result['success']) # Invalid settings are ignored, not failed
        self.assertNotIn('download_threads', result['updated_settings'])
        self.assertEqual(self.mock_downloader.max_threads, original_threads)

    def test_update_settings_data_retention_days_success(self):
        settings = {'data_retention_days': 60}
        self.mock_db_service.delete_old_data.return_value = True
        result = self.service.update_settings(settings)

        self.assertTrue(result['success'])
        self.assertEqual(result['updated_settings']['data_retention_days'], 60)
        self.mock_db_service.delete_old_data.assert_called_once_with(60)

    def test_update_settings_data_retention_days_invalid(self):
        settings = {'data_retention_days': 0}
        result = self.service.update_settings(settings)

        self.assertTrue(result['success'])
        self.assertNotIn('data_retention_days', result['updated_settings'])
        self.mock_db_service.delete_old_data.assert_not_called()

    def test_update_settings_exception(self):
        self.mock_downloader.max_threads = 2 # Set an initial value
        settings = {'download_threads': 'invalid'}
        result = self.service.update_settings(settings)

        self.assertFalse(result['success'])
        self.assertIn('Error updating settings', result['message'])
        self.assertEqual(self.mock_downloader.max_threads, 2) # Should not change

    @patch('app.web.services.settings_service.DEFAULT_DATA_RETENTION_DAYS', 90)
    @patch('app.web.services.settings_service.DATA_DIR', '/mock/data/dir')
    def test_get_current_settings_success(self):
        self.mock_downloader.max_threads = 3
        
        settings = self.service.get_current_settings()

        self.assertEqual(settings['download_threads'], 3)
        self.assertEqual(settings['data_retention_days'], 90)
        self.assertEqual(settings['data_dir'], '/mock/data/dir')

    def test_get_current_settings_exception(self):
        type(self.mock_downloader).max_threads = MagicMock(side_effect=Exception("Getter error"))

        settings = self.service.get_current_settings()

        self.assertEqual(settings, {})

if __name__ == '__main__':
    unittest.main()