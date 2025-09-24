"""
Integration tests for the cryptocurrency data processing application.

These tests verify that all components of the application work together correctly.
"""

import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

from app.manager import ApplicationManager
from config.config import (
    DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL, 
    DATABASE_URL, LOG_LEVEL, LOG_FORMAT
)


class TestApplicationIntegration(unittest.TestCase):
    """
    Integration tests for the cryptocurrency data processing application.
    """
    
    def setUp(self):
        """
        Set up test fixtures before each test method.
        """
        # Create a temporary directory for test data
        self.test_dir = tempfile.mkdtemp()
        
        # Create a temporary database file
        self.test_db = os.path.join(self.test_dir, "test.db")
        
        # Create test configuration
        self.test_config = {
            'data_dir': self.test_dir,
            'database_url': f"sqlite:///{self.test_db}",
            'base_url': BASE_URL,
            'threads': 2,  # Use fewer threads for testing
            'scheduler_interval': 60,  # Shorter interval for testing
            'download_time': "00:00",  # Midnight
            'process_time': "00:01"  # 1 minute after midnight
        }
        
        # Create application manager
        self.app_manager = ApplicationManager(self.test_config)
        
        # Initialize the application
        self.assertTrue(self.app_manager.initialize(), "Failed to initialize application manager")
    
    def tearDown(self):
        """
        Clean up after each test method.
        """
        # Stop the application manager if it's running
        if self.app_manager._running:
            self.app_manager.stop()
        
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_initialization(self):
        """
        Test that the application manager initializes correctly.
        """
        # Verify all components are initialized
        self.assertIsNotNone(self.app_manager.downloader, "Downloader not initialized")
        self.assertIsNotNone(self.app_manager.processor, "Processor not initialized")
        self.assertIsNotNone(self.app_manager.data_manager, "Data manager not initialized")
        self.assertIsNotNone(self.app_manager.web_service, "Web service not initialized")
        
        # Verify data directory exists
        self.assertTrue(os.path.exists(self.test_dir), "Data directory not created")
    
    def test_start_stop(self):
        """
        Test that the application manager can be started and stopped correctly.
        """
        # Start the application manager
        self.assertTrue(self.app_manager.start(), "Failed to start application manager")
        self.assertTrue(self.app_manager._running, "Application manager not running after start")
        
        # Stop the application manager
        self.app_manager.stop()
        self.assertFalse(self.app_manager._running, "Application manager still running after stop")
    
    def test_get_application_status(self):
        """
        Test that the application status can be retrieved correctly.
        """
        # Get application status
        status = self.app_manager.get_application_status()
        
        # Verify status contains expected keys
        self.assertIn('initialized', status, "Status missing 'initialized' key")
        self.assertIn('running', status, "Status missing 'running' key")
        self.assertIn('data_statistics', status, "Status missing 'data_statistics' key")
        self.assertIn('download_progress', status, "Status missing 'download_progress' key")
        self.assertIn('settings', status, "Status missing 'settings' key")
        self.assertIn('scheduler', status, "Status missing 'scheduler' key")
        
        # Verify status values
        self.assertTrue(status['initialized'], "Application not marked as initialized")
        self.assertFalse(status['running'], "Application marked as running before start")
        self.assertIsInstance(status['data_statistics'], dict, "Data statistics not a dictionary")
        self.assertIsInstance(status['download_progress'], dict, "Download progress not a dictionary")
        self.assertIsInstance(status['settings'], dict, "Settings not a dictionary")
        self.assertIsInstance(status['scheduler'], dict, "Scheduler settings not a dictionary")
    
    def test_update_settings(self):
        """
        Test that application settings can be updated correctly.
        """
        # Test updating scheduler settings
        new_settings = {
            'scheduler_interval': 120,
            'download_time': "01:00",
            'process_time': "02:00",
            'download_threads': 4
        }
        
        result = self.app_manager.update_settings(new_settings)
        
        # Verify result
        self.assertTrue(result['success'], "Settings update failed")
        self.assertIn('updated_settings', result, "Result missing 'updated_settings' key")
        
        # Verify settings were updated
        self.assertEqual(self.app_manager._scheduler_interval, 120, "Scheduler interval not updated")
        self.assertEqual(self.app_manager._download_scheduler_time, "01:00", "Download time not updated")
        self.assertEqual(self.app_manager._process_scheduler_time, "02:00", "Process time not updated")
        self.assertEqual(self.app_manager.downloader.max_threads, 4, "Download threads not updated")
    
    def test_cleanup_old_data(self):
        """
        Test that old data can be cleaned up correctly.
        """
        # Test cleanup with default days
        result = self.app_manager.cleanup_old_data()
        
        # Verify result
        self.assertTrue(result['success'], "Data cleanup failed")
        self.assertIn('days_to_keep', result, "Result missing 'days_to_keep' key")
        self.assertEqual(result['days_to_keep'], 30, "Default days to keep not used")
        
        # Test cleanup with custom days
        result = self.app_manager.cleanup_old_data(7)
        
        # Verify result
        self.assertTrue(result['success'], "Data cleanup with custom days failed")
        self.assertEqual(result['days_to_keep'], 7, "Custom days to keep not used")
    
    def test_get_available_cryptocurrencies(self):
        """
        Test that available cryptocurrencies can be retrieved correctly.
        """
        # Get available cryptocurrencies
        symbols = self.app_manager.get_available_cryptocurrencies()
        
        # Verify result is a list
        self.assertIsInstance(symbols, list, "Available cryptocurrencies not a list")
    
    @patch('app.downloader.downloader.CryptoDataDownloader.get_crypto_folders')
    @patch('app.downloader.downloader.CryptoDataDownloader.get_csv_gz_files')
    @patch('app.downloader.downloader.CryptoDataDownloader.download_file')
    def test_download_crypto_data(self, mock_download_file, mock_get_csv_gz_files, mock_get_crypto_folders):
        """
        Test that cryptocurrency data can be downloaded correctly.
        """
        # Mock the downloader methods
        mock_get_crypto_folders.return_value = ['BTCUSD', 'ETHUSD']
        mock_get_csv_gz_files.return_value = ['2023-01-01.csv.gz', '2023-01-02.csv.gz']
        mock_download_file.return_value = True
        
        # Test downloading all cryptocurrencies
        result = self.app_manager.download_crypto_data()
        
        # Verify result
        self.assertTrue(result['success'], "Download all cryptocurrencies failed")
        self.assertEqual(result['symbol'], 'all', "Symbol not set to 'all'")
        
        # Test downloading a specific cryptocurrency
        result = self.app_manager.download_crypto_data('BTCUSD')
        
        # Verify result
        self.assertTrue(result['success'], "Download specific cryptocurrency failed")
        self.assertEqual(result['symbol'], 'BTCUSD', "Symbol not set correctly")
    
    @patch('os.listdir')
    @patch('os.path.isdir')
    @patch('app.processor.processor.DataProcessor.process_files_for_crypto')
    def test_process_crypto_data(self, mock_process_files, mock_isdir, mock_listdir):
        """
        Test that cryptocurrency data can be processed correctly.
        """
        # Mock the file system methods
        mock_listdir.return_value = ['BTCUSD', 'ETHUSD']
        mock_isdir.return_value = True
        
        # Mock the processing result
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.files_processed = 2
        mock_result.records_processed = 1000
        mock_result.errors = []
        mock_result.processing_time = 5.0
        mock_process_files.return_value = mock_result
        
        # Test processing all cryptocurrencies
        result = self.app_manager.process_crypto_data()
        
        # Verify result
        self.assertTrue(result['success'], "Process all cryptocurrencies failed")
        self.assertEqual(result['symbol'], 'all', "Symbol not set to 'all'")
        self.assertEqual(result['files_processed'], 4, "Files processed count incorrect")
        self.assertEqual(result['records_processed'], 2000, "Records processed count incorrect")
        
        # Test processing a specific cryptocurrency
        result = self.app_manager.process_crypto_data('BTCUSD')
        
        # Verify result
        self.assertTrue(result['success'], "Process specific cryptocurrency failed")
        self.assertEqual(result['symbol'], 'BTCUSD', "Symbol not set correctly")
        self.assertEqual(result['files_processed'], 2, "Files processed count incorrect")
        self.assertEqual(result['records_processed'], 1000, "Records processed count incorrect")
    
    @patch('app.manager.ApplicationManager._download_all_cryptos')
    @patch('app.manager.ApplicationManager._process_all_cryptos')
    def test_scheduler(self, mock_process_all, mock_download_all):
        """
        Test that the scheduler works correctly.
        """
        # Start the application manager
        self.assertTrue(self.app_manager.start(), "Failed to start application manager")
        
        # Mock the current time to trigger download
        with patch('app.manager.datetime') as mock_datetime:
            # Create a mock datetime that returns our desired time
            now = datetime.now()
            mock_now = MagicMock()
            mock_now.strftime.return_value = self.app_manager._download_scheduler_time
            mock_datetime.now.return_value = mock_now
            
            # Wait a short time for the scheduler to check
            import time
            time.sleep(0.5)
            
            # Verify download was triggered
            mock_download_all.assert_called_once()
        
        # Mock the current time to trigger processing
        with patch('app.manager.datetime') as mock_datetime:
            # Create a mock datetime that returns our desired time
            now = datetime.now()
            mock_now = MagicMock()
            mock_now.strftime.return_value = self.app_manager._process_scheduler_time
            mock_datetime.now.return_value = mock_now
            
            # Wait a short time for the scheduler to check
            import time
            time.sleep(0.5)
            
            # Verify processing was triggered
            mock_process_all.assert_called_once()
        
        # Stop the application manager
        self.app_manager.stop()


if __name__ == '__main__':
    unittest.main()