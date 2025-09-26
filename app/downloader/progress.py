"""
Manages the download progress state for the CryptoDataDownloader.
"""
import os
import json
import logging
import datetime

logger = logging.getLogger(__name__)

class ProgressManager:
    """Handles loading, saving, and updating download progress."""

    def __init__(self, progress_file_path: str):
        self.progress_file = progress_file_path
        self.current_progress = self._load_progress()

    def _load_progress(self) -> dict:
        """Load download progress from disk."""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r') as f:
                    progress = json.load(f)
                    logger.info(f"Loaded download progress: {len(progress.get('completed_files', []))} files completed")
                    return progress
        except Exception as e:
            logger.warning(f"Could not load progress file: {str(e)}")

        return self._get_initial_progress()

    def _save_progress(self):
        """Save current download progress to disk."""
        try:
            if not self.current_progress.get('start_time'):
                self.current_progress['start_time'] = datetime.datetime.now().isoformat()
            self.current_progress['end_time'] = datetime.datetime.now().isoformat()

            with open(self.progress_file, 'w') as f:
                json.dump(self.current_progress, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save progress file: {str(e)}")

    def _get_progress_key(self, crypto_folder: str, file_name: str) -> str:
        """Generate a unique key for tracking file progress."""
        return f"{crypto_folder}/{file_name}"

    def _get_initial_progress(self) -> dict:
        """Returns the structure for a new progress file."""
        return {
            'start_time': None,
            'end_time': None,
            'crypto_folders': [],
            'start_date': None,
            'end_date': None,
            'completed_files': [],
            'failed_files': [],
            'in_progress_files': []
        }

    def mark_file_completed(self, crypto_folder: str, file_name: str):
        """Mark a file as completed."""
        key = self._get_progress_key(crypto_folder, file_name)
        self.current_progress['in_progress_files'] = [f for f in self.current_progress.get('in_progress_files', []) if f != key]
        self.current_progress['failed_files'] = [f for f in self.current_progress.get('failed_files', []) if f != key]
        if key not in self.current_progress.get('completed_files', []):
            self.current_progress.setdefault('completed_files', []).append(key)
        self._save_progress()

    def mark_file_failed(self, crypto_folder: str, file_name: str):
        """Mark a file as failed."""
        key = self._get_progress_key(crypto_folder, file_name)
        self.current_progress['in_progress_files'] = [f for f in self.current_progress.get('in_progress_files', []) if f != key]
        if key not in self.current_progress.get('failed_files', []):
            self.current_progress.setdefault('failed_files', []).append(key)
        self._save_progress()

    def mark_file_in_progress(self, crypto_folder: str, file_name: str):
        """Mark a file as in progress."""
        key = self._get_progress_key(crypto_folder, file_name)
        if key not in self.current_progress.get('in_progress_files', []):
            self.current_progress.setdefault('in_progress_files', []).append(key)
        self._save_progress()

    def is_file_completed(self, crypto_folder: str, file_name: str) -> bool:
        """Check if a file has been completed."""
        key = self._get_progress_key(crypto_folder, file_name)
        return key in self.current_progress.get('completed_files', [])

    def is_file_in_progress(self, crypto_folder: str, file_name: str) -> bool:
        """Check if a file is currently being downloaded."""
        key = self._get_progress_key(crypto_folder, file_name)
        return key in self.current_progress.get('in_progress_files', [])

    def reset_progress(self, crypto_folders=None, start_date=None, end_date=None):
        """Reset progress for a new download operation."""
        self.current_progress = self._get_initial_progress()
        self.current_progress['start_time'] = datetime.datetime.now().isoformat()
        self.current_progress['crypto_folders'] = crypto_folders or []
        self.current_progress['start_date'] = start_date.isoformat() if start_date else None
        self.current_progress['end_date'] = end_date.isoformat() if end_date else None
        self._save_progress()
        logger.info("Reset download progress for new operation")

    def should_reset_progress(self, crypto_folders, start_date, end_date) -> bool:
        """Check if progress should be reset based on parameter changes."""
        current_folders = set(self.current_progress.get('crypto_folders', []))
        new_folders = set(crypto_folders)
        if current_folders != new_folders:
            return True

        current_start = self.current_progress.get('start_date')
        current_end = self.current_progress.get('end_date')
        new_start = start_date.isoformat() if start_date else None
        new_end = end_date.isoformat() if end_date else None
        if current_start != new_start or current_end != new_end:
            return True

        return False
