"""
Web module for the cryptocurrency data processing application.

This module provides a web interface for accessing and visualizing cryptocurrency data.
"""

from flask import Flask
from flask_cors import CORS

def create_app(config=None):
    """
    Create and configure the Flask application.
    
    Args:
        config: Configuration object or dictionary
        
    Returns:
        Configured Flask application
    """
    app = Flask(__name__, 
                static_folder='static',
                template_folder='templates')
    
    # Enable CORS for local development
    CORS(app)
    
    # Default configuration
    app.config.update({
        'SECRET_KEY': 'dev-secret-key-change-in-production',
        'DEBUG': True
    })
    
    # Apply provided configuration
    if config:
        app.config.update(config)
    
    # Register blueprints
    from .api import api_bp
    from .logs_api import logs_api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(logs_api_bp, url_prefix='/api')
    
    return app