import unittest
import time
from unittest.mock import patch, MagicMock
from flask import Flask

from app.jobs import Job, JobState, JobManager
from app.manager import ApplicationManager
from app.web.main import create_app
from app.web.api.job_api import create_job_api_blueprint

def dummy_target(stop_event, duration=0.1):
    start_time = time.time()
    while time.time() - start_time < duration:
        if stop_event.is_set():
            return
        time.sleep(0.01)

class TestJobManager(unittest.TestCase):

    def test_job_state_transitions(self):
        job = Job(name="test_job", target=dummy_target)
        self.assertEqual(job.state, JobState.IDLE)

        job.start()
        self.assertEqual(job.state, JobState.RUNNING)
        time.sleep(0.05)
        self.assertTrue(job.thread.is_alive())

        time.sleep(0.1)
        self.assertEqual(job.state, JobState.FINISHED)
        self.assertFalse(job.thread.is_alive())

    def test_job_cancellation(self):
        job = Job(name="cancel_job", target=dummy_target, duration=1)
        job.start()
        self.assertEqual(job.state, JobState.RUNNING)

        job.cancel()
        self.assertEqual(job.state, JobState.CANCELLED)
        time.sleep(0.05)
        self.assertFalse(job.thread.is_alive())

    def test_job_manager_registration(self):
        manager = JobManager()
        manager.register_job("job1", dummy_target)
        manager.register_job("job2", dummy_target)

        self.assertIn("job1", manager.jobs)
        self.assertIn("job2", manager.jobs)
        self.assertIsNotNone(manager.get_job("job1"))
        self.assertIsNone(manager.get_job("job3"))

class TestJobAPI(unittest.TestCase):

    def setUp(self):
        self.app_manager = ApplicationManager()
        self.app_manager.initialize = MagicMock(return_value=True)
        self.app_manager.initialize()
        
        # Manually register jobs for testing, as _register_jobs is now in ApplicationManager
        self.app_manager.job_manager.register_job(name="download", target=dummy_target)
        self.app_manager.job_manager.register_job(name="process", target=dummy_target)

        app = Flask(__name__)
        app.config['TESTING'] = True
        job_bp = create_job_api_blueprint(self.app_manager.job_manager)
        app.register_blueprint(job_bp, url_prefix='/api')
        self.client = app.test_client()

    def test_get_all_jobs_status_api(self):
        response = self.client.get('/api/jobs')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()['data']
        self.assertIn('download', data)
        self.assertIn('process', data)
        self.assertEqual(data['download']['state'], 'IDLE')

    def test_start_job_api(self):
        response = self.client.post('/api/job/download/start')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'], 'Job download started.')

        response = self.client.get('/api/jobs')
        data = response.get_json()['data']
        self.assertEqual(data['download']['state'], 'RUNNING')
        self.assertTrue(data['download']['is_alive'])

    def test_cancel_job_api(self):
        self.client.post('/api/job/download/start')
        
        response = self.client.post('/api/job/download/cancel')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'], 'Job download cancelled.')

        response = self.client.get('/api/jobs')
        data = response.get_json()['data']
        self.assertEqual(data['download']['state'], 'CANCELLED')