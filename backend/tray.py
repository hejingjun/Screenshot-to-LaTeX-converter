"""
System tray icon using pystray
"""

import os
import sys
import pystray
from PIL import Image

from shared import resource_path, log

_icon = None


def start_tray(window_ref, on_quit_callback=None):
    """
    Start system tray icon in current thread (should be a daemon thread).
    window_ref: pywebview window object
    """
    global _icon

    icon_path = resource_path('icon.png')
    if os.path.exists(icon_path):
        image = Image.open(icon_path)
    else:
        image = Image.new('RGB', (64, 64), (80, 60, 160))

    def on_show(icon, item):
        try:
            window_ref.show()
        except Exception:
            pass

    def on_quit(icon, item):
        icon.stop()
        if on_quit_callback:
            on_quit_callback()

    menu = pystray.Menu(
        pystray.MenuItem("Show Window", on_show, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", on_quit),
    )

    _icon = pystray.Icon("LatexOCR", image, "LaTeX OCR", menu)
    log.info("System tray started")
    _icon.run()


def stop_tray():
    global _icon
    if _icon:
        _icon.stop()
