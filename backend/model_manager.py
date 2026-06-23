"""
pix2tex model manager — async loading and recognition
"""

import io
import base64
import threading
from PIL import Image, ImageOps, ImageFilter, ImageStat

from shared import log

_model_lock = threading.Lock()
_model = None           # None = not started, _LOADING = in progress, LatexOCR = ready
_model_error = None     # str or None
_LOADING = object()

MAX_UPLOAD_BYTES = 10 * 1024 * 1024   # 10 MB before base64
MAX_IMAGE_PIXELS = 50_000_000         # 50 megapixels


def is_ready() -> bool:
    with _model_lock:
        return _model is not None and _model is not _LOADING


def is_loading() -> bool:
    with _model_lock:
        return _model is _LOADING


def get_error() -> str | None:
    """Return error message if model loading failed, or None."""
    with _model_lock:
        return _model_error


def load_model(callback=None):
    """
    Load pix2tex model in background thread.
    Calls callback(True) on success, callback(False) on failure.
    """
    global _model, _model_error

    with _model_lock:
        if _model is _LOADING or (_model is not None and _model is not _LOADING):
            return
        _model = _LOADING

    def _worker():
        global _model, _model_error
        log.info("Loading pix2tex model...")
        try:
            from pix2tex.cli import LatexOCR
            m = LatexOCR()
            with _model_lock:
                _model = m
                _model_error = None
            log.info("Model loaded successfully")
            if callback:
                callback(True)
        except Exception as e:
            log.error(f"Model load failed: {e}")
            with _model_lock:
                _model = None
                _model_error = str(e)
            if callback:
                callback(False)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()


def recognize(image_b64: str) -> str:
    """
    Recognize formula from base64-encoded image.
    Returns LaTeX string.
    """
    with _model_lock:
        if _model is None or _model is _LOADING:
            raise RuntimeError("Model not ready")
        m = _model

    if len(image_b64) > MAX_UPLOAD_BYTES * 4 // 3:
        raise ValueError(f"Image too large: {len(image_b64)} bytes base64")

    img_data = base64.b64decode(image_b64)
    img = Image.open(io.BytesIO(img_data))
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    if img.width * img.height > MAX_IMAGE_PIXELS:
        raise ValueError(f"Image resolution too high: {img.width}x{img.height}")
    img = _preprocess(img)
    latex = str(m(img)).strip()
    return latex


def _preprocess(img: Image.Image) -> Image.Image:
    """Preprocess image for better recognition."""
    if img.mode != "RGB":
        img = img.convert("RGB")

    gray = img.convert("L")
    if ImageStat.Stat(gray).mean[0] < 128:
        img = ImageOps.invert(img)

    img = img.filter(ImageFilter.SHARPEN)
    return img
