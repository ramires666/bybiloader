"""
Data processor module for cryptocurrency trade data.

This module provides functionality for reading, parsing, and processing cryptocurrency trade data
from compressed CSV files.
"""

import os
import gzip
import csv
import logging
import time
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date
import pandas as pd

from app.models import RawTradeData, MinuteTradeData, ProcessingResult
from app.utils import (
    validate_timestamp_format,
    convert_to_datetime,
    handle_missing_data,
    calculate_trade_volume,
    round_timestamp_to_minute,
    camel_to_snake
)

logger = logging.getLogger(__name__)


class DataProcessor:
    """
    Class for processing cryptocurrency trade data.
    """
    
    def __init__(self, data_dir: str = "data", db_service=None):
        """
        Initialize the DataProcessor.

        Args:
            data_dir: Directory containing the data files
            db_service: Database service for saving processed data
        """
        self.data_dir = data_dir
        self.db_service = db_service
        logger.info(f"Initialized DataProcessor with data directory: {data_dir}")
    
    def read_and_decompress_csv_gz(self, file_path: str) -> List[Dict]:
        """
        Read and decompress a .csv.gz file.
        
        Args:
            file_path: Path to the .csv.gz file
            
        Returns:
            List of dictionaries representing the CSV rows
            
        Raises:
            FileNotFoundError: If the file does not exist
            Exception: If there is an error reading or decompressing the file
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        try:
            logger.info(f"Reading and decompressing file: {file_path}")
            data = []
            
            with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Exclude 'trdMatchID' and 'RPI' fields as required
                    filtered_row = {k: v for k, v in row.items() if k not in ['trdMatchID', 'RPI']}
                    data.append(filtered_row)
            
            logger.info(f"Successfully read {len(data)} records from {file_path}")
            return data
            
        except Exception as e:
            logger.error(f"Error reading and decompressing {file_path}: {str(e)}")
            raise
    
    def parse_csv_data(self, csv_data: List[Dict]) -> List[RawTradeData]:
        """
        Parse CSV data and extract required fields.
        
        Args:
            csv_data: List of dictionaries representing CSV rows
            
        Returns:
            List of RawTradeData instances
            
        Raises:
            ValueError: If there is an error parsing the data
        """
        if not csv_data:
            logger.warning("Empty CSV data provided")
            return []
        
        try:
            logger.info(f"Parsing {len(csv_data)} CSV records")
            raw_trades = []
            error_count = 0
            
            for row in csv_data:
                try:
                    # Validate and handle missing data
                    processed_row = handle_missing_data(row)

                    # Log keys before conversion for debugging
                    logger.debug(f"Keys before camelCase to snake_case conversion: {list(processed_row.keys())}")

                    # Convert camelCase keys to snake_case
                    processed_row = {camel_to_snake(k): v for k, v in processed_row.items()}

                    # Log keys after conversion for debugging
                    logger.debug(f"Keys after conversion: {list(processed_row.keys())}")

                    # Validate timestamp format
                    if not validate_timestamp_format(processed_row.get('timestamp', '')):
                        logger.warning(f"Invalid timestamp format in row: {processed_row}")
                        error_count += 1
                        continue

                    # Log processed row keys for debugging
                    logger.debug(f"Processed row keys: {list(processed_row.keys())}")

                    # Convert to RawTradeData
                    # Log processed row keys for debugging
                    logger.debug(f"Processed row keys: {list(processed_row.keys())}")
                    logger.debug(f"Sample processed row: {processed_row}")

                    # Convert to RawTradeData
                    raw_trade = RawTradeData.from_dict(processed_row)
                    raw_trade = RawTradeData.from_dict(processed_row)
                    raw_trades.append(raw_trade)
                    
                except Exception as e:
                    logger.error(f"Error parsing row: {str(e)}")
                    error_count += 1
            
            if error_count > 0:
                logger.warning(f"Encountered {error_count} errors while parsing CSV data")
            
            logger.info(f"Successfully parsed {len(raw_trades)} raw trade records")
            return raw_trades
            
        except Exception as e:
            logger.error(f"Error parsing CSV data: {str(e)}")
            raise ValueError(f"Error parsing CSV data: {str(e)}")
    
    def aggregate_trade_data_by_minute(self, raw_trades: List[RawTradeData]) -> List[MinuteTradeData]:
        """
        Aggregate trade data by minute.
        
        Args:
            raw_trades: List of RawTradeData instances
            
        Returns:
            List of MinuteTradeData instances
        """
        if not raw_trades:
            logger.warning("No raw trade data to aggregate")
            return []
        
        try:
            logger.info(f"Aggregating {len(raw_trades)} trade records by minute")
            
            # Group trades by minute and symbol
            trades_by_minute_and_symbol = {}
            
            for trade in raw_trades:
                minute_key = round_timestamp_to_minute(trade.timestamp)
                symbol = trade.symbol
                
                key = (minute_key, symbol)
                if key not in trades_by_minute_and_symbol:
                    trades_by_minute_and_symbol[key] = []
                trades_by_minute_and_symbol[key].append(trade)
            
            # Calculate aggregated data for each minute and symbol
            minute_data_list = []
            
            for (minute, symbol), trades in trades_by_minute_and_symbol.items():
                # Sort trades by timestamp to ensure chronological order for OHLC
                sorted_trades = sorted(trades, key=lambda t: t.timestamp)

                buy_volume = 0.0
                sell_volume = 0.0

                # Calculate volumes and collect prices for OHLC
                prices = []
                for trade in sorted_trades:
                    volume = calculate_trade_volume(trade.size, trade.side)
                    if trade.side == 'Buy':
                        buy_volume += volume
                    elif trade.side == 'Sell':
                        sell_volume += volume
                    prices.append(trade.price)

                net_volume = buy_volume - sell_volume

                # Calculate OHLC prices
                if prices:
                    open_price = prices[0]  # First trade price
                    high_price = max(prices)  # Highest price
                    low_price = min(prices)  # Lowest price
                    close_price = prices[-1]  # Last trade price
                else:
                    # Edge case: no trades (shouldn't happen, but handle gracefully)
                    open_price = high_price = low_price = close_price = 0.0

                minute_data = MinuteTradeData(
                    timestamp=minute,
                    symbol=symbol,
                    buy_volume=buy_volume,
                    sell_volume=sell_volume,
                    net_volume=net_volume,
                    open_price=open_price,
                    high_price=high_price,
                    low_price=low_price,
                    close_price=close_price
                )
                minute_data_list.append(minute_data)
            
            # Sort by timestamp
            minute_data_list.sort(key=lambda x: x.timestamp)
            
            logger.info(f"Successfully aggregated data into {len(minute_data_list)} minute records")
            return minute_data_list
            
        except Exception as e:
            logger.error(f"Error aggregating trade data: {str(e)}")
            raise
    
    def process_files_for_crypto(self, crypto_symbol: str, start_date: date, end_date: date) -> ProcessingResult:
        """
        Process all downloaded files for a specific cryptocurrency.
        
        Args:
            crypto_symbol: Cryptocurrency symbol (e.g., 'BTCUSD')
            start_date: Start date for filtering files
            end_date: End date for filtering files
            
        Returns:
            ProcessingResult instance with processing metadata
        """
        start_time = time.time()
        files_processed = 0
        records_processed = 0
        errors = []
        all_minute_data = []
        
        try:
            logger.info(f"Processing files for cryptocurrency: {crypto_symbol}")
            
            # Get the directory for this cryptocurrency
            crypto_dir = os.path.join(self.data_dir, crypto_symbol)
            
            if not os.path.exists(crypto_dir):
                error_msg = f"Directory not found for cryptocurrency: {crypto_symbol}"
                logger.error(error_msg)
                errors.append(error_msg)
                return ProcessingResult(
                    success=False,
                    files_processed=files_processed,
                    records_processed=records_processed,
                    errors=errors,
                    processing_time=time.time() - start_time
                )
            
            # Get all .csv.gz files in the directory and filter by date range
            all_files = [f for f in os.listdir(crypto_dir) if f.endswith('.csv.gz')]

            # Parse dates from filenames and filter by date range
            csv_gz_files = []
            for file_name in all_files:
                try:
                    # Extract date from filename (format: SYMBOLYYYY-MM-DD.csv.gz)
                    date_str = file_name[len(crypto_symbol):-7]  # Remove symbol prefix and .csv.gz suffix
                    file_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    if start_date <= file_date <= end_date:
                        csv_gz_files.append((file_name, file_date))
                except (ValueError, IndexError):
                    logger.warning(f"Could not parse date from filename: {file_name}")
                    continue

            # Sort from latest to oldest
            csv_gz_files.sort(key=lambda x: x[1], reverse=True)

            if not csv_gz_files:
                error_msg = f"No .csv.gz files found for cryptocurrency: {crypto_symbol} in date range {start_date} to {end_date}"
                logger.warning(error_msg)
                errors.append(error_msg)
                return ProcessingResult(
                    success=True,  # Not an error if no files to process
                    files_processed=files_processed,
                    records_processed=records_processed,
                    errors=errors,
                    processing_time=time.time() - start_time
                )

            logger.info(f"Found {len(csv_gz_files)} files to process for {crypto_symbol} in date range {start_date} to {end_date}")

            # Collect all raw trades from all files first
            all_raw_trades = []
            for file_name, _ in csv_gz_files:
                file_path = os.path.join(crypto_dir, file_name)

                try:
                    # Read and decompress the file
                    csv_data = self.read_and_decompress_csv_gz(file_path)

                    # Parse the CSV data
                    raw_trades = self.parse_csv_data(csv_data)

                    all_raw_trades.extend(raw_trades)
                    files_processed += 1
                    records_processed += len(raw_trades)

                    logger.info(f"Processed {file_name}: {len(raw_trades)} raw trades")

                except Exception as e:
                    error_msg = f"Error processing file {file_name}: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            # Perform aggregation once on the complete dataset
            if all_raw_trades:
                all_minute_data = self.aggregate_trade_data_by_minute(all_raw_trades)
                logger.info(f"Aggregated {len(all_raw_trades)} total raw trades into {len(all_minute_data)} minute records")
            else:
                all_minute_data = []

            # Save aggregated data to database if db_service is available
            if self.db_service and all_minute_data:
                logger.info(f"Attempting to save {len(all_minute_data)} aggregated records to database for {crypto_symbol}")
                logger.info(f"Database service type: {type(self.db_service)}")
                try:
                    # Convert MinuteTradeData objects to dictionaries for bulk insert
                    agg_data_dicts = [data.to_dict() for data in all_minute_data]
                    logger.info(f"Converted {len(agg_data_dicts)} MinuteTradeData objects to dictionaries")
                    logger.info(f"Sample aggregated data dict: {agg_data_dicts[0] if agg_data_dicts else 'None'}")
                    success = self.db_service.bulk_insert_aggregated_data(agg_data_dicts)
                    logger.info(f"Bulk insert returned: {success}")
                    if success:
                        logger.info(f"Saved {len(all_minute_data)} aggregated records to database for {crypto_symbol}")
                    else:
                        logger.warning(f"Failed to save aggregated data to database for {crypto_symbol}")
                except Exception as db_e:
                    logger.error(f"Database error saving aggregated data for {crypto_symbol}: {str(db_e)}")
                    import traceback
                    logger.error(f"Full traceback: {traceback.format_exc()}")
            else:
                if not self.db_service:
                    logger.warning(f"No database service available for saving aggregated data for {crypto_symbol}")
                if not all_minute_data:
                    logger.warning(f"No aggregated data to save for {crypto_symbol}")

            # Also save to CSV file as backup (optional)
            if all_minute_data:
                self.save_aggregated_data(crypto_symbol, all_minute_data)
            
            processing_time = time.time() - start_time
            success = len(errors) == 0 or files_processed > 0  # Consider successful if at least one file was processed
            
            logger.info(f"Completed processing for {crypto_symbol}: {files_processed} files, {records_processed} records")
            
            return ProcessingResult(
                success=success,
                files_processed=files_processed,
                records_processed=records_processed,
                errors=errors,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"Unexpected error processing files for {crypto_symbol}: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)
            
            return ProcessingResult(
                success=False,
                files_processed=files_processed,
                records_processed=records_processed,
                errors=errors,
                processing_time=time.time() - start_time
            )
    
    def process_files_for_all_cryptos(self) -> Dict[str, ProcessingResult]:
        """
        Process files for all cryptocurrencies.
        
        Returns:
            Dictionary mapping cryptocurrency symbols to ProcessingResult instances
        """
        logger.info("Processing files for all cryptocurrencies")
        
        results = {}
        
        # Get all cryptocurrency directories
        try:
            crypto_dirs = [d for d in os.listdir(self.data_dir) if os.path.isdir(os.path.join(self.data_dir, d))]
            
            if not crypto_dirs:
                logger.warning("No cryptocurrency directories found")
                return results
            
            logger.info(f"Found {len(crypto_dirs)} cryptocurrency directories")
            
            # Process each cryptocurrency
            for crypto_symbol in crypto_dirs:
                result = self.process_files_for_crypto(crypto_symbol)
                results[crypto_symbol] = result
                
                logger.info(f"Processing result for {crypto_symbol}: "
                           f"Success={result.success}, "
                           f"Files={result.files_processed}, "
                           f"Records={result.records_processed}, "
                           f"Errors={len(result.errors)}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing files for all cryptocurrencies: {str(e)}")
            return results
    
    def save_aggregated_data(self, crypto_symbol: str, minute_data: List[MinuteTradeData]) -> bool:
        """
        Save aggregated minute-level data to a CSV file.
        
        Args:
            crypto_symbol: Cryptocurrency symbol
            minute_data: List of MinuteTradeData instances
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create output directory if it doesn't exist
            output_dir = os.path.join(self.data_dir, "aggregated")
            os.makedirs(output_dir, exist_ok=True)
            
            # Create output file path
            output_file = os.path.join(output_dir, f"{crypto_symbol}_aggregated.csv")
            
            logger.info(f"Saving aggregated data for {crypto_symbol} to {output_file}")
            
            # Convert to DataFrame and save to CSV
            df = pd.DataFrame([md.to_dict() for md in minute_data])
            df.to_csv(output_file, index=False)
            
            logger.info(f"Successfully saved {len(minute_data)} aggregated records to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving aggregated data for {crypto_symbol}: {str(e)}")
            return False