"""
API routes for application settings and statistics.
"""
import logging
from flask import Blueprint, jsonify, request
from app.web.services.settings_service import SettingsService
from app.web.services.data_service import DataService

logger = logging.getLogger(__name__)

settings_api_bp = Blueprint('settings_api', __name__)



def create_settings_api_blueprint(settings_svc: SettingsService, data_svc: DataService) -> Blueprint:
    global settings_service, data_service
    settings_service = settings_svc
    data_service = data_svc
    return settings_api_bp

@settings_api_bp.route('/statistics', methods=['GET'])
def get_application_statistics():
    try:
        statistics = data_service.get_data_statistics()
        return jsonify({'status': 'success', 'data': statistics})
    except Exception as e:
        logger.error(f"Error getting application statistics: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to retrieve application statistics'}}), 500

@settings_api_bp.route('/settings', methods=['GET'])
def get_application_settings():
    try:
        settings = settings_service.get_current_settings()
        return jsonify({'status': 'success', 'data': settings})
    except Exception as e:
        logger.error(f"Error getting application settings: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to retrieve application settings'}}), 500

@settings_api_bp.route('/settings', methods=['POST'])
def update_application_settings():
    try:
        data = request.get_json()
        if data is None or not isinstance(data, dict):
            return jsonify({'status': 'error', 'error': {'code': 'INVALID_REQUEST', 'message': 'Request body must be a JSON object'}}), 400
        
        result = settings_service.update_settings(data)
        return jsonify({'status': 'success' if result['success'] else 'error', 'data': result})
    except Exception as e:
        logger.error(f"Error updating application settings: {str(e)}")
        return jsonify({'status': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'Failed to update application settings'}}), 500
