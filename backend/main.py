"""
LatexOCR Desktop -- Main entry point
pywebview (main thread) + pystray (daemon thread)
No FastAPI, no HTTP, pure local calls.
"""

import os
import sys
import logging
import threading
import multiprocessing

from shared import resource_path, log


def get_frontend_url():
    """Get frontend URL: Vite dev server in dev mode, static file in production."""
    dev_mode = '--dev' in sys.argv
    if dev_mode:
        port = 5173
        if '--dev-port' in sys.argv:
            idx = sys.argv.index('--dev-port')
            if idx + 1 < len(sys.argv):
                port = int(sys.argv[idx + 1])
        return f"http://127.0.0.1:{port}"
    else:
        dist_path = resource_path(os.path.join('web', 'dist', 'index.html'))
        if os.path.exists(dist_path):
            return dist_path
        local_path = os.path.join(os.path.dirname(__file__), 'web', 'dist', 'index.html')
        if os.path.exists(local_path):
            return local_path
        log.error(f"Frontend not found at {dist_path}")
        raise SystemExit("Frontend not found. Run 'npm run build' in frontend/ first.")


def main():
    log.info("Starting LatexOCR Desktop...")

    # ── 1. Load model in background thread ──────────
    import model_manager
    from api import Api

    model_manager.load_model()

    # ── 2. Create API bridge ────────────────────────
    api = Api()

    # ── 3. Create pywebview window ──────────────────
    import webview

    url = get_frontend_url()
    log.info(f"Loading frontend: {url}")

    window = webview.create_window(
        title='LaTeX OCR',
        url=url,
        js_api=api,
        width=520,
        height=700,
        resizable=True,
        min_size=(420, 550),
        background_color='#0c0e17',
        frameless=True,
        easy_drag=True,
    )
    api.set_window(window)

    # ── 4. Window close -> hide to tray ─────────────
    def on_closing():
        window.hide()
        return False

    window.events.closing += on_closing

    # ── 5. Quit function for tray ───────────────────
    def quit_app():
        log.info("Quit requested")
        from tray import stop_tray
        stop_tray()
        try:
            window.destroy()
        except Exception:
            pass
        logging.shutdown()
        sys.exit(0)

    # ── 6. Start system tray (daemon thread) ────────
    def start_tray():
        from tray import start_tray as _start_tray
        _start_tray(window, on_quit_callback=quit_app)

    tray_thread = threading.Thread(target=start_tray, daemon=True)
    tray_thread.start()

    # ── 7. Start pywebview main loop ────────────────
    log.info("Starting GUI...")
    webview.start(gui='edgechromium', debug='--debug' in sys.argv)

    # Cleanup
    log.info("Exiting")
    from tray import stop_tray
    stop_tray()
    logging.shutdown()
    sys.exit(0)


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
