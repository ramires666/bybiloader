import unittest
from unittest.mock import patch, MagicMock
from datetime import date
import json

from flask import Flask
from app.web.api.download_api import create_download_api_blueprint
from app.web.services.download_service import DownloadService

class TestDownloadApi(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.mock_download_service = MagicMock(spec=DownloadService)
        self.app.register_blueprint(create_download_api_blueprint(self.mock_download_service))
        self.client = self.app.test_client()

    def test_trigger_data_download_success(self):
        self.mock_download_service.trigger_data_download.return_value = {'success': True, 'symbol': 'BTCUSDT'}
        payload = {
            'symbol': 'BTCUSDT',
            'start_date': '2023-01-01',
            'end_date': '2023-01-02'
        }
        response = self.client.post('/download', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['symbol'], 'BTCUSDT')
        self.mock_download_service.trigger_data_download.assert_called_once_with(
            'BTCUSDT', date(2023, 1, 1), date(2023, 1, 2)
        )

    def test_trigger_data_download_service_failure(self):
        self.mock_download_service.trigger_data_download.return_value = {'success': False, 'message': 'Failed'}
        payload = {
            'symbol': 'BTCUSDT',
            'start_date': '2023-01-01',
            'end_date': '2023-01-02'
        }
        response = self.client.post('/download', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'error')
        self.assertEqual(data['data']['message'], 'Failed')

    def test_trigger_data_download_invalid_date_range(self):
        payload = {
            'symbol': 'BTCUSDT',
            'start_date': '2023-01-02',
            'end_date': '2023-01-01'
        }
        response = self.client.post('/download', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(data['status'], 'error')
        self.assertIn('start_date must be before or equal to end_date', data['error']['message'])

    def test_trigger_data_download_service_exception(self):
        self.mock_download_service.trigger_data_download.side_effect = Exception("Service error")
        payload = {
            'symbol': 'BTCUSDT',
            'start_date': '2023-01-01',
            'end_date': '2023-01-02'
        }
        response = self.client.post('/download', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to trigger data download', data['error']['message'])

    def test_get_download_progress_success(self):
        self.mock_download_service.get_download_progress.return_value = {'completed_files': 5}

        response = self.client.get('/download/progress')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['completed_files'], 5)
        self.mock_download_service.get_download_progress.assert_called_once()

    def test_get_download_progress_service_exception(self):
        self.mock_download_service.get_download_progress.side_effect = Exception("Service error")

        response = self.client.get('/download/progress')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to get download progress', data['error']['message'])

if __name__ == '__main__':
    unittest.main()