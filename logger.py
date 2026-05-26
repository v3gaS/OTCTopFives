import logging
import os
from logging.handlers import RotatingFileHandler

# Global logger variable
logger = None

def setup_logger():
    global logger
    if logger is not None:
        return logger

    # Get the directory of the main script
    main_script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Create _logs directory relative to the main script
    log_dir = os.path.join(main_script_dir, '_logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # Set up logging configuration
    log_file = os.path.join(log_dir, 'otc_bot.log')
    
    logger = logging.getLogger('otc_bot')
    if not logger.handlers:  # Only add handlers if they don't exist
        logger.setLevel(logging.DEBUG)
        
        # Create a rotating file handler
        file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=5)
        file_handler.setLevel(logging.DEBUG)
        
        # Create a console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Create a formatter and add it to the handlers
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add the handlers to the logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger

# Use these functions to log messages
def info(message):
    setup_logger().info(message)

def error(message):
    setup_logger().error(message)

def debug(message):
    setup_logger().debug(message)

def warning(message):
    setup_logger().warning(message)
