import unittest
from unittest.mock import patch, MagicMock
import json

from flask import Flask
from app.web.api.settings_api import create_settings_api_blueprint
from app.web.services.settings_service import SettingsService
from app.web.services.data_service import DataService

class TestSettingsApi(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.mock_settings_service = MagicMock(spec=SettingsService)
        self.mock_data_service = MagicMock(spec=DataService)
        self.app.register_blueprint(create_settings_api_blueprint(self.mock_settings_service, self.mock_data_service))
        self.client = self.app.test_client()

    def test_get_application_statistics_success(self):
        self.mock_data_service.get_data_statistics.return_value = {'raw_count': 100}

        response = self.client.get('/statistics')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data'], {'raw_count': 100})
        self.mock_data_service.get_data_statistics.assert_called_once()

    def test_get_application_statistics_service_exception(self):
        self.mock_data_service.get_data_statistics.side_effect = Exception("Service error")

        response = self.client.get('/statistics')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to retrieve application statistics', data['error']['message'])

    def test_get_application_settings_success(self):
        self.mock_settings_service.get_current_settings.return_value = {'download_threads': 4}

        response = self.client.get('/settings')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data'], {'download_threads': 4})
        self.mock_settings_service.get_current_settings.assert_called_once()

    def test_get_application_settings_service_exception(self):
        self.mock_settings_service.get_current_settings.side_effect = Exception("Service error")

        response = self.client.get('/settings')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to retrieve application settings', data['error']['message'])

    def test_update_application_settings_success(self):
        self.mock_settings_service.update_settings.return_value = {'success': True, 'updated_settings': {'download_threads': 5}}
        payload = {'download_threads': 5}

        response = self.client.post('/settings', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['updated_settings']['download_threads'], 5)
        self.mock_settings_service.update_settings.assert_called_once_with(payload)

    def test_update_application_settings_service_failure(self):
        self.mock_settings_service.update_settings.return_value = {'success': False, 'message': 'Invalid setting'}
        payload = {'download_threads': -1}

        response = self.client.post('/settings', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Invalid setting', data['data']['message'])

    def test_update_application_settings_invalid_json(self):
        response = self.client.post('/settings', data="not json")
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Request body must be a JSON object', data['error']['message'])

    def test_update_application_settings_service_exception(self):
        self.mock_settings_service.update_settings.side_effect = Exception("Service error")
        payload = {'download_threads': 5}

        response = self.client.post('/settings', json=payload)
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to update application settings', data['error']['message'])

if __name__ == '__main__':
    unittest.main()