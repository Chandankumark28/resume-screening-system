"""OCR for scanned resumes: OpenCV preprocessing + Tesseract (via pytesseract).

Tesseract is a native binary. It is installed in the Docker image
(apt-get install tesseract-ocr). On a machine without it, OCR raises
OCRUnavailableError and the caller reports a clear warning instead of
returning invented text.
"""
from __future__ import annotations

import os
import shutil

import numpy as np

from ai_service.preprocessing.image_preprocessing import preprocess_for_ocr


class OCRUnavailableError(RuntimeError):
    pass


def _configure_tesseract():
    import pytesseract

    custom = os.getenv("TESSERACT_CMD")
    if custom:
        pytesseract.pytesseract.tesseract_cmd = custom
    elif not shutil.which("tesseract"):
        default_windows = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(default_windows):
            pytesseract.pytesseract.tesseract_cmd = default_windows
        else:
            raise OCRUnavailableError(
                "Tesseract OCR engine is not installed; scanned pages could not be read. "
                "Install tesseract-ocr or set TESSERACT_CMD."
            )
    return pytesseract


def is_ocr_available() -> bool:
    try:
        _configure_tesseract()
        return True
    except OCRUnavailableError:
        return False


def ocr_image(image_bgr: np.ndarray) -> str:
    pytesseract = _configure_tesseract()
    processed = preprocess_for_ocr(image_bgr)
    # --psm 4: assume a single column of variable-size text (typical resume layout).
    return pytesseract.image_to_string(processed, config="--oem 3 --psm 4")
