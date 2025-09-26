import unittest
import os
import tempfile
import shutil
import gzip
from unittest.mock import patch

from app.downloader.validator import FileValidator

class TestFileValidator(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.validator = FileValidator()

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def _create_dummy_file(self, filename, content, is_gzip=False):
        filepath = os.path.join(self.test_dir, filename)
        if is_gzip:
            with gzip.open(filepath, 'wb') as f:
                f.write(content)
        else:
            with open(filepath, 'wb') as f:
                f.write(content)
        return filepath

    def test_validate_integrity_file_does_not_exist(self):
        self.assertFalse(self.validator.validate_integrity("non_existent_file.txt"))

    def test_validate_integrity_size_mismatch(self):
        filepath = self._create_dummy_file("test.txt", b"12345")
        self.assertFalse(self.validator.validate_integrity(filepath, expected_size=10))

    def test_validate_integrity_size_match(self):
        filepath = self._create_dummy_file("test.txt", b"12345")
        self.assertTrue(self.validator.validate_integrity(filepath, expected_size=5))

    def test_validate_integrity_gzip_valid(self):
        filepath = self._create_dummy_file("test.csv.gz", b"col1,col2\n1,2", is_gzip=True)
        self.assertTrue(self.validator.validate_integrity(filepath))

    def test_validate_integrity_gzip_corrupt(self):
        filepath = os.path.join(self.test_dir, "corrupt.csv.gz")
        with open(filepath, 'wb') as f:
            f.write(b"this is not a valid gzip file")
        self.assertFalse(self.validator.validate_integrity(filepath))

    def test_cleanup_corrupt_file_exists(self):
        filepath = self._create_dummy_file("corrupt.txt", b"corrupt data")
        self.assertTrue(os.path.exists(filepath))
        self.validator.cleanup_corrupt_file(filepath)
        self.assertFalse(os.path.exists(filepath))

    def test_cleanup_corrupt_file_with_tmp(self):
        filepath = self._create_dummy_file("corrupt.txt", b"corrupt data")
        temp_filepath = self._create_dummy_file("corrupt.txt.tmp", b"temp data")
        
        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(os.path.exists(temp_filepath))

        self.validator.cleanup_corrupt_file(filepath)

        self.assertFalse(os.path.exists(filepath))
        self.assertFalse(os.path.exists(temp_filepath))

    def test_cleanup_corrupt_file_non_existent(self):
        # Should not raise an error if file doesn't exist
        self.validator.cleanup_corrupt_file("non_existent_file.txt")
        self.assertFalse(os.path.exists("non_existent_file.txt"))

if __name__ == '__main__':
    unittest.main()