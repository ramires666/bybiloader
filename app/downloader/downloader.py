import os
import datetime
import re
import requests
import gzip
import shutil
import logging
import threading
import concurrent.futures
import json
import hashlib
from urllib.parse import urljoin
from tqdm import tqdm
from config.config import BASE_URL, DEFAULT_DOWNLOAD_THREADS, MAX_RETRY_ATTEMPTS, DOWNLOAD_TIMEOUT, DATA_DIR

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CryptoDataDownloader:
    def __init__(self, base_url=BASE_URL, data_dir=DATA_DIR, max_threads=DEFAULT_DOWNLOAD_THREADS):
        self.base_url = base_url
        self.data_dir = data_dir
        self.max_threads = max_threads
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'CryptoDataDownloader/1.0'})

        # Create data directory if it doesn't exist
        os.makedirs(self.data_dir, exist_ok=True)

        # Progress tracking
        self.progress_file = os.path.join(self.data_dir, '.download_progress.json')
        self.current_progress = self._load_progress()

    def _load_progress(self):
        """Load download progress from disk."""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r') as f:
                    progress = json.load(f)
                    logger.info(f"Loaded download progress: {len(progress.get('completed_files', []))} files completed")
                    return progress
        except Exception as e:
            logger.warning(f"Could not load progress file: {str(e)}")

        return {
            'start_time': None,
            'end_time': None,
            'crypto_folders': [],
            'completed_files': [],
            'failed_files': [],
            'in_progress_files': []
        }

    def _save_progress(self):
        """Save current download progress to disk."""
        try:
            # Update timestamps
            if not self.current_progress.get('start_time'):
                self.current_progress['start_time'] = datetime.datetime.now().isoformat()

            self.current_progress['end_time'] = datetime.datetime.now().isoformat()

            with open(self.progress_file, 'w') as f:
                json.dump(self.current_progress, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save progress file: {str(e)}")

    def _get_progress_key(self, crypto_folder, file_name):
        """Generate a unique key for tracking file progress."""
        return f"{crypto_folder}/{file_name}"

    def _mark_file_completed(self, crypto_folder, file_name):
        """Mark a file as completed in progress tracking."""
        key = self._get_progress_key(crypto_folder, file_name)

        # Remove from in-progress and failed lists
        self.current_progress['in_progress_files'] = [
            f for f in self.current_progress['in_progress_files'] if f != key
        ]
        self.current_progress['failed_files'] = [
            f for f in self.current_progress['failed_files'] if f != key
        ]

        # Add to completed list if not already there
        if key not in self.current_progress['completed_files']:
            self.current_progress['completed_files'].append(key)

        self._save_progress()

    def _mark_file_failed(self, crypto_folder, file_name):
        """Mark a file as failed in progress tracking."""
        key = self._get_progress_key(crypto_folder, file_name)

        # Remove from in-progress list
        self.current_progress['in_progress_files'] = [
            f for f in self.current_progress['in_progress_files'] if f != key
        ]

        # Add to failed list if not already there
        if key not in self.current_progress['failed_files']:
            self.current_progress['failed_files'].append(key)

        self._save_progress()

    def _mark_file_in_progress(self, crypto_folder, file_name):
        """Mark a file as in progress."""
        key = self._get_progress_key(crypto_folder, file_name)

        # Add to in-progress list if not already there
        if key not in self.current_progress['in_progress_files']:
            self.current_progress['in_progress_files'].append(key)

        self._save_progress()

    def _is_file_completed(self, crypto_folder, file_name):
        """Check if a file has been completed."""
        key = self._get_progress_key(crypto_folder, file_name)
        return key in self.current_progress['completed_files']

    def _is_file_in_progress(self, crypto_folder, file_name):
        """Check if a file is currently being downloaded."""
        key = self._get_progress_key(crypto_folder, file_name)
        return key in self.current_progress['in_progress_files']

    def _reset_progress_for_retry(self, crypto_folders=None, start_date=None, end_date=None):
        """Reset progress for a new download operation."""
        self.current_progress = {
            'start_time': datetime.datetime.now().isoformat(),
            'end_time': None,
            'crypto_folders': crypto_folders or [],
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None,
            'completed_files': [],
            'failed_files': [],
            'in_progress_files': []
        }
        self._save_progress()
        logger.info("Reset download progress for new operation")

    def _extract_date_from_filename(self, filename):
        """Extract date from filename in format {SYMBOL}{YYYY-MM-DD}.csv.gz.
        
        Args:
            filename (str): The filename to extract date from
            
        Returns:
            datetime.date: The extracted date, or None if not found
        """
        # Match date pattern YYYY-MM-DD in filename
        match = re.search(r'(\d{4}-\d{2}-\d{2})', filename)
        if match:
            date_str = match.group(1)
            try:
                return datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                logger.warning(f"Invalid date format in filename: {filename}")
                return None
        return None

    def _get_default_date_range(self):
        """Get default date range (last year).
        
        Returns:
            tuple: (start_date, end_date) for last year
        """
        today = datetime.date.today()
        last_year = today.year - 1
        
        # Set start date to January 1st of last year
        start_date = datetime.date(last_year, 1, 1)
        
        # Set end date to December 31st of last year
        end_date = datetime.date(last_year, 12, 31)
        
        return start_date, end_date

    def get_crypto_folders(self):
        """Get a list of available cryptocurrency folders from the base URL."""
        try:
            response = self.session.get(self.base_url, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()

            # Parse HTML to extract folder names
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')

            folders = []
            for link in soup.find_all('a'):
                href = link.get('href')
                if href and href.endswith('/') and not href.startswith('../'):
                    folder_name = href.rstrip('/')
                    folders.append(folder_name)

            logger.info(f"Found {len(folders)} cryptocurrency folders")
            return folders
        except Exception as e:
            logger.error(f"Error getting cryptocurrency folders: {str(e)}")
            return []

    def get_csv_gz_files(self, crypto_folder, start_date=None, end_date=None):
        """Get a list of .csv.gz files for a specific cryptocurrency folder.
        
        Args:
            crypto_folder (str): The cryptocurrency folder name
            start_date (datetime.date, optional): Start date for filtering files
            end_date (datetime.date, optional): End date for filtering files
            
        Returns:
            list: List of .csv.gz files within the specified date range
        """
        try:
            folder_url = f"{self.base_url}/{crypto_folder}/"
            response = self.session.get(folder_url, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()

            # Parse HTML to extract file names
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')

            files = []
            for link in soup.find_all('a'):
                href = link.get('href')
                if href and href.endswith('.csv.gz'):
                    files.append(href)

            # Apply date filtering if dates are provided
            if start_date or end_date:
                filtered_files = []
                for file in files:
                    file_date = self._extract_date_from_filename(file)
                    if file_date:
                        # Check if file date is within the specified range
                        if start_date and file_date < start_date:
                            continue
                        if end_date and file_date > end_date:
                            continue
                        filtered_files.append(file)
                    else:
                        # If we can't extract a date, include the file only if no date filtering is requested
                        if not start_date and not end_date:
                            filtered_files.append(file)
                
                logger.info(f"Found {len(filtered_files)} .csv.gz files in {crypto_folder} within date range")
                return filtered_files
            
            logger.info(f"Found {len(files)} .csv.gz files in {crypto_folder}")
            return files
        except Exception as e:
            logger.error(f"Error getting .csv.gz files for {crypto_folder}: {str(e)}")
            return []

    def _validate_file_integrity(self, file_path, expected_size=None):
        """Validate the integrity of a downloaded file.

        Args:
            file_path (str): Path to the file to validate
            expected_size (int, optional): Expected file size in bytes

        Returns:
            bool: True if file is valid, False otherwise
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                logger.error(f"File does not exist: {file_path}")
                return False

            # Check file size if expected size is provided
            if expected_size:
                actual_size = os.path.getsize(file_path)
                if actual_size != expected_size:
                    logger.error(f"File size mismatch for {file_path}: expected {expected_size}, got {actual_size}")
                    return False

            # For .gz files, try to open and validate gzip integrity
            if file_path.endswith('.gz'):
                try:
                    with gzip.open(file_path, 'rb') as f:
                        # Try to read a small amount to verify the file is not corrupted
                        f.read(1024)
                    logger.debug(f"Gzip file integrity check passed: {file_path}")
                except (gzip.BadGzipFile, OSError) as e:
                    logger.error(f"Gzip file corruption detected in {file_path}: {str(e)}")
                    return False

            logger.debug(f"File integrity validation passed: {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error validating file integrity for {file_path}: {str(e)}")
            return False

    def _cleanup_corrupt_file(self, file_path):
        """Remove a corrupt file and any associated temporary files.

        Args:
            file_path (str): Path to the corrupt file
        """
        try:
            # Remove the main file
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Removed corrupt file: {file_path}")

            # Remove any .tmp version
            temp_path = file_path + '.tmp'
            if os.path.exists(temp_path):
                os.remove(temp_path)
                logger.info(f"Removed temporary file: {temp_path}")

        except Exception as e:
            logger.error(f"Error cleaning up corrupt file {file_path}: {str(e)}")

    def download_file(self, crypto_folder, file_name, retry_count=0):
        """Download a single file with progress tracking, integrity validation, and resumability."""
        try:
            # Create directory for the cryptocurrency if it doesn't exist
            crypto_dir = os.path.join(self.data_dir, crypto_folder)
            os.makedirs(crypto_dir, exist_ok=True)

            file_url = f"{self.base_url}/{crypto_folder}/{file_name}"
            local_path = os.path.join(crypto_dir, file_name)
            temp_path = local_path + '.tmp'

            # Check if file is already completed according to progress tracking
            if self._is_file_completed(crypto_folder, file_name):
                if os.path.exists(local_path) and self._validate_file_integrity(local_path):
                    logger.info(f"File already completed and valid: {local_path}")
                    return True
                else:
                    logger.warning(f"Progress shows completed but file is missing/corrupt: {local_path}")
                    # Reset progress for this file
                    self.current_progress['completed_files'] = [
                        f for f in self.current_progress['completed_files']
                        if f != self._get_progress_key(crypto_folder, file_name)
                    ]
                    self._save_progress()

            # Check if valid file already exists (not in progress tracking)
            if os.path.exists(local_path) and not self._is_file_in_progress(crypto_folder, file_name):
                if self._validate_file_integrity(local_path):
                    logger.info(f"Valid file already exists: {local_path}")
                    self._mark_file_completed(crypto_folder, file_name)
                    return True
                else:
                    logger.warning(f"Corrupt file detected, will redownload: {local_path}")
                    self._cleanup_corrupt_file(local_path)

            # Mark file as in progress
            self._mark_file_in_progress(crypto_folder, file_name)

            logger.info(f"Downloading {file_url} to {local_path}")

            # Download with progress bar to temporary file first
            response = self.session.get(file_url, stream=True, timeout=DOWNLOAD_TIMEOUT)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))

            with open(temp_path, 'wb') as f, tqdm(
                desc=file_name,
                total=total_size,
                unit='B',
                unit_scale=True,
                unit_divisor=1024,
            ) as progress_bar:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        progress_bar.update(len(chunk))

            # Validate the downloaded file
            if self._validate_file_integrity(temp_path, total_size):
                # Move temp file to final location (atomic operation)
                os.rename(temp_path, local_path)
                self._mark_file_completed(crypto_folder, file_name)
                logger.info(f"Successfully downloaded and validated {file_name}")
                return True
            else:
                logger.error(f"Downloaded file failed integrity check: {file_name}")
                self._cleanup_corrupt_file(temp_path)
                self._mark_file_failed(crypto_folder, file_name)
                # Retry with corruption detected
                if retry_count < MAX_RETRY_ATTEMPTS:
                    logger.info(f"Retrying download due to corruption ({retry_count + 1}/{MAX_RETRY_ATTEMPTS})...")
                    return self.download_file(crypto_folder, file_name, retry_count + 1)
                else:
                    logger.error(f"Max retry attempts reached for {file_name} due to corruption")
                    return False

        except Exception as e:
            logger.error(f"Error downloading {file_name}: {str(e)}")
            self._mark_file_failed(crypto_folder, file_name)

            # Clean up any temporary files
            temp_path = os.path.join(self.data_dir, crypto_folder, file_name + '.tmp')
            if os.path.exists(temp_path):
                self._cleanup_corrupt_file(temp_path)

            # Retry logic
            if retry_count < MAX_RETRY_ATTEMPTS:
                logger.info(f"Retrying ({retry_count + 1}/{MAX_RETRY_ATTEMPTS})...")
                return self.download_file(crypto_folder, file_name, retry_count + 1)
            else:
                logger.error(f"Max retry attempts reached for {file_name}")
                return False

    def download_crypto_files_consecutive(self, crypto_folder, start_date=None, end_date=None):
        """Download all files for a specific cryptocurrency folder consecutively.

        Args:
            crypto_folder (str): The cryptocurrency folder name
            start_date (datetime.date, optional): Start date for filtering files
            end_date (datetime.date, optional): End date for filtering files

        Returns:
            bool: True if all files were downloaded successfully, False otherwise
        """
        files = self.get_csv_gz_files(crypto_folder, start_date, end_date)
        if not files:
            logger.warning(f"No files found for {crypto_folder}")
            return False

        logger.info(f"Starting consecutive download for {crypto_folder} ({len(files)} files)")

        success_count = 0
        for file_name in files:
            if self.download_file(crypto_folder, file_name):
                success_count += 1
            else:
                logger.warning(f"Failed to download {file_name} for {crypto_folder}")

        logger.info(f"Downloaded {success_count}/{len(files)} files for {crypto_folder}")
        return success_count == len(files)

    def download_all_crypto_files_threaded(self, crypto_folders=None, start_date=None, end_date=None):
        """Download files from all cryptocurrency folders using configurable threads.
        
        Args:
            crypto_folders (list, optional): List of cryptocurrency folders to download
            start_date (datetime.date, optional): Start date for filtering files
            end_date (datetime.date, optional): End date for filtering files
            
        Returns:
            bool: True if all files were downloaded successfully, False otherwise
        """
        if crypto_folders is None:
            crypto_folders = self.get_crypto_folders()

        if not crypto_folders:
            logger.error("No cryptocurrency folders found")
            return False

        logger.info(f"Starting threaded download for {len(crypto_folders)} folders with {self.max_threads} threads")

        # Use ThreadPoolExecutor for concurrent downloads
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_threads) as executor:
            # Submit tasks for each cryptocurrency folder
            future_to_folder = {
                executor.submit(self.download_crypto_files_consecutive, folder, start_date, end_date): folder
                for folder in crypto_folders
            }

            # Process results as they complete
            success_count = 0
            for future in concurrent.futures.as_completed(future_to_folder):
                folder = future_to_folder[future]
                try:
                    result = future.result()
                    if result:
                        success_count += 1
                        logger.info(f"Successfully downloaded all files for {folder}")
                    else:
                        logger.warning(f"Failed to download some files for {folder}")
                except Exception as e:
                    logger.error(f"Exception occurred while downloading {folder}: {str(e)}")

            logger.info(f"Completed download for {success_count}/{len(crypto_folders)} folders")
            return success_count == len(crypto_folders)

    def download(self, crypto_folder=None, crypto_folders=None, start_date=None, end_date=None, threaded=True, resume=True):
        """Download cryptocurrency data files with optional date filtering and resumability.

        This is a convenience method that provides a simple interface for downloading data.
        If no dates are provided, defaults to last year's data.

        Args:
            crypto_folder (str, optional): Single cryptocurrency folder to download
            crypto_folders (list, optional): List of cryptocurrency folders to download
            start_date (datetime.date, optional): Start date for filtering files
            end_date (datetime.date, optional): End date for filtering files
            threaded (bool, optional): Whether to use threaded download. Defaults to True.
            resume (bool, optional): Whether to resume from previous progress. Defaults to True.

        Returns:
            bool: True if all files were downloaded successfully, False otherwise
        """
        # If no dates provided, default to last year
        if start_date is None and end_date is None:
            start_date, end_date = self._get_default_date_range()
            logger.info(f"No dates provided, using default range: {start_date} to {end_date}")

        # Determine which folders to download
        if crypto_folder:
            target_folders = [crypto_folder]
        elif crypto_folders:
            target_folders = crypto_folders
        else:
            target_folders = self.get_crypto_folders()

        # Reset progress if not resuming or if parameters changed
        if not resume or self._should_reset_progress(target_folders, start_date, end_date):
            self._reset_progress_for_retry(target_folders, start_date, end_date)
        else:
            logger.info("Resuming from previous download progress")

        # Handle single folder case
        if crypto_folder:
            if threaded:
                # For single folder with threaded=True, just use consecutive download
                return self.download_crypto_files_consecutive(crypto_folder, start_date, end_date)
            else:
                return self.download_crypto_files_consecutive(crypto_folder, start_date, end_date)

        # Handle multiple folders case
        if threaded:
            return self.download_all_crypto_files_threaded(target_folders, start_date, end_date)
        else:
            # For non-threaded multiple folders, download each folder consecutively
            success_count = 0
            for folder in target_folders:
                if self.download_crypto_files_consecutive(folder, start_date, end_date):
                    success_count += 1

            logger.info(f"Downloaded data for {success_count}/{len(target_folders)} folders")
            return success_count == len(target_folders)

    def _should_reset_progress(self, crypto_folders, start_date, end_date):
        """Check if progress should be reset based on parameter changes."""
        current_folders = set(self.current_progress.get('crypto_folders', []))
        new_folders = set(crypto_folders)

        # Reset if folders changed
        if current_folders != new_folders:
            return True

        # Reset if date range changed
        current_start = self.current_progress.get('start_date')
        current_end = self.current_progress.get('end_date')

        new_start = start_date.isoformat() if start_date else None
        new_end = end_date.isoformat() if end_date else None

        if current_start != new_start or current_end != new_end:
            return True

        return False

    def extract_gz_file(self, gz_file_path, output_path=None):
        """Extract a .gz file to the specified output path."""
        try:
            if output_path is None:
                output_path = gz_file_path[:-3]  # Remove .gz extension

            logger.info(f"Extracting {gz_file_path} to {output_path}")

            with gzip.open(gz_file_path, 'rb') as f_in:
                with open(output_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)

            logger.info(f"Successfully extracted {gz_file_path}")
            return True
        except Exception as e:
            logger.error(f"Error extracting {gz_file_path}: {str(e)}")
            return False