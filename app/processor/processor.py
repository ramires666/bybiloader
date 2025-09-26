"""
Main data processor for cryptocurrency trade data.
"""
import os
import logging
import time
import threading
import concurrent.futures
from typing import Dict, Optional
from datetime import date, datetime

from app.models import ProcessingResult
from .reader import CsvReader
from .parser import TradeParser
from .aggregator import NumbaAggregator
from .saver import ResultSaver
from app.storage.database import DatabaseService # Import the new DatabaseService class

logger = logging.getLogger(__name__)

class DataProcessor:
    """Orchestrates the processing of cryptocurrency trade data."""

    def __init__(self, data_dir: str = "data", db_service=None, max_workers: Optional[int] = None):
        self.data_dir = data_dir
        self.db_service = db_service
        self.max_workers = max_workers
        self.reader = CsvReader()
        self.parser = TradeParser()
        self.aggregator = NumbaAggregator()
        self.saver = ResultSaver(data_dir)
        logger.info(f"Initialized DataProcessor with data directory: {data_dir}")

    @staticmethod
    def _process_single_crypto_task(
        crypto_symbol: str,
        start_date: date,
        end_date: date,
        data_dir: str,
        db_service_instance=None
    ) -> ProcessingResult:
        """
        Processes files for a single cryptocurrency. Designed to be run in a separate process.
        """
        # Re-initialize components that are not picklable or should be isolated per process
        # This ensures each process has its own, fresh set of resources
        reader = CsvReader()
        parser = TradeParser()
        aggregator = NumbaAggregator()
        saver = ResultSaver(data_dir)
        # Always re-initialize DatabaseService for each process to ensure fresh connections
        db_service = DatabaseService()
        db_service.initialize() # Initialize the new DB service instance
        
        logger.debug(f"Attempting to process files for crypto: {crypto_symbol} from {start_date} to {end_date}")
        start_time = time.time()
        files_processed = 0
        records_processed = 0
        errors = []

        try:
            logger.info(f"Processing files for cryptocurrency: {crypto_symbol}")
            crypto_dir = os.path.join(data_dir, crypto_symbol)
            if not os.path.exists(crypto_dir):
                errors.append(f"Directory not found for cryptocurrency: {crypto_symbol}")
                return ProcessingResult(False, 0, 0, errors, 0)

            files_to_process = DataProcessor._get_files_in_date_range(crypto_dir, crypto_symbol, start_date, end_date)
            if not files_to_process:
                logger.warning(f"No files found for {crypto_symbol} in the given date range.")
                return ProcessingResult(True, 0, 0, [], 0)

            all_raw_trades = []
            for file_name in files_to_process:
                file_path = os.path.join(crypto_dir, file_name)
                try:
                    csv_data = reader.read_and_decompress(file_path)
                    raw_trades = parser.parse_csv_data(csv_data)
                    all_raw_trades.extend(raw_trades)
                    files_processed += 1
                    records_processed += len(raw_trades)
                except Exception as e:
                    errors.append(f"Error processing file {file_name}: {str(e)}")

            if all_raw_trades:
                minute_data = aggregator.aggregate_to_minute_data(all_raw_trades)
                if db_service:
                    # Assuming DatabaseService now has a method for bulk insert of aggregated data
                    # and the MinuteTradeData objects have a to_dict method
                    db_service.store_aggregated_minute_data([d.to_dict() for d in minute_data])
                saver.save_aggregated_data(crypto_symbol, minute_data)

            return ProcessingResult(len(errors) == 0, files_processed, records_processed, errors, time.time() - start_time)

        except Exception as e:
            errors.append(f"Unexpected error processing files for {crypto_symbol}: {str(e)}")
            return ProcessingResult(False, files_processed, records_processed, errors, time.time() - start_time)

    def process_files_for_crypto(self, crypto_symbol: str, start_date: date, end_date: date) -> ProcessingResult:
        """
        Wrapper to call the static method for external use or single-threaded processing.
        """
        return DataProcessor._process_single_crypto_task(
            crypto_symbol, start_date, end_date, self.data_dir, self.db_service
        )

    @staticmethod
    def _get_files_in_date_range(crypto_dir, crypto_symbol, start_date, end_date):
        all_files = [f for f in os.listdir(crypto_dir) if f.endswith('.csv.gz')]
        filtered_files = []
        for file_name in all_files:
            # Extract date from filename, e.g., 'BTCUSDT2023-01-01.csv.gz' -> '2023-01-01'
            try:
                date_str = file_name.replace(crypto_symbol, '').replace('.csv.gz', '')
                file_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                if start_date <= file_date <= end_date:
                    filtered_files.append(file_name)
            except ValueError:
                logger.warning(f"Could not parse date from filename: {file_name}")
                continue
        return filtered_files

    def process_files_for_all_cryptos(self, start_date: date, end_date: date, stop_event: threading.Event = None) -> Dict[str, ProcessingResult]:
        stop_event = stop_event or threading.Event()
        logger.info(f"Starting parallel processing for all cryptocurrencies with {self.max_workers or 'default'} workers.")
        results = {}

        try:
            logger.debug(f"DataProcessor.data_dir: {self.data_dir}")
            crypto_dirs = [d for d in os.listdir(self.data_dir) if os.path.isdir(os.path.join(self.data_dir, d)) and d != "aggregated"]
            if not crypto_dirs:
                logger.warning("No cryptocurrency directories found for processing.")
                return results

            logger.debug(f"Cryptocurrency directories found: {crypto_dirs}")
            with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                logger.debug("ProcessPoolExecutor created.")
                # Pass necessary arguments explicitly to the static method
                future_to_crypto = {
                    executor.submit(
                        DataProcessor._process_single_crypto_task,
                        crypto,
                        start_date,
                        end_date,
                        self.data_dir,
                        None # db_service will be re-initialized in the new process
                    ): crypto for crypto in crypto_dirs
                }
                logger.debug(f"Submitted {len(future_to_crypto)} tasks to ProcessPoolExecutor.")
                for future in concurrent.futures.as_completed(future_to_crypto):
                    if stop_event.is_set():
                        break
                    crypto_symbol = future_to_crypto[future]
                    try:
                        results[crypto_symbol] = future.result()
                    except Exception as exc:
                        logger.error(f"Error processing {crypto_symbol} in parallel: {type(exc).__name__}: {exc}", exc_info=True)
                        results[crypto_symbol] = ProcessingResult(False, 0, 0, [str(exc)], 0)
            return results
        except Exception as e:
            logger.error(f"Error during parallel processing setup: {type(e).__name__}: {e}", exc_info=True)
            return results
