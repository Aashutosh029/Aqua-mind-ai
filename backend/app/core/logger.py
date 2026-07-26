import logging
import sys
from datetime import datetime
from pathlib import Path

# Determine the root directory of the backend (two levels up from core)
BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = BACKEND_ROOT / "logs"

# Ensure logs directory exists
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Define the log filename based on current timestamp
# Format changed to MM_DD_YYYY_HH_MM_SS.log
LOG_FILENAME = datetime.now().strftime("%m_%d_%Y_%H_%M_%S.log")
LOG_FILE_PATH = LOGS_DIR / LOG_FILENAME

# Define log format
LOG_FORMAT = "[%(asctime)s] %(lineno)d %(name)s - %(levelname)s - %(message)s"

def _setup_logging() -> None:
    """
    Sets up logging while preventing duplicate handlers upon application reload.
    """
    root_logger = logging.getLogger()
    
    # Check if handlers already exist to prevent duplication during reload
    if not root_logger.handlers:
        root_logger.setLevel(logging.INFO)
        formatter = logging.Formatter(LOG_FORMAT)
        
        # File Handler (UTF-8)
        file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        # Stream Handler (stdout)
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        root_logger.addHandler(stream_handler)

# Initialize logging immediately
_setup_logging()

# Provide a generic reusable logger
logger = logging.getLogger("aquamind")

def get_logger(name: str) -> logging.Logger:
    """Utility to get a child logger."""
    return logging.getLogger(name)

# Ensure logging module and instances are easily importable
__all__ = ["logging", "logger", "get_logger"]
