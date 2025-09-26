import unittest
import argparse
import datetime
from unittest.mock import patch

from app.cli.parser import ArgParser, parse_date

class TestCliParser(unittest.TestCase):

    def test_parse_date_valid(self):
        self.assertEqual(parse_date("2023-01-01"), datetime.date(2023, 1, 1))

    def test_parse_date_invalid(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_date("2023/01/01")
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_date("invalid-date")

    @patch('argparse.ArgumentParser.parse_args')
    def test_arg_parser_default_dates(self, mock_parse_args):
        mock_args = argparse.Namespace(
            threads=10, data_dir="data", base_url="http://test.com",
            crypto=None, start_date=None, end_date=None, verbose=False,
            download_only=False, process_only=False, storage_only=False,
            web_only=False, full_pipeline=False, host="0.0.0.0", port=5000
        )
        mock_parse_args.return_value = mock_args

        parser = ArgParser()
        args = parser.parse_args()

        today = datetime.date.today()
        expected_start_date = today - datetime.timedelta(days=365)

        self.assertEqual(args.end_date, today)
        self.assertEqual(args.start_date, expected_start_date)

    @patch('argparse.ArgumentParser.parse_args')
    def test_arg_parser_explicit_dates(self, mock_parse_args):
        mock_args = argparse.Namespace(
            threads=10, data_dir="data", base_url="http://test.com",
            crypto=None, start_date=datetime.date(2023, 1, 1), end_date=datetime.date(2023, 1, 31), verbose=False,
            download_only=False, process_only=False, storage_only=False,
            web_only=False, full_pipeline=False, host="0.0.0.0", port=5000
        )
        mock_parse_args.return_value = mock_args

        parser = ArgParser()
        args = parser.parse_args()

        self.assertEqual(args.start_date, datetime.date(2023, 1, 1))
        self.assertEqual(args.end_date, datetime.date(2023, 1, 31))

    @patch('argparse.ArgumentParser.parse_args')
    def test_get_config_from_args(self, mock_parse_args):
        mock_args = argparse.Namespace(
            threads=5, data_dir="/tmp/data", base_url="http://custom.com",
            crypto=None, start_date=None, end_date=None, verbose=False,
            download_only=True, process_only=False, storage_only=False,
            web_only=False, full_pipeline=False, host="0.0.0.0", port=5000
        )
        mock_parse_args.return_value = mock_args

        parser = ArgParser()
        args = parser.parse_args()
        config = parser.get_config_from_args(args)

        self.assertEqual(config['threads'], 5)
        self.assertEqual(config['data_dir'], "/tmp/data")
        self.assertEqual(config['base_url'], "http://custom.com")

    @patch('argparse.ArgumentParser.parse_args')
    def test_mode_selection(self, mock_parse_args):
        # Test download-only
        mock_args_dl = argparse.Namespace(download_only=True, process_only=False, web_only=False, full_pipeline=False, storage_only=False, start_date=None, end_date=None, crypto=None, threads=10, data_dir="data", base_url="url", verbose=False, host="0.0.0.0", port=5000)
        mock_parse_args.return_value = mock_args_dl
        parser = ArgParser()
        args = parser.parse_args()
        self.assertTrue(args.download_only)

        # Test web-only
        mock_args_web = argparse.Namespace(download_only=False, process_only=False, web_only=True, full_pipeline=False, storage_only=False, start_date=None, end_date=None, crypto=None, threads=10, data_dir="data", base_url="url", verbose=False, host="0.0.0.0", port=5000)
        mock_parse_args.return_value = mock_args_web
        parser = ArgParser()
        args = parser.parse_args()
        self.assertTrue(args.web_only)
