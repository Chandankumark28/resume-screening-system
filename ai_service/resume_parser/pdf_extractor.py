"""PDF text extraction with pdfplumber, falling back to OCR for scanned pages."""
from __future__ import annotations

import io
import logging

import numpy as np
import pdfplumber

from .ocr import OCRUnavailableError, ocr_image

logger = logging.getLogger(__name__)

# A page with fewer extractable characters than this is treated as a scanned image.
MIN_TEXT_CHARS_PER_PAGE = 30


def extract_pdf_text(data: bytes, use_ocr: bool = True, max_pages: int = 10) -> dict:
    """Extract text from a PDF.

    Returns a dict with the text, page count, which pages required OCR and
    any warnings (e.g. OCR engine missing). Digital PDFs never need OCR.
    """
    texts: list[str] = []
    ocr_pages: list[int] = []
    warnings: list[str] = []
    try:
        pdf = pdfplumber.open(io.BytesIO(data))
    except Exception as exc:  # pdfminer raises several exception types
        raise ValueError(f"Unable to read PDF: {exc}") from exc
    with pdf:
        page_count = len(pdf.pages)
        for index, page in enumerate(pdf.pages[:max_pages]):
            page_text = page.extract_text() or ""
            if len(page_text.strip()) < MIN_TEXT_CHARS_PER_PAGE and use_ocr:
                # Scanned page: rasterise at 300 DPI and run the OpenCV + Tesseract pipeline.
                try:
                    pil_img = page.to_image(resolution=300).original.convert("RGB")
                    bgr = np.array(pil_img)[:, :, ::-1].copy()
                    page_text = ocr_image(bgr)
                    ocr_pages.append(index + 1)
                except OCRUnavailableError as exc:
                    warnings.append(str(exc))
                except Exception as exc:  # rendering problems should not kill extraction
                    logger.warning("OCR failed on page %s: %s", index + 1, exc)
                    warnings.append(f"OCR failed on page {index + 1}: {exc}")
            texts.append(page_text)
    return {
        "text": "\n".join(texts).strip(),
        "page_count": page_count,
        "ocr_pages": ocr_pages,
        "warnings": sorted(set(warnings)),
    }
