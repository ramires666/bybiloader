"""
Cryptocurrency Data Downloader

This module contains the main class for downloading data files.
"""
import os
import datetime
import logging
import threading
import concurrent.futures
import requests
from tqdm import tqdm

from config.config import BASE_URL, DEFAULT_DOWNLOAD_THREADS, MAX_RETRY_ATTEMPTS, DOWNLOAD_TIMEOUT, DATA_DIR
from .progress import ProgressManager
from .validator import FileValidator
from .client import BybitClient

logger = logging.getLogger(__name__)

class CryptoDataDownloader:
    """Coordinates the data download process."""

    def __init__(self, base_url=BASE_URL, data_dir=DATA_DIR, max_threads=DEFAULT_DOWNLOAD_THREADS):
        self.data_dir = data_dir
        self.max_threads = max_threads
        os.makedirs(self.data_dir, exist_ok=True)

        self.client = BybitClient(base_url)
        self.progress_manager = ProgressManager(os.path.join(self.data_dir, '.download_progress.json'))
        self.validator = FileValidator()
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'CryptoDataDownloader/1.0'})

    def download_file(self, crypto_folder: str, file_name: str, retry_count: int = 0) -> bool:
        """Download a single file with progress tracking and validation."""
        crypto_dir = os.path.join(self.data_dir, crypto_folder)
        os.makedirs(crypto_dir, exist_ok=True)
        local_path = os.path.join(crypto_dir, file_name)
        temp_path = local_path + '.tmp'

        if self.progress_manager.is_file_completed(crypto_folder, file_name):
            if self.validator.validate_integrity(local_path):
                logger.info(f"File already completed and valid: {local_path}")
                return True
            else:
                logger.warning(f"Progress shows completed but file is missing/corrupt: {local_path}")
                self.progress_manager.current_progress['completed_files'].remove(self.progress_manager._get_progress_key(crypto_folder, file_name))
                self.progress_manager._save_progress()

        if os.path.exists(local_path) and not self.progress_manager.is_file_in_progress(crypto_folder, file_name):
            if self.validator.validate_integrity(local_path):
                logger.info(f"Valid file already exists: {local_path}")
                self.progress_manager.mark_file_completed(crypto_folder, file_name)
                return True
            else:
                logger.warning(f"Corrupt file detected, will redownload: {local_path}")
                self.validator.cleanup_corrupt_file(local_path)

        self.progress_manager.mark_file_in_progress(crypto_folder, file_name)
        file_url = f"{self.client.base_url}/{crypto_folder}/{file_name}"
        logger.debug(f"DEBUG: Attempting to download {file_url} to {local_path}")
        logger.info(f"Downloading {file_url} to {local_path}")

        try:
            response = self.session.get(file_url, stream=True, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))

            with open(temp_path, 'wb') as f, tqdm(desc=file_name, total=total_size, unit='B', unit_scale=True, unit_divisor=1024) as progress_bar:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        progress_bar.update(len(chunk))

            integrity_check_result = self.validator.validate_integrity(temp_path, total_size)
            logger.debug(f"DEBUG: Integrity check for {file_name} (temp_path: {temp_path}, total_size: {total_size}) result: {integrity_check_result}")
            if integrity_check_result:
                os.rename(temp_path, local_path)
                self.progress_manager.mark_file_completed(crypto_folder, file_name)
                logger.info(f"Successfully downloaded and validated {file_name}")
                return True
            else:
                logger.error(f"Downloaded file failed integrity check: {file_name}")
                self.validator.cleanup_corrupt_file(temp_path)
                self.progress_manager.mark_file_failed(crypto_folder, file_name)
                if retry_count < MAX_RETRY_ATTEMPTS:
                    logger.info(f"Retrying download due to corruption ({retry_count + 1}/{MAX_RETRY_ATTEMPTS})...")
                    return self.download_file(crypto_folder, file_name, retry_count + 1)
                else:
                    logger.error(f"Max retry attempts reached for {file_name} due to corruption")
                    return False
        except Exception as e:
            logger.error(f"Error downloading {file_name}: {str(e)}")
            logger.debug(f"DEBUG: Exception during download of {file_name}: {e}", exc_info=True)
            self.progress_manager.mark_file_failed(crypto_folder, file_name)
            if os.path.exists(temp_path):
                self.validator.cleanup_corrupt_file(temp_path)
            if retry_count < MAX_RETRY_ATTEMPTS:
                logger.info(f"Retrying ({retry_count + 1}/{MAX_RETRY_ATTEMPTS})...")
                return self.download_file(crypto_folder, file_name, retry_count + 1)
            else:
                logger.error(f"Max retry attempts reached for {file_name}")
                return False

    def download_files_in_parallel(self, crypto_folders: list = None, start_date: datetime.date = None, end_date: datetime.date = None, stop_event: threading.Event = None):
        """Download files in parallel using a thread pool."""
        stop_event = stop_event or threading.Event()
        if crypto_folders is None:
            crypto_folders = self.client.get_crypto_folders()
        if not crypto_folders:
            logger.error("No cryptocurrency folders found")
            return False

        logger.info(f"Gathering file lists for {len(crypto_folders)} folders...")
        all_files_to_download = []
        for folder in crypto_folders:
            if stop_event.is_set():
                logger.info("Download job cancelled while gathering file list.")
                return False
            files = self.client.get_csv_gz_files(folder, start_date, end_date)
            for file_name in files:
                all_files_to_download.append((folder, file_name))

        if not all_files_to_download:
            logger.warning("No files found to download in the specified range.")
            return True

        total_files = len(all_files_to_download)
        logger.info(f"Starting parallel download for {total_files} total files with {self.max_threads} threads.")

        success_count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_threads) as executor:
            future_to_file = {executor.submit(self.download_file, folder, file_name): (folder, file_name) for folder, file_name in all_files_to_download}
            for future in concurrent.futures.as_completed(future_to_file):
                if stop_event.is_set():
                    for f in future_to_file:
                        f.cancel()
                    logger.info("Download job cancelled during execution.")
                    return False
                folder, file_name = future_to_file[future]
                try:
                    if future.result():
                        success_count += 1
                except Exception as e:
                    logger.error(f"Exception occurred while downloading {folder}/{file_name}: {e}")

        logger.info(f"Completed parallel download: {success_count}/{total_files} files downloaded successfully.")
        return success_count == total_files

    def download(self, crypto_folder: str = None, crypto_folders: list = None, start_date: datetime.date = None, end_date: datetime.date = None, threaded: bool = True, resume: bool = True):
        """Main method to trigger downloads."""
        if start_date is None and end_date is None:
            start_date, end_date = self._get_default_date_range()
            logger.info(f"No dates provided, using default range: {start_date} to {end_date}")

        target_folders = [crypto_folder] if crypto_folder else crypto_folders or self.client.get_crypto_folders()

        if not resume or self.progress_manager.should_reset_progress(target_folders, start_date, end_date):
            self.progress_manager.reset_progress(target_folders, start_date, end_date)
        else:
            logger.info("Resuming from previous download progress")

        if threaded:
            return self.download_files_in_parallel(target_folders, start_date, end_date)
        else:
            success_count = 0
            for folder in target_folders:
                if self.download_crypto_files_consecutive(folder, start_date, end_date):
                    success_count += 1
            logger.info(f"Downloaded data for {success_count}/{len(target_folders)} folders")
            return success_count == len(target_folders)

    def download_crypto_files_consecutive(self, crypto_folder: str, start_date: datetime.date = None, end_date: datetime.date = None) -> bool:
        """Download all files for a single crypto folder consecutively."""
        files = self.client.get_csv_gz_files(crypto_folder, start_date, end_date)
        if not files:
            logger.warning(f"No files found for {crypto_folder}")
            return False

        logger.info(f"Starting consecutive download for {crypto_folder} ({len(files)} files)")
        success_count = sum(1 for file_name in files if self.download_file(crypto_folder, file_name))
        logger.info(f"Downloaded {success_count}/{len(files)} files for {crypto_folder}")
        return success_count == len(files)

    def _get_default_date_range(self) -> tuple:
        """Get default date range (last year)."""
        today = datetime.date.today()
        last_year = today.year - 1
        start_date = datetime.date(last_year, 1, 1)
        end_date = datetime.date(last_year, 12, 31)
        return start_date, end_date
