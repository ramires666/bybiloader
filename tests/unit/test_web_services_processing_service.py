import unittest
from unittest.mock import patch, MagicMock, call
from datetime import date

from app.web.services.processing_service import ProcessingService
from app.processor.processor import DataProcessor
from app.models import ProcessingResult

class TestProcessingService(unittest.TestCase):

    def setUp(self):
        self.mock_processor = MagicMock(spec=DataProcessor)
        self.service = ProcessingService(self.mock_processor)

    def test_process_downloaded_data_single_symbol_success(self):
        self.mock_processor.process_files_for_crypto.return_value = ProcessingResult(True, 1, 100, [], 1.0)
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)

        result = self.service.process_downloaded_data("BTCUSDT", start_date=start, end_date=end)

        self.assertTrue(result)
        self.mock_processor.process_files_for_crypto.assert_called_once_with("BTCUSDT", start, end)
        self.mock_processor.process_files_for_all_cryptos.assert_not_called()

    def test_process_downloaded_data_single_symbol_failure(self):
        self.mock_processor.process_files_for_crypto.return_value = ProcessingResult(False, 0, 0, ["Error"], 0.0)
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)

        result = self.service.process_downloaded_data("BTCUSDT", start_date=start, end_date=end)

        self.assertFalse(result)
        self.mock_processor.process_files_for_crypto.assert_called_once_with("BTCUSDT", start, end)

    def test_process_downloaded_data_all_symbols_success(self):
        self.mock_processor.process_files_for_all_cryptos.return_value = {
            "BTCUSDT": ProcessingResult(True, 1, 100, [], 1.0),
            "ETHUSDT": ProcessingResult(True, 1, 200, [], 2.0)
        }
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)

        result = self.service.process_downloaded_data(start_date=start, end_date=end)

        self.assertTrue(result)
        self.mock_processor.process_files_for_all_cryptos.assert_called_once_with(start, end)
        self.mock_processor.process_files_for_crypto.assert_not_called()

    def test_process_downloaded_data_all_symbols_partial_failure(self):
        self.mock_processor.process_files_for_all_cryptos.return_value = {
            "BTCUSDT": ProcessingResult(True, 1, 100, [], 1.0),
            "ETHUSDT": ProcessingResult(False, 0, 0, ["Error"], 0.0)
        }
        start = date(2023, 1, 1)
        end = date(2023, 1, 2)

        result = self.service.process_downloaded_data(start_date=start, end_date=end)

        self.assertFalse(result)
        self.mock_processor.process_files_for_all_cryptos.assert_called_once_with(start, end)

    def test_process_downloaded_data_exception(self):
        self.mock_processor.process_files_for_crypto.side_effect = Exception("Processing error")

        result = self.service.process_downloaded_data("BTCUSDT")

        self.assertFalse(result)

if __name__ == '__main__':
    unittest.main()