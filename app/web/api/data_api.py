"""
API routes for accessing trade data.
"""
import logging
from datetime import datetime
from flask import Blueprint, jsonify, request
from app.web.services.data_service import DataService

logger = logging.getLogger(__name__)

data_api_bp = Blueprint('data_api', __name__)



def create_data_api_blueprint(service: DataService) -> Blueprint:
    global data_service
    data_service = service
    return data_api_bp

@data_api_bp.route('/trades', methods=['GET'])
def get_raw_trade_data():
    try:
        symbol = request.args.get('symbol')
        start_time_str = request.args.get('start_time')
        end_time_str = request.args.get('end_time')
        limit = request.args.get('limit', type=int)

        if not all([symbol, start_time_str, end_time_str]):
            return jsonify({'status': 'error', 'error': {'code': 'INVALID_REQUEST', 'message': 'Missing required parameters: symbol, start_time, end_time'}}), 400

        start_time = datetime.fromisoformat(start_time_str)
        end_time = datetime.fromisoformat(end_time_str)

        trades = data_service.get_raw_trade_data(symbol, start_time, end_time, limit)
        return jsonify({'status': 'success', 'data': trades, 'count': len(trades)})
    except Exception as e:
        logger.error(f"Error getting raw trade data: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to retrieve raw trade data'}}), 500

@data_api_bp.route('/aggregates', methods=['GET'])
def get_aggregated_data():
    try:
        symbol = request.args.get('symbol')
        start_time_str = request.args.get('start_time')
        end_time_str = request.args.get('end_time')
        limit = request.args.get('limit', type=int)

        if not all([symbol, start_time_str, end_time_str]):
            return jsonify({'status': 'error', 'error': {'code': 'INVALID_REQUEST', 'message': 'Missing required parameters: symbol, start_time, end_time'}}), 400

        start_time = datetime.fromisoformat(start_time_str)
        end_time = datetime.fromisoformat(end_time_str)

        aggregates = data_service.get_aggregated_data(symbol, start_time, end_time, limit)
        return jsonify({'status': 'success', 'data': aggregates, 'count': len(aggregates)})
    except Exception as e:
        logger.error(f"Error getting aggregated data: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to retrieve aggregated data'}}), 500

@data_api_bp.route('/coins', methods=['GET'])
def get_available_cryptocurrencies():
    try:
        symbols = data_service.get_available_cryptocurrencies()
        return jsonify({'status': 'success', 'data': symbols})
    except Exception as e:
        logger.error(f"Error getting available cryptocurrencies: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to retrieve available cryptocurrencies'}}), 500
