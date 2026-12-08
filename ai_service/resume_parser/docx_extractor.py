"""DOCX text extraction with python-docx (paragraphs + tables)."""
from __future__ import annotations

import io

import docx


def extract_docx_text(data: bytes) -> dict:
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:
        raise ValueError(f"Unable to read DOCX: {exc}") from exc
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    # Many resume templates put skills / dates in tables.
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(dict.fromkeys(cells)))
    return {"text": "\n".join(parts).strip(), "page_count": None, "ocr_pages": [], "warnings": []}
