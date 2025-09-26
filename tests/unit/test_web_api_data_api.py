import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
import json

from flask import Flask
from app.web.api.data_api import create_data_api_blueprint
from app.web.services.data_service import DataService

class TestDataApi(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.mock_data_service = MagicMock(spec=DataService)
        self.app.register_blueprint(create_data_api_blueprint(self.mock_data_service))
        self.client = self.app.test_client()

    def test_get_raw_trade_data_success(self):
        start_time = datetime(2023, 1, 1, 10, 0, 0)
        end_time = datetime(2023, 1, 1, 11, 0, 0)
        mock_trades = [{'timestamp': start_time.isoformat(), 'symbol': 'BTCUSDT', 'price': 100}]
        self.mock_data_service.get_raw_trade_data.return_value = mock_trades

        response = self.client.get(f'/trades?symbol=BTCUSDT&start_time={start_time.isoformat()}&end_time={end_time.isoformat()}&limit=1')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['data'], mock_trades)
        self.mock_data_service.get_raw_trade_data.assert_called_once_with("BTCUSDT", start_time, end_time, 1)

    def test_get_raw_trade_data_missing_params(self):
        response = self.client.get('/trades?symbol=BTCUSDT')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Missing required parameters', data['error']['message'])

    def test_get_raw_trade_data_service_exception(self):
        self.mock_data_service.get_raw_trade_data.side_effect = Exception("Service error")
        start_time = datetime(2023, 1, 1, 10, 0, 0)
        end_time = datetime(2023, 1, 1, 11, 0, 0)

        response = self.client.get(f'/trades?symbol=BTCUSDT&start_time={start_time.isoformat()}&end_time={end_time.isoformat()}')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Failed to retrieve raw trade data', data['error']['message'])

    def test_get_aggregated_data_success(self):
        start_time = datetime(2023, 1, 1, 10, 0, 0)
        end_time = datetime(2023, 1, 1, 11, 0, 0)
        mock_aggregates = [{'timestamp': start_time.isoformat(), 'symbol': 'BTCUSDT', 'buy_volume': 100}]
        self.mock_data_service.get_aggregated_data.return_value = mock_aggregates

        response = self.client.get(f'/aggregates?symbol=BTCUSDT&start_time={start_time.isoformat()}&end_time={end_time.isoformat()}&limit=1')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['data'], mock_aggregates)
        self.mock_data_service.get_aggregated_data.assert_called_once_with("BTCUSDT", start_time, end_time, 1)

    def test_get_available_cryptocurrencies_success(self):
        self.mock_data_service.get_available_cryptocurrencies.return_value = ["BTCUSDT", "ETHUSDT"]

        response = self.client.get('/coins')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data'], ["BTCUSDT", "ETHUSDT"])
        self.mock_data_service.get_available_cryptocurrencies.assert_called_once()

if __name__ == '__main__':
    unittest.main()