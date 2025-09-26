"""
Utility functions for the cryptocurrency data processing application.
"""

import os
import logging
import hashlib
import gzip
import shutil
from pathlib import Path
from datetime import datetime
from typing import Union, Any, Dict
import pandas as pd

logger = logging.getLogger(__name__)


def ensure_directory_exists(directory_path):
    """
    Create a directory if it doesn't exist.
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        logger.debug(f"Directory ensured: {directory_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {directory_path}: {str(e)}")
        return False

def validate_downloaded_file(file_path, expected_size=None, expected_hash=None):
    """
    Validate a downloaded file by checking its size and/or hash.
    """
    if not os.path.exists(file_path):
        logger.error(f"File does not exist: {file_path}")
        return False
    
    if expected_size is not None:
        actual_size = os.path.getsize(file_path)
        if actual_size != expected_size:
            logger.error(f"File size mismatch for {file_path}. Expected: {expected_size}, Actual: {actual_size}")
            return False
    
    if expected_hash is not None:
        actual_hash = calculate_file_hash(file_path)
        if actual_hash != expected_hash:
            logger.error(f"File hash mismatch for {file_path}. Expected: {expected_hash}, Actual: {actual_hash}")
            return False
    
    logger.debug(f"File validation passed: {file_path}")
    return True

def calculate_file_hash(file_path, algorithm='md5', block_size=65536):
    """
    Calculate the hash of a file.
    """
    hash_func = hashlib.new(algorithm)
    
    try:
        with open(file_path, 'rb') as f:
            for block in iter(lambda: f.read(block_size), b''):
                hash_func.update(block)
        return hash_func.hexdigest()
    except Exception as e:
        logger.error(f"Error calculating hash for {file_path}: {str(e)}")
        return None

def extract_gz_file(gz_file_path, output_path=None, remove_original=False):
    """
    Extract a .gz file to the specified output path.
    """
    if output_path is None:
        output_path = gz_file_path[:-3]
    
    try:
        logger.info(f"Extracting {gz_file_path} to {output_path}")
        
        with gzip.open(gz_file_path, 'rb') as f_in:
            with open(output_path, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        if remove_original:
            os.remove(gz_file_path)
            logger.debug(f"Removed original file: {gz_file_path}")
        
        logger.info(f"Successfully extracted {gz_file_path}")
        return True
    except Exception as e:
        logger.error(f"Error extracting {gz_file_path}: {str(e)}")
        return False

def handle_error(error, context="", reraise=False):
    """
    Handle and log an error with optional context.
    """
    error_msg = f"Error in {context}: {str(error)}" if context else str(error)
    logger.error(error_msg)
    
    if reraise:
        raise error
    
    return False

def get_file_size_human_readable(size_bytes):
    """
    Convert file size in bytes to a human-readable format.
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def clean_directory(directory_path, extensions=None):
    """
    Clean a directory by removing files with specified extensions.
    """
    if not os.path.exists(directory_path):
        logger.warning(f"Directory does not exist: {directory_path}")
        return 0
    
    removed_count = 0
    
    try:
        for filename in os.listdir(directory_path):
            file_path = os.path.join(directory_path, filename)
            
            if os.path.isfile(file_path):
                if extensions is None or any(filename.endswith(ext) for ext in extensions):
                    os.remove(file_path)
                    removed_count += 1
                    logger.debug(f"Removed file: {file_path}")
        
        logger.info(f"Removed {removed_count} files from {directory_path}")
        return removed_count
    except Exception as e:
        logger.error(f"Error cleaning directory {directory_path}: {str(e)}")
        return 0

def calculate_trade_volume(size: float, side: str) -> float:
    """
    Calculate trade volume based on trade direction.
    """
    return abs(size)

def round_timestamp_to_minute(timestamp: Union[str, datetime, pd.Timestamp]) -> datetime:
    """
    Round a timestamp to the nearest minute.
    """
    dt = convert_to_datetime(timestamp)
    import math
    unix_ts = dt.timestamp()
    rounded_unix = math.floor(unix_ts / 60) * 60
    return datetime.fromtimestamp(rounded_unix)

def format_timestamp_for_output(timestamp: Union[str, datetime, pd.Timestamp]) -> str:
    """
    Format a timestamp for output in a standardized string format.
    """
    dt = convert_to_datetime(timestamp)
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def clean_symbol_name(symbol: str) -> str:
    """
    Clean and standardize a cryptocurrency symbol name.
    """
    if not symbol:
        return ''
    cleaned = symbol.strip().upper()
    for suffix in ['USD', 'USDT', 'BTC', 'ETH']:
        if cleaned.endswith(suffix):
            cleaned = cleaned[:-len(suffix)]
            break
    return cleaned

def camel_to_snake(name: str) -> str:
    import re
    name = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    return name.lower()

def validate_timestamp_format(timestamp: Union[str, int, float]) -> bool:
    if not timestamp:
        return False
    try:
        if isinstance(timestamp, str):
            pd.to_datetime(timestamp)  # Attempt to parse as string
        else:
            pd.Timestamp.fromtimestamp(float(timestamp)) # Attempt to parse as Unix timestamp
        return True
    except (ValueError, TypeError, OSError):
        return False

def convert_to_datetime(timestamp: Union[str, int, datetime, pd.Timestamp]) -> datetime:
    if isinstance(timestamp, datetime):
        return timestamp
    if isinstance(timestamp, pd.Timestamp):
        return timestamp.to_pydatetime()
    if isinstance(timestamp, int) or (isinstance(timestamp, str) and str(timestamp).isdigit()):
        try:
            return pd.to_datetime(int(timestamp), unit='s').to_pydatetime()
        except (ValueError, TypeError, OSError) as e:
            raise ValueError(f"Invalid Unix timestamp: {timestamp}") from e
    if isinstance(timestamp, str):
        try:
            return pd.to_datetime(timestamp).to_pydatetime()
        except (ValueError, TypeError, OSError) as e:
            raise ValueError(f"Invalid datetime string: {timestamp}") from e
    raise ValueError(f"Unsupported timestamp type: {type(timestamp)}")