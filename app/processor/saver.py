"""
Saves processed data to files.
"""
import os
import logging
import pandas as pd
from typing import List
from app.models import MinuteTradeData

logger = logging.getLogger(__name__)

class ResultSaver:
    """Saves aggregated trade data to CSV files."""

    def __init__(self, output_dir: str):
        self.output_dir = os.path.join(output_dir, "aggregated")
        os.makedirs(self.output_dir, exist_ok=True)

    def save_aggregated_data(self, crypto_symbol: str, minute_data: List[MinuteTradeData]) -> bool:
        """Saves a list of MinuteTradeData objects to a CSV file."""
        if not minute_data:
            logger.warning(f"No aggregated data to save for {crypto_symbol}")
            return True

        output_file = os.path.join(self.output_dir, f"{crypto_symbol}_aggregated.csv")
        logger.info(f"Saving aggregated data for {crypto_symbol} to {output_file}")

        try:
            df = pd.DataFrame([md.to_dict() for md in minute_data])
            df.to_csv(output_file, index=False)
            logger.info(f"Successfully saved {len(minute_data)} aggregated records to {output_file}")
            return True
        except Exception as e:
            logger.error(f"Error saving aggregated data for {crypto_symbol}: {str(e)}")
            return False
