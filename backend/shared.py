"""
Shared utilities — logging, resource path resolution.
Import this first in all backend modules to ensure logging is configured.
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler


def _init_logging():
    log_file = os.path.join(os.path.abspath('.'), 'latex-ocr.log')
    if hasattr(sys, '_MEIPASS'):
        exe_dir = os.path.dirname(sys.executable)
        log_file = os.path.join(exe_dir, 'latex-ocr.log')

    handler = RotatingFileHandler(
        log_file, encoding='utf-8', maxBytes=10 * 1024 * 1024, backupCount=3
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    ))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not root.handlers:
        root.addHandler(handler)


def resource_path(relative_path: str) -> str:
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath('.'), relative_path)


_init_logging()
log = logging.getLogger("latex-ocr")
