import unittest
import os
import json
import tempfile
import shutil
import datetime
from unittest.mock import patch

from app.downloader.progress import ProgressManager

class TestProgressManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.progress_file = os.path.join(self.test_dir, "test_progress.json")
        self.manager = ProgressManager(self.progress_file)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_initial_progress_empty_file(self):
        self.assertIsNotNone(self.manager.current_progress)
        self.assertEqual(self.manager.current_progress, {
            'start_time': None,
            'end_time': None,
            'crypto_folders': [],
            'start_date': None,
            'end_date': None,
            'completed_files': [],
            'failed_files': [],
            'in_progress_files': []
        })

    def test_load_progress_existing_file(self):
        # Create a dummy progress file
        dummy_progress = {
            'start_time': "2023-01-01T10:00:00",
            'completed_files': ["BTCUSDT/file1.csv.gz"]
        }
        with open(self.progress_file, 'w') as f:
            json.dump(dummy_progress, f)

        manager = ProgressManager(self.progress_file)
        self.assertEqual(manager.current_progress['completed_files'], ["BTCUSDT/file1.csv.gz"])

    @patch('app.downloader.progress.datetime')
    def test_save_progress(self, mock_datetime_module):
        mock_datetime_module.datetime.now.return_value = datetime.datetime(2023, 1, 1, 10, 0, 0)

        self.manager.mark_file_completed("BTCUSDT", "file1.csv.gz")
        with open(self.progress_file, 'r') as f:
            progress = json.load(f)
            self.assertIn("BTCUSDT/file1.csv.gz", progress['completed_files'])
            self.assertIsNotNone(progress['start_time'])
            self.assertIsNotNone(progress['end_time'])

    def test_mark_file_completed(self):
        self.manager.mark_file_in_progress("BTCUSDT", "file1.csv.gz")
        self.manager.mark_file_completed("BTCUSDT", "file1.csv.gz")
        self.assertTrue(self.manager.is_file_completed("BTCUSDT", "file1.csv.gz"))
        self.assertFalse(self.manager.is_file_in_progress("BTCUSDT", "file1.csv.gz"))
        self.assertNotIn("BTCUSDT/file1.csv.gz", self.manager.current_progress['in_progress_files'])

    def test_mark_file_failed(self):
        self.manager.mark_file_in_progress("BTCUSDT", "file2.csv.gz")
        self.manager.mark_file_failed("BTCUSDT", "file2.csv.gz")
        self.assertIn("BTCUSDT/file2.csv.gz", self.manager.current_progress['failed_files'])
        self.assertFalse(self.manager.is_file_in_progress("BTCUSDT", "file2.csv.gz"))

    def test_mark_file_in_progress(self):
        self.manager.mark_file_in_progress("BTCUSDT", "file3.csv.gz")
        self.assertTrue(self.manager.is_file_in_progress("BTCUSDT", "file3.csv.gz"))

    def test_is_file_completed(self):
        self.manager.mark_file_completed("BTCUSDT", "file4.csv.gz")
        self.assertTrue(self.manager.is_file_completed("BTCUSDT", "file4.csv.gz"))
        self.assertFalse(self.manager.is_file_completed("BTCUSDT", "nonexistent.csv.gz"))

    def test_is_file_in_progress(self):
        self.manager.mark_file_in_progress("BTCUSDT", "file5.csv.gz")
        self.assertTrue(self.manager.is_file_in_progress("BTCUSDT", "file5.csv.gz"))
        self.assertFalse(self.manager.is_file_in_progress("BTCUSDT", "nonexistent.csv.gz"))

    @patch('app.downloader.progress.datetime')
    def test_reset_progress(self, mock_datetime):
        mock_datetime.now.return_value = datetime.datetime(2023, 1, 1, 10, 0, 0)
        mock_datetime.side_effect = lambda *args, **kw: datetime.datetime(*args, **kw)

        self.manager.mark_file_completed("BTCUSDT", "file1.csv.gz")
        self.manager.reset_progress(crypto_folders=["ETHUSDT"], start_date=datetime.date(2023,1,1), end_date=datetime.date(2023,1,2))

        self.assertEqual(self.manager.current_progress['completed_files'], [])
        self.assertEqual(self.manager.current_progress['crypto_folders'], ["ETHUSDT"])
        self.assertEqual(self.manager.current_progress['start_date'], "2023-01-01")
        self.assertEqual(self.manager.current_progress['end_date'], "2023-01-02")

    def test_should_reset_progress_folders_changed(self):
        self.manager.current_progress['crypto_folders'] = ["BTCUSDT"]
        self.assertTrue(self.manager.should_reset_progress(["ETHUSDT"], None, None))

    def test_should_reset_progress_dates_changed(self):
        self.manager.current_progress['start_date'] = "2023-01-01"
        self.manager.current_progress['end_date'] = "2023-01-02"
        self.assertTrue(self.manager.should_reset_progress(["BTCUSDT"], datetime.date(2023,1,3), datetime.date(2023,1,4)))

    def test_should_reset_progress_no_change(self):
        self.manager.current_progress['crypto_folders'] = ["BTCUSDT"]
        self.manager.current_progress['start_date'] = "2023-01-01"
        self.manager.current_progress['end_date'] = "2023-01-02"
        self.assertFalse(self.manager.should_reset_progress(["BTCUSDT"], datetime.date(2023,1,1), datetime.date(2023,1,2)))

if __name__ == '__main__':
    unittest.main()