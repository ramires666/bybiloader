import argparse
import logging
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.web.main import create_app
from app.manager import ApplicationManager
from config.config import LOG_LEVEL, LOG_FORMAT, DATA_DIR, DATABASE_URL, BASE_URL, DEFAULT_DOWNLOAD_THREADS

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)

def run_web_ui():
    logger.info("Starting web UI component")
    
    config = {
        'data_dir': DATA_DIR,
        'database_url': DATABASE_URL,
        'base_url': BASE_URL,
        'threads': DEFAULT_DOWNLOAD_THREADS,
        'processor_workers': os.cpu_count()
    }
    app_manager = ApplicationManager(config)
    if not app_manager.initialize():
        logger.error("Failed to initialize application manager")
        sys.exit(1)

    web_app = create_app(app_manager)
    web_app.run(host="0.0.0.0", port=5000, debug=True)

def run_manager():
    logger.info("Starting application manager with background scheduler")
    
    config = {
        'data_dir': DATA_DIR,
        'database_url': DATABASE_URL,
        'base_url': BASE_URL,
        'threads': DEFAULT_DOWNLOAD_THREADS
    }
    
    app_manager = ApplicationManager(config)
    if not app_manager.initialize():
        logger.error("Failed to initialize application manager")
        sys.exit(1)
    
    # The ApplicationManager no longer has a direct start/stop method for scheduler
    # The scheduler is managed by the JobManager within the ApplicationManager
    # For now, we'll just keep the process alive
    logger.info("Application manager initialized. Scheduler jobs will run in background.")
    logger.info("Press Ctrl+C to stop")
    
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping application manager")

def run_docker_compose():
    logger.info("Starting application using Docker Compose")
    
    import subprocess
    
    try:
        subprocess.run(["docker-compose", "up", "-d"], check=True)
        logger.info("Docker Compose started successfully")
        logger.info("Web UI available at http://localhost:5000")
        
        subprocess.run(["docker-compose", "logs", "-f"], check=False)
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to start Docker Compose: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Stopping Docker Compose")
        subprocess.run(["docker-compose", "down"], check=False)

def run_tests():
    logger.info("Running test suite")
    
    import subprocess
    
    try:
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/", "-v"],
            check=True
        )
        logger.info("All tests passed")
    except subprocess.CalledProcessError as e:
        logger.error(f"Tests failed: {e}")
        sys.exit(1)

def main():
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
            sys.argv = [sys.argv[0]] + sys.argv[2:]
            # Assuming app.main.py is the CLI entry point
            from app.main import main as cli_main
            cli_main()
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
