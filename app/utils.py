"""
Utility functions for the cryptocurrency data processing application.
"""

import os
import logging
import hashlib
import gzip
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def ensure_directory_exists(directory_path):
    """
    Create a directory if it doesn't exist.
    
    Args:
        directory_path (str): Path to the directory to create.
        
    Returns:
        bool: True if directory exists or was created successfully, False otherwise.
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
    
    Args:
        file_path (str): Path to the file to validate.
        expected_size (int, optional): Expected file size in bytes.
        expected_hash (str, optional): Expected MD5 hash of the file.
        
    Returns:
        bool: True if file is valid, False otherwise.
    """
    if not os.path.exists(file_path):
        logger.error(f"File does not exist: {file_path}")
        return False
    
    # Check file size
    if expected_size is not None:
        actual_size = os.path.getsize(file_path)
        if actual_size != expected_size:
            logger.error(f"File size mismatch for {file_path}. Expected: {expected_size}, Actual: {actual_size}")
            return False
    
    # Check file hash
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
    
    Args:
        file_path (str): Path to the file.
        algorithm (str): Hash algorithm to use (default: 'md5').
        block_size (int): Size of blocks to read for hashing.
        
    Returns:
        str: Hexadecimal hash digest.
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
    
    Args:
        gz_file_path (str): Path to the .gz file.
        output_path (str, optional): Path for the extracted file. 
                                   If None, uses the same path without .gz extension.
        remove_original (bool): Whether to remove the original .gz file after extraction.
        
    Returns:
        bool: True if extraction was successful, False otherwise.
    """
    if output_path is None:
        output_path = gz_file_path[:-3]  # Remove .gz extension
    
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
    
    Args:
        error (Exception): The error to handle.
        context (str): Additional context information.
        reraise (bool): Whether to reraise the exception after logging.
        
    Returns:
        bool: Always returns False to indicate an error occurred.
    """
    error_msg = f"Error in {context}: {str(error)}" if context else str(error)
    logger.error(error_msg)
    
    if reraise:
        raise error
    
    return False


def get_file_size_human_readable(size_bytes):
    """
    Convert file size in bytes to a human-readable format.
    
    Args:
        size_bytes (int): File size in bytes.
        
    Returns:
        str: Human-readable file size (e.g., "4.2 MB").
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
    
    Args:
        directory_path (str): Path to the directory to clean.
        extensions (list, optional): List of file extensions to remove. 
                                   If None, removes all files.
                                   
    Returns:
        int: Number of files removed.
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
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Union


def validate_timestamp_format(timestamp: Union[str, int]) -> bool:
    """
    Validate if a timestamp string is in the expected format.

    Args:
        timestamp: Timestamp string to validate

    Returns:
        True if the timestamp format is valid, False otherwise
    """
    if not timestamp:
        return False

    try:
        pd.Timestamp.fromtimestamp(float(timestamp))
        return True
    except (ValueError, TypeError, OSError):
        return False


def convert_to_datetime(timestamp: Union[str, datetime, pd.Timestamp]) -> datetime:
    """
    Convert various timestamp formats to datetime objects.
    
    Args:
        timestamp: Timestamp in string, datetime, or pandas Timestamp format
        
    Returns:
        datetime object
        
    Raises:
        ValueError: If the timestamp cannot be converted
    """
    if isinstance(timestamp, datetime):
        return timestamp
    
    if isinstance(timestamp, pd.Timestamp):
        return timestamp.to_pydatetime()
    
    if isinstance(timestamp, str):
        try:
            return pd.to_datetime(timestamp, unit='s').to_pydatetime()
        except ValueError as e:
            raise ValueError(f"Invalid timestamp format: {timestamp}") from e
    
    raise ValueError(f"Unsupported timestamp type: {type(timestamp)}")


def handle_missing_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle missing or invalid data in a dictionary.
    
    Args:
        data: Dictionary containing potentially missing or invalid data
        
    Returns:
        Dictionary with missing data handled
    """
    # Make a copy to avoid modifying the original
    processed_data = data.copy()
    
    # Define required fields and their default values
    required_fields = {
        'timestamp': '',
        'symbol': '',
        'side': '',
        'size': 0.0,
        'price': 0.0,
        'tickDirection': '',
        'grossValue': 0.0,
        'homeNotional': 0.0,
        'foreignNotional': 0.0
    }
    
    # Ensure all required fields exist
    for field, default_value in required_fields.items():
        if field not in processed_data or processed_data[field] is None:
            processed_data[field] = default_value
            logger.debug(f"Missing field '{field}' replaced with default value: {default_value}")
    
    # Convert numeric fields
    try:
        processed_data['size'] = float(processed_data['size'])
    except (ValueError, TypeError):
        processed_data['size'] = 0.0
        logger.warning(f"Invalid size value: {data.get('size')}, replaced with 0.0")
    
    try:
        processed_data['price'] = float(processed_data['price'])
    except (ValueError, TypeError):
        processed_data['price'] = 0.0
        logger.warning(f"Invalid price value: {data.get('price')}, replaced with 0.0")
    
    try:
        processed_data['grossValue'] = float(processed_data['grossValue'])
    except (ValueError, TypeError):
        processed_data['grossValue'] = 0.0
        logger.warning(f"Invalid grossValue: {data.get('grossValue')}, replaced with 0.0")
    
    try:
        processed_data['homeNotional'] = float(processed_data['homeNotional'])
    except (ValueError, TypeError):
        processed_data['homeNotional'] = 0.0
        logger.warning(f"Invalid homeNotional: {data.get('homeNotional')}, replaced with 0.0")
    
    try:
        processed_data['foreignNotional'] = float(processed_data['foreignNotional'])
    except (ValueError, TypeError):
        processed_data['foreignNotional'] = 0.0
        logger.warning(f"Invalid foreignNotional: {data.get('foreignNotional')}, replaced with 0.0")
    
    # Normalize side field
    if processed_data['side']:
        processed_data['side'] = processed_data['side'].strip().capitalize()
        if processed_data['side'] not in ['Buy', 'Sell']:
            processed_data['side'] = ''
            logger.warning(f"Invalid side value: {data.get('side')}, replaced with empty string")
    
    return processed_data


