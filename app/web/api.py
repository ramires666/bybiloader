"""
API routes for the cryptocurrency data processing application.

This module provides RESTful API endpoints for accessing cryptocurrency data,
triggering downloads, and managing application settings.
"""

import logging
from datetime import datetime, date
from flask import Blueprint, jsonify, request

from .service import WebService

logger = logging.getLogger(__name__)

# Create blueprint
api_bp = Blueprint('api', __name__)

# Initialize web service
web_service = WebService()


@api_bp.route('/coins', methods=['GET'])
def get_available_cryptocurrencies():
    """
    Get a list of available cryptocurrencies.
    
    Returns:
        JSON response with list of cryptocurrency symbols
    """
    try:
        logger.info("API endpoint /api/coins called")
        symbols = web_service.get_available_cryptocurrencies()
        logger.info(f"Returning {len(symbols)} cryptocurrency symbols: {symbols}")
        return jsonify({
            'status': 'success',
            'data': symbols
        })
    except Exception as e:
        logger.error(f"Error getting available cryptocurrencies: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve available cryptocurrencies'
            }
        }), 500


@api_bp.route('/download', methods=['POST'])
def trigger_data_download():
    """
    Trigger data download for specific cryptocurrencies.
    
    Request Body:
        {
            "symbol": "BTCUSDT",  # Optional, if not provided downloads all
            "start_date": "2022-01-01",  # Optional, start date for filtering files
            "end_date": "2022-12-31"  # Optional, end date for filtering files
        }
    
    Returns:
        JSON response with download status
    """
    try:
        data = request.get_json() or {}
        symbol = data.get('symbol')
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        
        # Parse date strings if provided
        start_date = None
        end_date = None
        
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid start_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid end_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        # Validate date range if both dates are provided
        if start_date and end_date and start_date > end_date:
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'start_date must be before or equal to end_date'
                }
            }), 400
        
        result = web_service.trigger_data_download(symbol, start_date, end_date)
        
        return jsonify({
            'status': 'success' if result['success'] else 'error',
            'data': result
        })
    except Exception as e:
        logger.error(f"Error triggering data download: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to trigger data download'
            }
        }), 500



@api_bp.route('/download/<symbol>', methods=['GET'])
def trigger_data_download_for_symbol(symbol):
    """
    Trigger data download for a specific cryptocurrency with optional date range.
    
    Path Parameters:
        symbol (required): Cryptocurrency symbol
    
    Query Parameters:
        start_date (optional): Start date for filtering files in YYYY-MM-DD format
        end_date (optional): End date for filtering files in YYYY-MM-DD format
    
    Returns:
        JSON response with download status
    """
    try:
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        
        # Parse date strings if provided
        start_date = None
        end_date = None
        
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid start_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid end_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        # Validate date range if both dates are provided
        if start_date and end_date and start_date > end_date:
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'start_date must be before or equal to end_date'
                }
            }), 400
        
        result = web_service.trigger_data_download(symbol, start_date, end_date)
        
        return jsonify({
            'status': 'success' if result['success'] else 'error',
            'data': result
        })
    except Exception as e:
        logger.error(f"Error triggering data download for symbol {symbol}: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to trigger data download'
            }
        }), 500


@api_bp.route('/download/progress', methods=['GET'])
def get_download_progress():
    """
    Get the current download progress.
    
    Returns:
        JSON response with download progress information
    """
    try:
        progress = web_service.get_download_progress()
        
        return jsonify({
            'status': 'success',
            'data': progress
        })
    except Exception as e:
        logger.error(f"Error getting download progress: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to get download progress'
            }
        }), 500


@api_bp.route('/trades', methods=['GET'])
def get_raw_trade_data():
    """
    Get raw trade data by symbol and time range.
    
    Query Parameters:
        symbol (required): Cryptocurrency symbol
        start_time (required): Start timestamp (ISO format)
        end_time (required): End timestamp (ISO format)
        limit (optional): Maximum number of records to return
    
    Returns:
        JSON response with raw trade data
    """
    try:
        # Get query parameters
        symbol = request.args.get('symbol')
        start_time_str = request.args.get('start_time')
        end_time_str = request.args.get('end_time')
        limit_str = request.args.get('limit')
        
        # Validate required parameters
        if not all([symbol, start_time_str, end_time_str]):
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'Missing required parameters: symbol, start_time, end_time'
                }
            }), 400
        
        # Parse timestamps
        try:
            start_time = datetime.fromisoformat(start_time_str)
            end_time = datetime.fromisoformat(end_time_str)
        except ValueError:
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'Invalid timestamp format. Use ISO format (YYYY-MM-DDTHH:MM:SS)'
                }
            }), 400
        
        # Parse limit
        limit = None
        if limit_str:
            try:
                limit = int(limit_str)
                if limit <= 0:
                    return jsonify({
                        'status': 'error',
                        'error': {
                            'code': 'INVALID_REQUEST',
                            'message': 'Limit must be a positive integer'
                        }
                    }), 400
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid limit format. Must be an integer'
                    }
                }), 400
        
        # Get data
        trades = web_service.get_raw_trade_data(symbol, start_time, end_time, limit)
        
        return jsonify({
            'status': 'success',
            'data': trades,
            'count': len(trades)
        })
    except Exception as e:
        logger.error(f"Error getting raw trade data: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve raw trade data'
            }
        }), 500


