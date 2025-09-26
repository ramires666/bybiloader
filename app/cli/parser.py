"""
Argument parsing for the CLI.
"""
import argparse
import datetime
from typing import Any, Dict

from config.config import DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL

def parse_date(date_string: str) -> datetime.date:
    """
    Parse a date string in YYYY-MM-DD format.
    """
    try:
        return datetime.datetime.strptime(date_string, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_string}. Use YYYY-MM-DD.")

class ArgParser:
    """
    Handles command-line argument parsing for the application.
    """
    def __init__(self):
        self.parser = argparse.ArgumentParser(
            description='Cryptocurrency Data Processing Application'
        )
        self._add_arguments()

    def _add_arguments(self):
        # Global arguments
        self.parser.add_argument('--threads', '-t', type=int, default=DEFAULT_DOWNLOAD_THREADS,
                                 help=f'Number of download threads (default: {DEFAULT_DOWNLOAD_THREADS})')
        self.parser.add_argument('--data-dir', '-d', type=str, default=DATA_DIR,
                                 help=f'Directory to save downloaded data (default: {DATA_DIR})')
        self.parser.add_argument('--base-url', '-u', type=str, default=BASE_URL,
                                 help=f'Base URL for downloading data (default: {BASE_URL})')
        self.parser.add_argument('--crypto', '-c', type=str, default=None,
                                 help='Specific cryptocurrency folder to process (default: all folders)')
        self.parser.add_argument('--start-date', type=parse_date, default=None,
                                 help='Start date for filtering files in YYYY-MM-DD format (default: one year ago)')
        self.parser.add_argument('--end-date', type=parse_date, default=None,
                                 help='End date for filtering files in YYYY-MM-DD format (default: today)')
        self.parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')

        # Mode selection
        mode_group = self.parser.add_mutually_exclusive_group()
        mode_group.add_argument('--download-only', action='store_true', help='Run only the downloader component')
        mode_group.add_argument('--process-only', action='store_true', help='Run only the processor component')
        mode_group.add_argument('--storage-only', action='store_true', help='Run only the storage component')
        mode_group.add_argument('--web-only', action='store_true', help='Run only the web UI component')
        mode_group.add_argument('--full-pipeline', action='store_true', help='Run the complete data pipeline (default behavior)')

        # Web UI specific arguments
        self.parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind the web server to (default: 0.0.0.0)')
        self.parser.add_argument('--port', '-p', type=int, default=5000, help='Port to bind the web server to (default: 5000)')

    def parse_args(self) -> argparse.Namespace:
        args = self.parser.parse_args()
        self._set_default_dates(args)
        return args

    def _set_default_dates(self, args: argparse.Namespace):
        if not args.start_date and not args.end_date:
            args.end_date = datetime.date.today()
            args.start_date = args.end_date - datetime.timedelta(days=365)
        elif not args.start_date:
            args.start_date = args.end_date - datetime.timedelta(days=365)
        elif not args.end_date:
            args.end_date = datetime.date.today()

    def get_config_from_args(self, args: argparse.Namespace) -> Dict[str, Any]:
        return {
            'base_url': args.base_url,
            'data_dir': args.data_dir,
            'threads': args.threads
        }
