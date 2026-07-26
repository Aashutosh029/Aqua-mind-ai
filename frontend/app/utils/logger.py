"""
Centralized Logging Utility for AquaMind AI Frontend.
Provides console and file logging with custom formatting and singleton access.
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from app.config.settings import settings


class AppLogger:
    """
    Logger orchestrator that configures and retrieves standard application loggers.
    """
    _initialized = False

    @classmethod
    def setup(cls) -> None:
        """
        Initializes global logging config with stdout console and rotating file outputs.
        """
        if cls._initialized:
            return

        log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s - %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)

        # Clear existing handlers
        root_logger.handlers = []

        # 1. Console Handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

        # 2. Rotating File Handler (if config specifies a path)
        if settings.LOG_FILE_PATH:
            try:
                log_dir = os.path.dirname(settings.LOG_FILE_PATH)
                if log_dir and not os.path.exists(log_dir):
                    os.makedirs(log_dir, exist_ok=True)

                file_handler = RotatingFileHandler(
                    settings.LOG_FILE_PATH,
                    maxBytes=5 * 1024 * 1024,  # 5 MB
                    backupCount=3,
                    encoding="utf-8"
                )
                file_handler.setLevel(log_level)
                file_handler.setFormatter(formatter)
                root_logger.addHandler(file_handler)
            except Exception as e:
                # Fallback to printing config errors to stdout
                print(f"Failed to initialize file logging handler: {e}")

        cls._initialized = True


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger instance with the requested namespace.
    
    Args:
        name: The namespace for the logger.
        
    Returns:
        logging.Logger: The configured logger instance.
    """
    # Ensure logging configurations are established
    AppLogger.setup()
    return logging.getLogger(name)
