"""
Logging utilities for the bot
"""
import logging
import sys
from datetime import datetime
from pathlib import Path


class BotLogger:
    """Custom logger for the bot"""
    
    def __init__(self, name: str = "RealEstateBot"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        # Create logs directory if it doesn't exist
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # File handler
        log_file = log_dir / f"bot_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
    
    def user_action(self, user_id: int, action: str):
        """Log user action"""
        self.info(f"👤 User {user_id} | {action}")
    
    def function_call(self, user_id: int, function: str, args: dict):
        """Log function call"""
        self.info(f"🔧 User {user_id} | Function: {function} | Args: {args}")
    
    def media_sent(self, user_id: int, media_type: str, count: int):
        """Log media sent"""
        self.info(f"📸 User {user_id} | Sent {count} {media_type}")
    
    def search_performed(self, user_id: int, results_count: int, criteria: dict):
        """Log search performed"""
        self.info(f"🔍 User {user_id} | Found {results_count} results | Criteria: {criteria}")


# Singleton instance
logger = BotLogger()