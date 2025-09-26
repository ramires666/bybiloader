import unittest
import os
import tempfile
import shutil
import gzip
import csv
from unittest.mock import patch

from app.processor.reader import CsvReader

class TestCsvReader(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.reader = CsvReader()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def _create_dummy_gzip_csv(self, filename, content_rows):
        filepath = os.path.join(self.test_dir, filename)
        with gzip.open(filepath, 'wt', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(content_rows)
        return filepath

    def test_read_and_decompress_success(self):
        filepath = self._create_dummy_gzip_csv("test.csv.gz", [
            ["timestamp", "symbol", "side", "size", "price", "trdMatchID", "RPI"],
            ["2023-01-01 10:00:00", "BTCUSDT", "Buy", "1.0", "100.0", "id1", "rpi1"],
            ["2023-01-01 10:00:01", "ETHUSDT", "Sell", "0.5", "2000.0", "id2", "rpi2"]
        ])
        
        data = self.reader.read_and_decompress(filepath)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['symbol'], "BTCUSDT")
        self.assertNotIn('trdMatchID', data[0])
        self.assertNotIn('RPI', data[0])
        self.assertEqual(data[1]['symbol'], "ETHUSDT")

    def test_read_and_decompress_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            self.reader.read_and_decompress("non_existent.csv.gz")

    def test_read_and_decompress_empty_file(self):
        filepath = self._create_dummy_gzip_csv("empty.csv.gz", [
            ["timestamp", "symbol", "side", "size", "price"]
        ])
        data = self.reader.read_and_decompress(filepath)
        self.assertEqual(len(data), 0)

    def test_read_and_decompress_corrupt_gzip(self):
        filepath = os.path.join(self.test_dir, "corrupt.csv.gz")
        with open(filepath, 'wb') as f:
            f.write(b"this is not a valid gzip file")
        
        with self.assertRaises(Exception): # gzip.BadGzipFile or OSError
            self.reader.read_and_decompress(filepath)

if __name__ == '__main__':
    unittest.main()