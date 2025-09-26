"""
Reader for compressed CSV files.
"""
import os
import gzip
import csv
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

class CsvReader:
    """Reads and decompresses .csv.gz files."""

    def read_and_decompress(self, file_path: str) -> List[Dict]:
        """Reads a .csv.gz file and returns its content as a list of dictionaries."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        try:
            logger.info(f"Reading and decompressing file: {file_path}")
            data = []
            with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    filtered_row = {k: v for k, v in row.items() if k not in ['trdMatchID', 'RPI']}
                    data.append(filtered_row)
            
            logger.info(f"Successfully read {len(data)} records from {file_path}")
            return data
        except Exception as e:
            logger.error(f"Error reading and decompressing {file_path}: {str(e)}")
            raise
