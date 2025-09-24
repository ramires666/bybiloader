"""
Cryptocurrency data processing module.

This module provides functionality for processing and aggregating cryptocurrency trade data.
"""

from .processor import DataProcessor
from .aggregation import DataAggregator

__all__ = ['DataProcessor', 'DataAggregator']