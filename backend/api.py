"""
pywebview.expose API bridge -- frontend calls Python via this class.
No HTTP, no FastAPI, pure in-process calls.
"""

import os
import sys
import json
import time
import logging
from pathlib import Path

import model_manager
from shared import resource_path, log

HISTORY_FILE = Path(resource_path('history.json'))
MAX_HISTORY = 5


class Api:
    """All methods here are exposed to JavaScript via pywebview.api.xxx()"""

    @staticmethod
    def _load_json(path: Path, default=None):
        try:
            if path.exists():
                return json.loads(path.read_text(encoding='utf-8'))
        except Exception as e:
            log.warning(f"Failed to parse {path.name}, using default: {e}")
        return default if default is not None else {}

    @staticmethod
    def _save_json(path: Path, data):
        try:
            tmp = path.with_suffix('.json.tmp')
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
            os.replace(tmp, path)
        except Exception as e:
            log.error(f"Save {path.name} failed: {e}")

    def __init__(self):
        self._history = Api._load_json(HISTORY_FILE, [])
        self._window = None

    def set_window(self, window):
        self._window = window

    # ── Model status ────────────────────────────────

    def get_model_status(self) -> str:
        if model_manager.is_ready():
            return 'ready'
        elif model_manager.is_loading():
            return 'loading'
        if model_manager.get_error() is not None:
            return 'error'
        return 'not_started'

    # ── Recognition ─────────────────────────────────

    def recognize_b64(self, image_b64: str) -> str:
        return model_manager.recognize(image_b64)

    # ── History ─────────────────────────────────────

    def get_history(self) -> list:
        return self._history

    def save_history(self, latex: str, image_b64: str) -> bool:
        entry = {
            'latex': latex,
            'image': image_b64,
            'time': time.strftime('%H:%M'),
        }
        self._history.insert(0, entry)
        self._history = self._history[:MAX_HISTORY]
        Api._save_json(HISTORY_FILE, self._history)
        return True

    def clear_history(self) -> bool:
        self._history = []
        Api._save_json(HISTORY_FILE, self._history)
        return True

    # ── Window control ──────────────────────────────

    def minimize_to_tray(self):
        if self._window:
            self._window.hide()

    def quit_app(self):
        from tray import stop_tray
        stop_tray()
        if self._window:
            self._window.destroy()
        logging.shutdown()
        sys.exit(0)
