"""
File validation utility for the downloader.
"""
import os
import gzip
import logging

logger = logging.getLogger(__name__)

class FileValidator:
    """Handles validation and cleanup of downloaded files."""

    def validate_integrity(self, file_path: str, expected_size: int = None) -> bool:
        """Validate the integrity of a downloaded file."""
        try:
            if not os.path.exists(file_path):
                logger.error(f"File does not exist: {file_path}")
                return False

            if expected_size is not None:
                actual_size = os.path.getsize(file_path)
                if actual_size != expected_size:
                    logger.error(f"File size mismatch for {file_path}: expected {expected_size}, got {actual_size}")
                    return False

            if file_path.endswith('.gz'):
                try:
                    with gzip.open(file_path, 'rb') as f:
                        f.read(1024)  # Try to read a small amount to check for corruption
                except (gzip.BadGzipFile, OSError) as e:
                    logger.error(f"Gzip file corruption detected in {file_path}: {str(e)}")
                    return False

            logger.debug(f"File integrity validation passed: {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error validating file integrity for {file_path}: {str(e)}")
            return False

    def cleanup_corrupt_file(self, file_path: str):
        """Remove a corrupt file and any associated temporary files."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Removed corrupt file: {file_path}")

            temp_path = file_path + '.tmp'
            if os.path.exists(temp_path):
                os.remove(temp_path)
                logger.info(f"Removed temporary file: {temp_path}")

        except Exception as e:
            logger.error(f"Error cleaning up corrupt file {file_path}: {str(e)}")