@api_bp.route('/aggregates', methods=['GET'])
def get_aggregated_data():
    """
    Get aggregated minute-level data by symbol and time range.
    
    Query Parameters:
        symbol (required): Cryptocurrency symbol
        start_time (required): Start timestamp (ISO format)
        end_time (required): End timestamp (ISO format)
        limit (optional): Maximum number of records to return
    
    Returns:
        JSON response with aggregated data
    """
    try:
        # Get query parameters
        symbol = request.args.get('symbol')
        start_time_str = request.args.get('start_time')
        end_time_str = request.args.get('end_time')
        limit_str = request.args.get('limit')
        
        # Validate required parameters
        if not all([symbol, start_time_str, end_time_str]):
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'Missing required parameters: symbol, start_time, end_time'
                }
            }), 400
        
        # Parse timestamps
        try:
            start_time = datetime.fromisoformat(start_time_str)
            end_time = datetime.fromisoformat(end_time_str)
        except ValueError:
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'Invalid timestamp format. Use ISO format (YYYY-MM-DDTHH:MM:SS)'
                }
            }), 400
        
        # Parse limit
        limit = None
        if limit_str:
            try:
                limit = int(limit_str)
                if limit <= 0:
                    return jsonify({
                        'status': 'error',
                        'error': {
                            'code': 'INVALID_REQUEST',
                            'message': 'Limit must be a positive integer'
                        }
                    }), 400
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid limit format. Must be an integer'
                    }
                }), 400
        
        # Get data
        aggregates = web_service.get_aggregated_data(symbol, start_time, end_time, limit)
        
        return jsonify({
            'status': 'success',
            'data': aggregates,
            'count': len(aggregates)
        })
    except Exception as e:
        logger.error(f"Error getting aggregated data: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve aggregated data'
            }
        }), 500


@api_bp.route('/statistics', methods=['GET'])
def get_application_statistics():
    """
    Get application statistics.
    
    Returns:
        JSON response with application statistics
    """
    try:
        statistics = web_service.get_data_statistics()
        
        return jsonify({
            'status': 'success',
            'data': statistics
        })
    except Exception as e:
        logger.error(f"Error getting application statistics: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve application statistics'
            }
        }), 500


@api_bp.route('/settings', methods=['GET'])
def get_application_settings():
    """
    Get current application settings.
    
    Returns:
        JSON response with current settings
    """
    try:
        settings = web_service.get_current_settings()
        
        return jsonify({
            'status': 'success',
            'data': settings
        })
    except Exception as e:
        logger.error(f"Error getting application settings: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve application settings'
            }
        }), 500


@api_bp.route('/settings', methods=['POST'])
def update_application_settings():
    """
    Update application settings.
    
    Request Body:
        {
            "download_threads": 10,
            "data_retention_days": 30,
            "download_start_date": "2022-01-01",
            "download_end_date": "2022-12-31"
        }
    
    Returns:
        JSON response with update status
    """
    try:
        data = request.get_json() or {}
        
        # Validate input
        if not isinstance(data, dict):
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INVALID_REQUEST',
                    'message': 'Request body must be a JSON object'
                }
            }), 400
        
        # Validate date format if provided
        if 'download_start_date' in data and data['download_start_date']:
            try:
                # Try to parse the date to validate format
                datetime.strptime(data['download_start_date'], "%Y-%m-%d")
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid download_start_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        if 'download_end_date' in data and data['download_end_date']:
            try:
                # Try to parse the date to validate format
                datetime.strptime(data['download_end_date'], "%Y-%m-%d")
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'error': {
                        'code': 'INVALID_REQUEST',
                        'message': 'Invalid download_end_date format. Use YYYY-MM-DD format'
                    }
                }), 400
        
        # Validate date range if both dates are provided
        if ('download_start_date' in data and data['download_start_date'] and
            'download_end_date' in data and data['download_end_date']):
            try:
                start_date = datetime.strptime(data['download_start_date'], "%Y-%m-%d").date()
                end_date = datetime.strptime(data['download_end_date'], "%Y-%m-%d").date()
                
                if start_date > end_date:
                    return jsonify({
                        'status': 'error',
                        'error': {
                            'code': 'INVALID_REQUEST',
                            'message': 'download_start_date must be before or equal to download_end_date'
                        }
                    }), 400
            except ValueError:
                # This should have been caught above, but just in case
                pass
        
        # Update settings
        result = web_service.update_settings(data)
        
        return jsonify({
            'status': 'success' if result['success'] else 'error',
            'data': result
        })
    except Exception as e:
        logger.error(f"Error updating application settings: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to update application settings'
            }
        }), 500