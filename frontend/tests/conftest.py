"""
Pytest configuration for frontend test suite.
Appends frontend directory to sys.path for app package imports.
"""

import sys
from pathlib import Path

frontend_dir = Path(__file__).resolve().parent.parent
if str(frontend_dir) not in sys.path:
    sys.path.insert(0, str(frontend_dir))
