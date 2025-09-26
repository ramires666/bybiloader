"""
Client for interacting with the Bybit public data repository.
"""
import re
import requests
import logging
import datetime
from typing import List
from bs4 import BeautifulSoup
from config.config import DOWNLOAD_TIMEOUT

logger = logging.getLogger(__name__)

class BybitClient:
    """Handles fetching folder and file lists from the Bybit server."""

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'CryptoDataDownloader/1.0'})

    def get_crypto_folders(self) -> List[str]:
        """Get a list of available cryptocurrency folders from the base URL."""
        try:
            response = self.session.get(self.base_url, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            folders = []
            for link in soup.find_all('a'):
                href = link.get('href')
                if href and href.endswith('/') and not href.startswith('../'):
                    folders.append(href.rstrip('/'))
            logger.info(f"Found {len(folders)} cryptocurrency folders")
            return folders
        except Exception as e:
            logger.error(f"Error getting cryptocurrency folders: {str(e)}")
            return []

    def get_csv_gz_files(self, crypto_folder: str, start_date: datetime.date = None, end_date: datetime.date = None) -> List[str]:
        """Get a list of .csv.gz files for a specific cryptocurrency folder."""
        try:
            folder_url = f"{self.base_url}/{crypto_folder}/"
            response = self.session.get(folder_url, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            files = [link.get('href') for link in soup.find_all('a') if link.get('href') and link.get('href').endswith('.csv.gz')]

            if not start_date and not end_date:
                logger.info(f"Found {len(files)} .csv.gz files in {crypto_folder}")
                return files

            filtered_files = []
            for file in files:
                file_date = self._extract_date_from_filename(file)
                if file_date and (not start_date or file_date >= start_date) and (not end_date or file_date <= end_date):
                    filtered_files.append(file)
            
            logger.info(f"Found {len(filtered_files)} .csv.gz files in {crypto_folder} within date range")
            return filtered_files
        except Exception as e:
            logger.error(f"Error getting .csv.gz files for {crypto_folder}: {str(e)}")
            return []

    def _extract_date_from_filename(self, filename: str) -> datetime.date:
        """Extract date from filename in format {SYMBOL}{YYYY-MM-DD}.csv.gz."""
        match = re.search(r'(\d{4}-\d{2}-\d{2})', filename)
        if match:
            try:
                return datetime.datetime.strptime(match.group(1), '%Y-%m-%d').date()
            except ValueError:
                logger.warning(f"Invalid date format in filename: {filename}")
        return None
