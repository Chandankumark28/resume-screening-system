from datetime import date

import numpy as np
import pytest

from ai_service.preprocessing.image_preprocessing import preprocess_for_cnn, preprocess_for_ocr, to_grayscale
from ai_service.preprocessing.text_cleaner import clean_text
from ai_service.resume_parser import ResumeValidationError, extract_text, validate_resume_file
from ai_service.skill_extraction.extractor import extract_education, extract_experience, extract_skills

from .conftest import SAMPLES


def test_clean_text_removes_noise_and_stopwords_but_keeps_skill_symbols():
    out = clean_text("Contact: jane@example.com, https://x.io  +91 98765 43210. I worked with C++, C#, Node.js and CI/CD!!")
    assert "jane" not in out and "https" not in out and "98765" not in out
    assert "c++" in out and "c#" in out and "node.js" in out and "ci/cd" in out
    assert "with" not in out.split() and "and" not in out.split()


@pytest.mark.parametrize("text,expected,absent", [
    ("Skilled in Python, Django REST Framework, MySQL and Docker.", {"python", "django", "django rest framework", "mysql", "docker"}, {"sql"}),
    ("Experience with JavaScript and React.js", {"javascript", "react"}, {"java"}),
    ("Built models with sklearn, TensorFlow and PyTorch; NLP pipelines", {"scikit-learn", "tensorflow", "pytorch", "nlp"}, set()),
    ("Languages: Go, R, Bash", {"go", "r", "bash"}, set()),
    ("I will go to the office and read the report", set(), {"go", "r"}),  # ambiguous words in prose
    ("Node.js and Express.js APIs, CI/CD with Jenkins", {"node.js", "express", "ci/cd", "jenkins"}, set()),
])
def test_skill_extraction(text, expected, absent):
    found = set(extract_skills(text))
    assert expected <= found
    assert not (absent & found)


def test_education_levels():
    assert extract_education("M.Tech in Computer Science, City University")["highest_level"] == "Master"
    assert extract_education("B.Tech 2015-2019 and PhD in ML 2020-2024")["highest_level"] == "PhD"
    assert extract_education("Self taught developer")["highest_level"] == "None"


def test_experience_explicit_and_ranges():
    assert extract_experience("Engineer with 5+ years of experience in Python")["total_years"] == 5
    text = "Developer - Acme (Jan 2018 - Dec 2019)\nLead - Beta (Jan 2020 - Present)\nB.Tech, Uni, 2014 - 2018"
    res = extract_experience(text, today=date(2024, 1, 1))
    assert res["method"] == "date_ranges"
    assert 5.5 <= res["total_years"] <= 6.1  # education range ignored, intervals merged
    assert extract_experience("No dates here")["total_years"] == 0


def test_file_validation():
    assert validate_resume_file("cv.pdf", b"%PDF-1.4 ...") == "pdf"
    assert validate_resume_file("cv.DOCX", b"PK\x03\x04....") == "docx"
    for name, data in [("cv.txt", b"hello"), ("cv.pdf", b""), ("cv.pdf", b"MZ fake"), ("cv.docx", b"%PDF"), ("", b"%PDF")]:
        with pytest.raises(ResumeValidationError):
            validate_resume_file(name, data)


def test_pdf_and_docx_extraction():
    pdf = extract_text("a.pdf", (SAMPLES / "resumes" / "ananya_iyer.pdf").read_bytes())
    assert pdf["file_type"] == "pdf" and "Ananya Iyer" in pdf["text"] and pdf["page_count"] == 1
    docx = extract_text("b.docx", (SAMPLES / "resumes" / "rohan_mehta.docx").read_bytes())
    assert "Rohan Mehta" in docx["text"]


def test_scanned_pdf_goes_through_ocr_path():
    res = extract_text("scan.pdf", (SAMPLES / "resumes" / "scanned_resume_rohan_mehta.pdf").read_bytes())
    # Either Tesseract is installed and text is recovered, or a clear warning is returned - never invented text.
    from ai_service.resume_parser.ocr import is_ocr_available
    if is_ocr_available():
        assert res["ocr_pages"] == [1] and "python" in res["text"].lower()
    else:
        assert res["text"] == "" and any("Tesseract" in w for w in res["warnings"])


def test_opencv_preprocessing_shapes():
    img = np.full((300, 200, 3), 255, np.uint8)
    img[100:110, 20:180] = 0
    assert to_grayscale(img).shape == (300, 200)
    ocr = preprocess_for_ocr(img)
    assert ocr.shape[1] == 1800 and set(np.unique(ocr)) <= {0, 255}
    cnn = preprocess_for_cnn(img)
    assert cnn.shape == (64, 64) and cnn.dtype == np.float32 and 0 <= cnn.min() <= cnn.max() <= 1
