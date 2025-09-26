"""
Parser for raw trade data.
"""
import logging
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Union, List
from app.models import RawTradeData
from app.utils import validate_timestamp_format, convert_to_datetime

logger = logging.getLogger(__name__)

def handle_missing_data(data: Dict[str, Any]) -> Dict[str, Any]:
    processed_data = data.copy()
    required_fields = {
        'timestamp': None, 'symbol': '', 'side': '', 'size': 0.0, 'price': 0.0,
        'tickDirection': '', 'grossValue': 0.0, 'homeNotional': 0.0, 'foreignNotional': 0.0
    }
    for field, default_value in required_fields.items():
        if field not in processed_data or processed_data[field] is None:
            processed_data[field] = default_value
    
    # Convert numeric fields
    for field in ['size', 'price', 'grossValue', 'homeNotional', 'foreignNotional']:
        if field in processed_data:
            try:
                processed_data[field] = float(processed_data[field])
            except (ValueError, TypeError):
                processed_data[field] = 0.0
                logger.warning(f"Invalid {field} value: {data.get(field)}, replaced with 0.0")
    
    # Normalize side field
    if 'side' in processed_data and processed_data['side']:
        processed_data['side'] = str(processed_data['side']).strip().title()
        if processed_data['side'] not in ['Buy', 'Sell']:
            processed_data['side'] = ''
            logger.warning(f"Invalid side value: {data.get('side')}, replaced with empty string")
    
    return processed_data

def camel_to_snake(name: str) -> str:
    import re
    name = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    return name.lower()

class TradeParser:
    """Parses raw CSV data into structured trade data objects."""

    def parse_csv_data(self, csv_data: List[Dict]) -> List[RawTradeData]:
        if not csv_data:
            logger.warning("Empty CSV data provided")
            return []
        
        try:
            logger.info(f"Parsing {len(csv_data)} CSV records")
            raw_trades = []
            error_count = 0
            
            for row in csv_data:
                try:
                    processed_row = handle_missing_data(row)
                    processed_row = {camel_to_snake(k): v for k, v in processed_row.items()}

                    if not validate_timestamp_format(processed_row.get('timestamp', '')):
                        logger.warning(f"Invalid timestamp format in row: {processed_row}")
                        error_count += 1
                        continue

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