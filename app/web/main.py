"""
Main entry point for the web interface of the cryptocurrency data processing application.
"""

import os
import logging
from flask import Flask, render_template, jsonify
from flask_cors import CORS

from app.manager import ApplicationManager
from app.web.api.job_api import create_job_api_blueprint
from app.web.api.download_api import create_download_api_blueprint
from app.web.api.data_api import create_data_api_blueprint
from app.web.api.settings_api import create_settings_api_blueprint
from app.web.logs_api import logs_bp
from config.config import LOG_LEVEL, LOG_FORMAT, LOG_FILE

def create_app(manager: ApplicationManager) -> Flask:
    """
    Create and configure the Flask application.
    """
    app = Flask(__name__)
    CORS(app)  # Enable CORS for all routes

    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_FILE)
        ]
    )

    # Register blueprints
    job_bp = create_job_api_blueprint(manager.job_manager)
    download_bp = create_download_api_blueprint(manager.download_service)
    data_bp = create_data_api_blueprint(manager.data_service)
    settings_bp = create_settings_api_blueprint(manager.settings_service, manager.data_service)

    app.register_blueprint(job_bp, url_prefix='/api')
    app.register_blueprint(download_bp, url_prefix='/api')
    app.register_blueprint(data_bp, url_prefix='/api')
    app.register_blueprint(settings_bp, url_prefix='/api')
    app.register_blueprint(logs_bp)

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/data')
    def data():
        return render_template('data.html')

    @app.route('/settings')
    def settings():
        return render_template('settings.html')

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        logging.error(f"Internal server error: {error}", exc_info=True)
        return jsonify({'error': 'Internal server error'}), 500

    return app
