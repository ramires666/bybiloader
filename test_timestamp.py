#!/usr/bin/env python3
"""
Simple test script to verify timestamp validation fix.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.utils import validate_timestamp_format

def test_timestamp_validation():
    """Test the validate_timestamp_format function with various inputs."""

    # Test cases: (input, expected_result)
    test_cases = [
        # Valid Unix timestamps (integers)
        (1640995200, True),  # 2022-01-01 00:00:00 UTC
        (1641081600, True),  # 2022-01-02 00:00:00 UTC
        (1725148800, True),  # 2024-09-01 00:00:00 UTC

        # Valid Unix timestamps (strings)
        ("1640995200", True),
        ("1641081600", True),
        ("1725148800", True),

        # Invalid cases
        ("", False),  # Empty string
        (None, False),  # None
        ("invalid", False),  # Invalid string
        (999999999999999, False),  # Too large timestamp (year out of range)
        (-1, False),  # Negative timestamp
    ]

    print("Testing validate_timestamp_format function...")
    all_passed = True

    for i, (timestamp, expected) in enumerate(test_cases, 1):
        try:
            result = validate_timestamp_format(timestamp)
            if result == expected:
                print(f"✓ Test {i}: {timestamp} -> {result} (expected {expected})")
            else:
                print(f"✗ Test {i}: {timestamp} -> {result} (expected {expected})")
                all_passed = False
        except Exception as e:
            print(f"✗ Test {i}: {timestamp} -> Exception: {e}")
            all_passed = False

    return all_passed

if __name__ == "__main__":
    success = test_timestamp_validation()
    if success:
        print("\nAll tests passed! Timestamp validation is working correctly.")
        sys.exit(0)
    else:
        print("\nSome tests failed!")
        sys.exit(1)