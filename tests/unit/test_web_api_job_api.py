import unittest
from unittest.mock import patch, MagicMock
import json

from flask import Flask
from app.web.api.job_api import create_job_api_blueprint
from app.jobs import JobManager
from app.jobs import JobManager, JobState

class TestJobApi(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.mock_job_manager = MagicMock(spec=JobManager)
        self.app.register_blueprint(create_job_api_blueprint(self.mock_job_manager))
        self.client = self.app.test_client()

    def test_get_all_job_statuses_success(self):
        self.mock_job_manager.get_all_statuses.return_value = {
            'download': {'status': JobState.RUNNING.value},
            'process': {'status': JobState.IDLE.value}
        }

        response = self.client.get('/jobs')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertIn('download', data['data'])
        self.mock_job_manager.get_all_statuses.assert_called_once()

    def test_get_all_job_statuses_manager_not_initialized(self):
        # Simulate job_manager not being set (e.g., if create_job_api_blueprint wasn't called)
        with patch('app.web.api.job_api.job_manager', None):
            response = self.client.get('/jobs')
            data = json.loads(response.data)

            self.assertEqual(response.status_code, 500)
            self.assertEqual(data['status'], 'error')
            self.assertIn('JobManager not initialized', data['message'])

    def test_start_job_success(self):
        mock_job = MagicMock()
        self.mock_job_manager.get_job.return_value = mock_job

        response = self.client.post('/job/download/start')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertIn('Job download started.', data['message'])
        self.mock_job_manager.get_job.assert_called_once_with('download')
        mock_job.start.assert_called_once()

    def test_start_job_not_found(self):
        self.mock_job_manager.get_job.return_value = None

        response = self.client.post('/job/nonexistent/start')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Job nonexistent not found', data['message'])

    def test_cancel_job_success(self):
        mock_job = MagicMock()
        self.mock_job_manager.get_job.return_value = mock_job

        response = self.client.post('/job/download/cancel')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertIn('Job download cancelled.', data['message'])
        self.mock_job_manager.get_job.assert_called_once_with('download')
        mock_job.cancel.assert_called_once()

    def test_cancel_job_not_found(self):
        self.mock_job_manager.get_job.return_value = None

        response = self.client.post('/job/nonexistent/cancel')
        data = json.loads(response.data)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(data['status'], 'error')
        self.assertIn('Job nonexistent not found', data['message'])

if __name__ == '__main__':
    unittest.main()