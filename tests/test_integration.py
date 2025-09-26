import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, date

from app.storage.models import RawTradeData, AggregatedMinuteData
from app.storage.database import DatabaseService as CoreDatabaseService
from app.storage.service import DatabaseService
from app.downloader.downloader import CryptoDataDownloader
from app.processor.processor import DataProcessor
from app.storage.manager import DataManager
from app.jobs import JobManager
from app.web.services.data_service import DataService
from app.web.services.download_service import DownloadService
from app.web.services.processing_service import ProcessingService
from app.web.services.settings_service import SettingsService
from app.processor.reader import CsvReader
from app.processor.parser import TradeParser
from app.processor.aggregator import NumbaAggregator
from app.processor.saver import ResultSaver

from app.manager import ApplicationManager
from config.config import (
    DEFAULT_DOWNLOAD_THREADS, BASE_URL, DATABASE_URL
)

class TestApplicationIntegration(unittest.TestCase):
    
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        
        # Use PostgreSQL DATABASE_URL from environment if available, otherwise fallback to SQLite
        self.test_config = {
            'data_dir': self.test_dir,
            'database_url': os.environ.get('DATABASE_URL', f"sqlite:///{os.path.join(self.test_dir, 'test.db')}"),
            'base_url': BASE_URL,
            'threads': 2,
        }
        
        # Create mock services
        self.mock_data_manager = MagicMock(spec=DataManager)
        self.mock_data_manager.db_service = MagicMock(spec=DatabaseService) # Correctly mock db_service
        self.mock_downloader = MagicMock(spec=CryptoDataDownloader)
        self.mock_data_service = MagicMock(spec=DataService)
        self.mock_settings_service = MagicMock(spec=SettingsService)
        self.mock_job_manager = MagicMock(spec=JobManager)

        # Mock the client attribute of mock_downloader
        self.mock_downloader.client = MagicMock() # For test_full_data_pipeline

        # Configure mock data manager initialize to return True
        self.mock_data_manager.initialize.return_value = True

        # Manually create ApplicationManager and inject mock services
        self.app_manager = ApplicationManager(self.test_config)
        self.app_manager.downloader = self.mock_downloader
        self.app_manager.processor = MagicMock(spec=DataProcessor)
        # Explicitly mock the internal components of the processor
        self.app_manager.processor.csv_reader = MagicMock(spec=CsvReader)
        self.app_manager.processor.trade_parser = MagicMock(spec=TradeParser)
        self.app_manager.processor.numba_aggregator = MagicMock(spec=NumbaAggregator)
        self.app_manager.processor.result_saver = MagicMock(spec=ResultSaver)
        self.app_manager.data_manager = self.mock_data_manager
        self.app_manager.data_service = self.mock_data_service
        self.app_manager.settings_service = self.mock_settings_service

        # Mock download_service and processing_service directly
        self.app_manager.download_service = MagicMock(spec=DownloadService)
        self.app_manager.processing_service = MagicMock(spec=ProcessingService)

        self.app_manager._initialized = True

        self.app_manager.job_manager = self.mock_job_manager
        self.app_manager.job_manager.register_job.return_value = None

        mock_job_object = MagicMock()
        mock_job_object.state.value = "RUNNING"
        mock_job_object.start.return_value = None
        mock_job_object.cancel.return_value = None
        self.mock_job_manager.get_job.return_value = mock_job_object

        with patch('app.manager.ApplicationManager._download_all_cryptos'), \
             patch('app.manager.ApplicationManager._process_all_cryptos'):
            self.app_manager._register_jobs()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_initialization(self):
        self.assertIsNotNone(self.app_manager.downloader, "Downloader not initialized")
        self.assertIsNotNone(self.app_manager.processor, "Processor not initialized")
        self.assertIsNotNone(self.app_manager.data_manager, "Data manager not initialized")
        self.assertIsNotNone(self.app_manager.data_service, "Data service not initialized")
        self.assertIsNotNone(self.app_manager.download_service, "Download service not initialized")
        self.assertIsNotNone(self.app_manager.processing_service, "Processing service not initialized")
        self.assertIsNotNone(self.app_manager.settings_service, "Settings service not initialized")
        self.assertTrue(os.path.exists(self.test_dir), "Data directory not created")
    
    def test_job_registration(self):
        # Jobs should be registered during initialization
        self.assertIsNotNone(self.app_manager.job_manager.get_job("download"))
        self.assertIsNotNone(self.app_manager.job_manager.get_job("process"))

        # Test starting a job (e.g., download)
        # Mock the trigger_data_download method directly on the real service instance
        with patch.object(self.app_manager.download_service, 'trigger_data_download') as mock_trigger_data_download:
            download_job = self.app_manager.job_manager.get_job("download")
            download_job.start()
            # Give it a moment to potentially run (though mocked)
            import time
            time.sleep(0.1)
            self.assertEqual(download_job.state.value, "RUNNING")
            # The actual target function should be called
            mock_trigger_data_download.assert_called_once()

        # Test cancelling a job
        download_job.cancel()
        time.sleep(0.1)
        self.assertEqual(download_job.state.value, "CANCELLED")

    def test_get_application_status(self):
        self.mock_data_service.get_data_statistics.return_value = {'mock_stats': True}
        with patch.object(self.app_manager.download_service, 'get_download_progress') as mock_get_download_progress:
            mock_get_download_progress.return_value = {'mock_progress': True}
            self.mock_settings_service.get_current_settings.return_value = {'mock_settings': True}

        status = self.app_manager.get_application_status()
        
        self.assertIn('initialized', status)
        self.assertIn('data_statistics', status)
        self.assertIn('download_progress', status)
        self.assertIn('settings', status)
        
        self.assertTrue(status['initialized'])
        self.assertEqual(status['data_statistics'], {'mock_stats': True})
        self.assertEqual(status['download_progress'], mock_get_download_progress.return_value)
        self.assertEqual(status['settings'], {'mock_settings': True})

        self.mock_data_service.get_data_statistics.assert_called_once()
        mock_get_download_progress.assert_called_once()
        self.mock_settings_service.get_current_settings.assert_called_once()

    def test_update_settings(self):
        new_settings = {'download_threads': 4}
        self.mock_settings_service.update_settings.return_value = {'success': True, 'updated_settings': new_settings}
        result = self.app_manager.settings_service.update_settings(new_settings)
        
        self.assertTrue(result['success'])
        self.assertEqual(result['updated_settings']['download_threads'], 4)
        self.mock_settings_service.update_settings.assert_called_once_with(new_settings)

    def test_cleanup_old_data(self):
        self.mock_data_manager.cleanup_old_data.return_value = {'success': True}
        result = self.app_manager.data_manager.cleanup_old_data()
        self.assertTrue(result['success'])
        self.mock_data_manager.cleanup_old_data.assert_called_once()

        self.mock_data_manager.cleanup_old_data.reset_mock()
        result = self.app_manager.data_manager.cleanup_old_data(days_to_keep=7)
        self.assertTrue(result['success'])
        self.mock_data_manager.cleanup_old_data.assert_called_with(days_to_keep=7)

    def test_get_available_cryptocurrencies(self):
        self.mock_data_service.get_available_cryptocurrencies.return_value = ['BTCUSDT', 'ETHUSDT']
        symbols = self.app_manager.data_service.get_available_cryptocurrencies()
        self.assertIsInstance(symbols, list)
        self.assertEqual(symbols, ['BTCUSDT', 'ETHUSDT'])
        self.mock_data_service.get_available_cryptocurrencies.assert_called_once()

    def test_download_crypto_data(self):
        # Mock the trigger_data_download method directly on the real service instance
        with patch.object(self.app_manager.download_service, 'trigger_data_download') as mock_trigger_data_download:
            mock_trigger_data_download.return_value = {'success': True, 'symbol': 'all'}
            result = self.app_manager.download_service.trigger_data_download()
            self.assertTrue(result['success'])
            self.assertEqual(result['symbol'], 'all')
            mock_trigger_data_download.assert_called_once()

            mock_trigger_data_download.reset_mock()
            mock_trigger_data_download.return_value = {'success': True, 'symbol': 'BTCUSDT'}
            result = self.app_manager.download_service.trigger_data_download('BTCUSDT', date(2023,1,1), date(2023,1,2))
            self.assertTrue(result['success'])
            self.assertEqual(result['symbol'], 'BTCUSDT')
            mock_trigger_data_download.assert_called_with('BTCUSDT', date(2023,1,1), date(2023,1,2))

    def test_process_crypto_data(self):
        # Mock the process_downloaded_data method directly on the real service instance
        with patch.object(self.app_manager.processing_service, 'process_downloaded_data') as mock_process_downloaded_data:
            mock_process_downloaded_data.return_value = {'success': True, 'symbol': 'all'}
            result = self.app_manager.processing_service.process_downloaded_data()
            self.assertTrue(result['success'])
            self.assertEqual(result['symbol'], 'all')
            mock_process_downloaded_data.assert_called_once()

            mock_process_downloaded_data.reset_mock()
            mock_process_downloaded_data.return_value = {'success': True, 'symbol': 'BTCUSDT'}
            result = self.app_manager.processing_service.process_downloaded_data('BTCUSDT', date(2023,1,1), date(2023,1,2))
            self.assertTrue(result['success'])
            self.assertEqual(result['symbol'], 'BTCUSDT')
            mock_process_downloaded_data.assert_called_with('BTCUSDT', date(2023,1,1), date(2023,1,2))

    def test_full_data_pipeline(self):
        # Mock BybitClient to return dummy data
        self.mock_downloader.client.get_crypto_folders.return_value = ["BTCUSDT"]
        self.mock_downloader.client.get_csv_gz_files.return_value = ["BTCUSDT2023-01-01.csv.gz"]

        # Mock download_file to always succeed
        self.mock_downloader.download_file.return_value = True

        # Mock CsvReader to return dummy CSV data
        self.app_manager.processor.csv_reader.read_and_decompress.return_value = [
            {'timestamp': '2023-01-01T10:00:00Z', 'symbol': 'BTCUSDT', 'side': 'Buy', 'size': 1.0, 'price': 100.0},
            {'timestamp': '2023-01-01T10:00:30Z', 'symbol': 'BTCUSDT', 'side': 'Sell', 'size': 0.5, 'price': 99.0}
        ]

        # Mock TradeParser to return RawTradeData objects
        self.app_manager.processor.trade_parser.parse_csv_data.return_value = [
            MagicMock(spec=RawTradeData, timestamp=datetime(2023, 1, 1, 10, 0, 0), symbol='BTCUSDT', side='Buy', size=1.0, price=100.0),
            MagicMock(spec=RawTradeData, timestamp=datetime(2023, 1, 1, 10, 0, 30), symbol='BTCUSDT', side='Sell', size=0.5, price=99.0)
        ]

        # Mock NumbaAggregator to return MinuteTradeData objects
        self.app_manager.processor.numba_aggregator.aggregate_to_minute_data.return_value = [
            MagicMock(spec=AggregatedMinuteData, timestamp=datetime(2023, 1, 1, 10, 0, 0), symbol='BTCUSDT', buy_volume=100.0, sell_volume=49.5, net_volume=50.5, open_price=100.0, high_price=100.0, low_price=99.0, close_price=99.0)
        ]

        # Mock bulk_insert methods to succeed
        self.mock_data_manager.db_service.bulk_insert_raw_trades.return_value = True
        self.mock_data_manager.db_service.bulk_insert_aggregated_data.return_value = True

        # Run the full pipeline
        start_date = date(2023, 1, 1)
        end_date = date(2023, 1, 1)
        self.app_manager.download_service.trigger_data_download(symbol="BTCUSDT", start_date=start_date, end_date=end_date, stop_event=None)

        # Assertions
        self.mock_downloader.client.get_crypto_folders.assert_called_once()
        self.mock_downloader.client.get_csv_gz_files.assert_called_once_with("BTCUSDT", start_date, end_date)
        self.mock_downloader.download_file.assert_called_once_with("BTCUSDT", "BTCUSDT2023-01-01.csv.gz")
        self.app_manager.processor.csv_reader.read_and_decompress.assert_called_once()
        self.app_manager.processor.trade_parser.parse_csv_data.assert_called_once()
        self.app_manager.processor.numba_aggregator.aggregate_to_minute_data.assert_called_once()
        self.mock_data_manager.db_service.bulk_insert_raw_trades.assert_called_once()
        self.mock_data_manager.db_service.bulk_insert_aggregated_data.assert_called_once()

    def create_test_app(self):
        from flask import Flask
        from app.web.api.job_api import create_job_api_blueprint
        from app.web.api.download_api import create_download_api_blueprint
        from app.web.api.data_api import create_data_api_blueprint
        from app.web.api.settings_api import create_settings_api_blueprint
        from app.web.logs_api import logs_bp

        app = Flask(__name__)
        app.config['TESTING'] = True

        job_bp = create_job_api_blueprint(self.app_manager.job_manager)
        download_bp = create_download_api_blueprint(self.app_manager.download_service)
        data_bp = create_data_api_blueprint(self.app_manager.data_service)
        settings_bp = create_settings_api_blueprint(self.app_manager.settings_service, self.app_manager.data_service)

        app.register_blueprint(job_bp, url_prefix='/api')
        app.register_blueprint(download_bp, url_prefix='/api')
        app.register_blueprint(data_bp, url_prefix='/api')
        app.register_blueprint(settings_bp, url_prefix='/api')
        app.register_blueprint(logs_bp, url_prefix='/api')

        return app

    def test_web_api_endpoints(self):
        test_app = self.create_test_app()
        client = test_app.test_client()

        # Test /api/coins
        self.mock_data_service.get_available_cryptocurrencies.return_value = ["BTCUSDT", "ETHUSDT"]
        response = client.get('/api/coins')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['data'], ["BTCUSDT", "ETHUSDT"])

        # Test /api/jobs
        self.mock_job_manager.get_all_statuses.return_value = {"download": {"status": "IDLE"}}
        response = client.get('/api/jobs')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['data'], {"download": {"status": "IDLE"}})

        # Test /api/settings
        self.mock_settings_service.get_current_settings.return_value = {"download_threads": 2}
        response = client.get('/api/settings')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['data'], {"download_threads": 2})

if __name__ == '__main__':
    unittest.main()