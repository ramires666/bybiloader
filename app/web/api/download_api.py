"""
API routes for data downloads.
"""
import logging
from datetime import datetime
from flask import Blueprint, jsonify, request
from app.web.services.download_service import DownloadService

logger = logging.getLogger(__name__)

download_api_bp = Blueprint('download_api', __name__)



def create_download_api_blueprint(service: DownloadService) -> Blueprint:
    global download_service
    download_service = service
    return download_api_bp

@download_api_bp.route('/download', methods=['POST'])
def trigger_data_download():
    try:
        data = request.get_json() or {}
        symbol = data.get('symbol')
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None
        
        if start_date and end_date and start_date > end_date:
            return jsonify({'status': 'error', 'error': {'code': 'INVALID_REQUEST', 'message': 'start_date must be before or equal to end_date'}}), 400
        
        result = download_service.trigger_data_download(symbol, start_date, end_date)
        return jsonify({'status': 'success' if result['success'] else 'error', 'data': result})
    except Exception as e:
        logger.error(f"Error triggering data download: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to trigger data download'}}), 500

@download_api_bp.route('/download/progress', methods=['GET'])
def get_download_progress():
    try:
        progress = download_service.get_download_progress()
        return jsonify({'status': 'success', 'data': progress})
    except Exception as e:
        logger.error(f"Error getting download progress: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to get download progress'}}), 500
