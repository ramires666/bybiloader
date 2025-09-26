#!/usr/bin/env python3
"""
Cryptocurrency Data Processing Application - Main Entry Point

This script provides a command-line interface for the cryptocurrency data processing application
with options to run individual components or the complete pipeline.
"""

import logging
import sys
import os

from config.config import LOG_LEVEL, LOG_FORMAT, LOG_FILE
from app.manager import ApplicationManager
from app.cli.parser import ArgParser
from app.cli.runner import CliRunner

# Configure logging
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),  # Console handler
        logging.FileHandler(LOG_FILE)  # File handler
    ]
)
logger = logging.getLogger(__name__)

def main():
    """Main entry point for the cryptocurrency data processing application."""
    arg_parser = ArgParser()
    args = arg_parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    config = arg_parser.get_config_from_args(args)
    
    try:
        app_manager = ApplicationManager(config)
        if not app_manager.initialize():
            logger.error("Failed to initialize application")
            sys.exit(1)
        
        cli_runner = CliRunner(app_manager)

        success = False
        if args.download_only:
            success = cli_runner.run_downloader(args.crypto, args.start_date, args.end_date)
        elif args.process_only:
            success = cli_runner.run_processor(args.crypto, args.start_date, args.end_date)
        elif args.storage_only:
            success = cli_runner.run_storage(args.crypto)
        elif args.web_only:
            cli_runner.run_web_ui(args.host, args.port)
            return  # Web UI is blocking
        else:
            success = cli_runner.run_full_pipeline(args.crypto, args.start_date, args.end_date)
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
