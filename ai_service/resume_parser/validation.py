"""Validation of uploaded resume files (extension, size, magic bytes)."""
from __future__ import annotations

import os

MAX_FILE_SIZE = int(os.getenv("MAX_RESUME_SIZE_MB", "5")) * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf": "pdf", ".docx": "docx"}
# Files are checked by content signature, not only by extension, so that a
# renamed executable cannot pass as a resume.
PDF_MAGIC = b"%PDF"
DOCX_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP container


class ResumeValidationError(ValueError):
    """Raised when an uploaded file is not an acceptable resume."""


def validate_resume_file(filename: str, data: bytes) -> str:
    """Validate a resume upload and return its type ('pdf' or 'docx')."""
    if not filename:
        raise ResumeValidationError("A file name is required.")
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeValidationError(f"Unsupported file type '{ext or 'none'}'. Upload a PDF or DOCX resume.")
    if not data:
        raise ResumeValidationError("The uploaded file is empty.")
    if len(data) > MAX_FILE_SIZE:
        raise ResumeValidationError(f"File is larger than {MAX_FILE_SIZE // (1024 * 1024)} MB.")
    file_type = ALLOWED_EXTENSIONS[ext]
    if file_type == "pdf" and not data.startswith(PDF_MAGIC):
        raise ResumeValidationError("File content is not a valid PDF.")
    if file_type == "docx" and not data.startswith(DOCX_MAGIC):
        raise ResumeValidationError("File content is not a valid DOCX document.")
    return file_type
