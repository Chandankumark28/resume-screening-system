"""Text cleaning / NLP preprocessing for resumes and job descriptions."""
from __future__ import annotations

import re
import unicodedata

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Resume-specific filler words that carry no signal for matching.
RESUME_STOPWORDS = frozenset({
    "resume", "curriculum", "vitae", "cv", "responsible", "responsibilities", "worked",
    "working", "work", "various", "etc", "using", "used", "including", "also",
    "page", "phone", "email", "address", "linkedin",
})
STOPWORDS = frozenset(ENGLISH_STOP_WORDS) | RESUME_STOPWORDS

# Characters that are part of skill names and must survive cleaning (c++, c#, node.js, ci/cd).
_KEEP_SYMBOLS = r"+#./\-"


def normalize_text(text: str) -> str:
    """Unicode-normalise, unify bullets/dashes and collapse whitespace (keeps line breaks)."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("•", "\n").replace("", "\n").replace("●", "\n")
    text = re.sub(r"[–—]", "-", text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def clean_text(text: str, remove_stopwords: bool = True) -> str:
    """Lowercase, strip URLs/emails/phone numbers and unwanted symbols, drop stopwords."""
    text = normalize_text(text).lower()
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", " ", text)
    text = re.sub(r"\+?\d[\d\s\-()]{8,}\d", " ", text)
    text = re.sub(rf"[^a-z0-9\s{_KEEP_SYMBOLS}]", " ", text)
    # Remove symbols that are not attached to a word (e.g. stray "-" or "/").
    text = re.sub(r"(?<!\w)[./\-]+|[./\-]+(?!\w)", " ", text)
    tokens = text.split()
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 1 or t in {"c", "r"}]
    return " ".join(tokens)


def tokenize(text: str) -> list[str]:
    return clean_text(text).split()