def calculate_trade_volume(size: float, side: str) -> float:
    """
    Calculate trade volume based on trade direction.
    
    Args:
        size: Trade size
        side: Trade direction ('Buy' or 'Sell')
        
    Returns:
        Trade volume (positive for both buy and sell)
    """
    # Return the absolute value of the size
    return abs(size)


def round_timestamp_to_minute(timestamp: Union[str, datetime, pd.Timestamp]) -> datetime:
    """
    Round a timestamp to the nearest minute.
    
    Args:
        timestamp: Timestamp in various formats
        
    Returns:
        datetime object rounded to the nearest minute
    """
    dt = convert_to_datetime(timestamp)
    # Use Unix timestamp flooring to avoid floating point precision issues
    import math
    unix_ts = dt.timestamp()
    rounded_unix = math.floor(unix_ts / 60) * 60
    return datetime.fromtimestamp(rounded_unix)


def format_timestamp_for_output(timestamp: Union[str, datetime, pd.Timestamp]) -> str:
    """
    Format a timestamp for output in a standardized string format.
    
    Args:
        timestamp: Timestamp in various formats
        
    Returns:
        Formatted timestamp string
    """
    dt = convert_to_datetime(timestamp)
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def is_valid_trade_data(data: Dict[str, Any]) -> bool:
    """
    Validate if trade data is complete and valid.
    
    Args:
        data: Dictionary containing trade data
        
    Returns:
        True if the trade data is valid, False otherwise
    """
    required_fields = ['timestamp', 'symbol', 'side', 'size', 'price']
    
    # Check if all required fields exist
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == '':
            logger.debug(f"Missing or empty required field: {field}")
            return False
    
    # Validate timestamp format
    if not validate_timestamp_format(data['timestamp']):
        logger.debug(f"Invalid timestamp format: {data['timestamp']}")
        return False
    
    # Validate numeric fields
    try:
        size = float(data['size'])
        if size <= 0:
            logger.debug(f"Invalid size value: {size}")
            return False
    except (ValueError, TypeError):
        logger.debug(f"Invalid size value: {data['size']}")
        return False
    
    try:
        price = float(data['price'])
        if price <= 0:
            logger.debug(f"Invalid price value: {price}")
            return False
    except (ValueError, TypeError):
        logger.debug(f"Invalid price value: {data['price']}")
        return False
    
    # Validate side
    side = str(data['side']).strip().capitalize()
    if side not in ['Buy', 'Sell']:
        logger.debug(f"Invalid side value: {data['side']}")
        return False
    
    return True


def clean_symbol_name(symbol: str) -> str:
    """
    Clean and standardize a cryptocurrency symbol name.
    
    Args:
        symbol: Cryptocurrency symbol
        
    Returns:
        Cleaned symbol name
    """
    if not symbol:
        return ''
    
    # Remove common prefixes/suffixes and whitespace
    cleaned = symbol.strip().upper()
    
    # Remove common trading pair suffixes if present
    for suffix in ['USD', 'USDT', 'BTC', 'ETH']:
        if cleaned.endswith(suffix):
            cleaned = cleaned[:-len(suffix)]
            break
    
def camel_to_snake(name: str) -> str:
    """
    Convert a camelCase string to snake_case.
    
    Args:
        name: The camelCase string to convert
        
    Returns:
        The converted snake_case string
    """
    import re
    # Insert an underscore between a lowercase letter followed by an uppercase letter
    name = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    # Insert an underscore between a letter and a number or vice versa, but since we don't have that, maybe not needed
    return name.lower()
    return cleaned