"""
Logs API routes for the cryptocurrency data processing application.

This module provides API endpoints for accessing application logs.
"""

import logging
from flask import Blueprint, jsonify, request

from config.config import LOG_FILE
import os

logger = logging.getLogger(__name__)

# Create blueprint
logs_api_bp = Blueprint('logs_api', __name__)


@logs_api_bp.route('/logs', methods=['GET'])
def get_recent_logs():
    """
    Get recent logs from the application log file.

    Query Parameters:
        lines (optional): Number of lines to return (default: 100, max: 1000)

    Returns:
        JSON response with recent log lines
    """
    try:
        # Get number of lines parameter
        lines_param = request.args.get('lines', '100')
        try:
            num_lines = int(lines_param)
            if num_lines <= 0:
                num_lines = 100
            elif num_lines > 1000:
                num_lines = 1000
        except ValueError:
            num_lines = 100

        # Check if log file exists
        if not os.path.exists(LOG_FILE):
            return jsonify({
                'status': 'success',
                'data': [],
                'message': 'Log file does not exist yet'
            })

        # Read the last N lines from the log file
        try:
            with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
                # Read all lines and get the last N
                all_lines = f.readlines()
                recent_lines = all_lines[-num_lines:] if len(all_lines) > num_lines else all_lines

                # Clean up the lines (strip whitespace)
                recent_lines = [line.strip() for line in recent_lines if line.strip()]

        except Exception as e:
            logger.error(f"Error reading log file: {str(e)}")
            return jsonify({
                'status': 'error',
                'error': {
                    'code': 'INTERNAL_ERROR',
                    'message': 'Failed to read log file'
                }
            }), 500

        return jsonify({
            'status': 'success',
            'data': recent_lines,
            'count': len(recent_lines)
        })
    except Exception as e:
        logger.error(f"Error getting recent logs: {str(e)}")
        return jsonify({
            'status': 'error',
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': 'Failed to retrieve recent logs'
            }
        }), 500