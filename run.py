#!/usr/bin/env python3
"""
Cryptocurrency Data Processing Application - Startup Script

This script provides a simple way to start the cryptocurrency data processing application
with various options.
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.main import main as run_main_app
from app.manager import ApplicationManager
from config.config import (
    DEFAULT_DOWNLOAD_THREADS, DATA_DIR, BASE_URL, 
    DATABASE_URL, LOG_LEVEL, LOG_FORMAT, DEFAULT_DATA_RETENTION_DAYS
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)


def run_web_ui():
    """Run the web UI component."""
    logger.info("Starting web UI component")
    
    # Import here to avoid circular imports
    from app.web.main import app as web_app
    
    # Run the Flask application
    web_app.run(host="0.0.0.0", port=5000, debug=True)


def run_manager():
    """Run the application manager with background scheduler."""
    logger.info("Starting application manager with background scheduler")
    
    # Create configuration
    config = {
        'data_dir': DATA_DIR,
        'database_url': DATABASE_URL,
        'base_url': BASE_URL,
        'threads': DEFAULT_DOWNLOAD_THREADS
    }
    
    # Create and initialize application manager
    app_manager = ApplicationManager(config)
    if not app_manager.initialize():
        logger.error("Failed to initialize application manager")
        sys.exit(1)
    
    # Start the application manager
    if not app_manager.start():
        logger.error("Failed to start application manager")
        sys.exit(1)
    
    logger.info("Application manager started successfully")
    logger.info("Press Ctrl+C to stop")
    
    try:
        # Keep the main thread alive
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping application manager")
        app_manager.stop()


def run_docker_compose():
    """Run the application using Docker Compose."""
    logger.info("Starting application using Docker Compose")
    
    import subprocess
    
    try:
        # Run docker-compose up
        subprocess.run(["docker-compose", "up", "-d"], check=True)
        logger.info("Docker Compose started successfully")
        logger.info("Web UI available at http://localhost:5000")
        
        # Show logs
        subprocess.run(["docker-compose", "logs", "-f"], check=False)
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to start Docker Compose: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Stopping Docker Compose")
        subprocess.run(["docker-compose", "down"], check=False)


def run_tests():
    """Run the test suite."""
    logger.info("Running test suite")
    
    import subprocess
    
    try:
        # Run pytest
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/", "-v"],
            check=True
        )
        logger.info("All tests passed")
    except subprocess.CalledProcessError as e:
        logger.error(f"Tests failed: {e}")
        sys.exit(1)


def main():
    """Main entry point for the startup script."""
    parser = argparse.ArgumentParser(
        description='Cryptocurrency Data Processing Application - Startup Script'
    )
    
    parser.add_argument(
        'mode',
        choices=['web', 'manager', 'docker', 'tests', 'cli'],
        help='Mode to run the application in'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set log level based on verbose flag
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")
    
    try:
        if args.mode == 'web':
            run_web_ui()
        elif args.mode == 'manager':
            run_manager()
        elif args.mode == 'docker':
            run_docker_compose()
        elif args.mode == 'tests':
            run_tests()
        elif args.mode == 'cli':
            # Pass all remaining arguments to the main CLI app
            sys.argv = [sys.argv[0]] + sys.argv[2:]
            run_main_app()
        else:
            parser.print_help()
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()