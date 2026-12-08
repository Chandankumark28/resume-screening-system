"""
OpenCV preprocessing for scanned resume pages.

Pipeline (used before OCR and before the CNN document classifier):
grayscale -> resize (upscale small scans) -> denoise -> adaptive threshold -> deskew.
"""
from __future__ import annotations

import cv2
import numpy as np


def to_grayscale(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def resize_for_ocr(gray: np.ndarray, target_width: int = 1800) -> np.ndarray:
    """Tesseract works best around 300 DPI; upscale narrow scans with cubic interpolation."""
    h, w = gray.shape[:2]
    if w >= target_width:
        return gray
    scale = target_width / w
    return cv2.resize(gray, (target_width, int(h * scale)), interpolation=cv2.INTER_CUBIC)


def remove_noise(gray: np.ndarray) -> np.ndarray:
    """Median blur removes salt-and-pepper scanner noise; non-local means smooths grain."""
    blurred = cv2.medianBlur(gray, 3)
    return cv2.fastNlMeansDenoising(blurred, None, h=15, templateWindowSize=7, searchWindowSize=21)


def threshold(gray: np.ndarray) -> np.ndarray:
    """Adaptive Gaussian thresholding handles uneven lighting better than a global Otsu cut."""
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15)


def deskew(binary: np.ndarray) -> np.ndarray:
    """Estimate the dominant text angle from dark pixels and rotate to horizontal."""
    coords = np.column_stack(np.where(binary < 128))
    if len(coords) < 50:
        return binary
    angle = cv2.minAreaRect(coords.astype(np.float32))[-1]
    if angle > 45:
        angle -= 90
    if abs(angle) < 0.5 or abs(angle) > 15:  # ignore negligible or implausible angles
        return binary
    h, w = binary.shape
    matrix = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(binary, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def preprocess_for_ocr(image: np.ndarray) -> np.ndarray:
    gray = to_grayscale(image)
    gray = resize_for_ocr(gray)
    gray = remove_noise(gray)
    binary = threshold(gray)
    return deskew(binary)


def preprocess_for_cnn(image: np.ndarray, size: int = 64) -> np.ndarray:
    """Grayscale -> denoise -> resize to size x size -> scale to [0, 1] float32."""
    gray = to_grayscale(image)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    small = cv2.resize(gray, (size, size), interpolation=cv2.INTER_AREA)
    return (small.astype(np.float32) / 255.0)


def decode_image(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image data")
    return image
