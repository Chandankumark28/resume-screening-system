"""Resume parsing: upload validation, PDF/DOCX extraction and OCR."""
from .validation import ResumeValidationError, validate_resume_file


def extract_text(filename: str, data: bytes, use_ocr: bool = True) -> dict:
    """Validate the file and route it to the right extractor."""
    file_type = validate_resume_file(filename, data)
    if file_type == "pdf":
        from .pdf_extractor import extract_pdf_text

        result = extract_pdf_text(data, use_ocr=use_ocr)
    else:
        from .docx_extractor import extract_docx_text

        result = extract_docx_text(data)
    result["file_type"] = file_type
    return result


__all__ = ["extract_text", "validate_resume_file", "ResumeValidationError"]
