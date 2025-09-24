"""
Main entry point for the web interface of the cryptocurrency data processing application.
"""

import os
import logging
from flask import Flask, render_template, jsonify, request
from flask_cors import CORS

from . import create_app
from .service import WebService
from config.config import DATABASE_URL, LOG_LEVEL, LOG_FORMAT, LOG_FILE

# Configure logging
import os

# Ensure logs directory exists
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

# Configure logging with both console and file handlers
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),  # Console handler
        logging.FileHandler(LOG_FILE)  # File handler
    ]
)
logger = logging.getLogger(__name__)

# Initialize the Flask application
app = create_app()

# Initialize the web service
web_service = WebService(database_url=DATABASE_URL)

# Configure routes
@app.route('/')
def index():
    """
    Render the main dashboard page.
    
    Returns:
        Rendered HTML template for the index page
    """
    return render_template('index.html')

@app.route('/data')
def data():
    """
    Render the data visualization page.
    
    Returns:
        Rendered HTML template for the data page
    """
    return render_template('data.html')

@app.route('/settings')
def settings():
    """
    Render the settings page.
    
    Returns:
        Rendered HTML template for the settings page
    """
    return render_template('settings.html')

@app.errorhandler(404)
def not_found(error):
    """
    Handle 404 errors.
    
    Args:
        error: The error object
        
    Returns:
        JSON response with error details
    """
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """
    Handle 500 errors.
    
    Args:
        error: The error object
        
    Returns:
        JSON response with error details
    """
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Initialize the database
    web_service.initialize_database()
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)