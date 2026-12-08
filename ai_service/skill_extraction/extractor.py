"""
Rule-based information extraction from resume text.

* Skills: dictionary/alias matching against the taxonomy in skills_db.py
  using word-boundary regular expressions.
* Education: degree keyword detection, mapped to an ordinal level.
* Experience: explicit "N years" statements and date ranges (e.g. 2019 - 2023,
  Jan 2020 - Present) summed into total years.
"""
from __future__ import annotations

import re
from datetime import date

from .skills_db import EDUCATION_LEVELS, SKILLS

# Short / ambiguous aliases that are only accepted when they appear inside a
# delimited list (e.g. "Skills: Go, R, Docker"), never in running prose.
AMBIGUOUS_TERMS = {"go", "r", "rest", "node", "spring", "ml", "torch", "js", "s3", "ec2", "eda", "tf2", "unix"}


def _term_pattern(term: str) -> re.Pattern:
    """Build a regex that matches `term` as a whole token.

    Standard \\b boundaries fail for terms containing symbols such as c++, c#,
    node.js or ci/cd, so we use explicit look-arounds on word characters.
    """
    escaped = re.escape(term).replace(r"\ ", r"[\s\-]+")
    if term in AMBIGUOUS_TERMS:
        # Must be surrounded by list delimiters.
        return re.compile(
            rf"(?:^|[,|•;:/(\n])\s*{escaped}\s*(?=[,|•;/)\n]|$)", re.IGNORECASE | re.MULTILINE
        )
    return re.compile(rf"(?<![\w+#]){escaped}(?![\w+#]|\.\w)", re.IGNORECASE)


# Pre-compile all patterns once at import time: (canonical_skill, pattern)
_PATTERNS: list[tuple[str, re.Pattern]] = []
for _skill, _meta in SKILLS.items():
    for _term in [_skill, *_meta["aliases"]]:
        _PATTERNS.append((_skill, _term_pattern(_term)))


def extract_skills(text: str) -> list[str]:
    """Return the sorted list of canonical skills found in `text`."""
    if not text:
        return []
    found = {skill for skill, pattern in _PATTERNS if pattern.search(text)}
    return sorted(found)


def skills_by_domain(skills: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for s in skills:
        grouped.setdefault(SKILLS.get(s, {}).get("domain", "other"), []).append(s)
    return grouped


# ---------------------------------------------------------------- education
_DEGREE_RULES: list[tuple[str, str]] = [
    ("PhD", r"\b(ph\.?\s?d|doctorate|doctor of philosophy)\b"),
    ("Master", r"\b(master'?s?|m\.?\s?tech|m\.?\s?sc|m\.?\s?s\b|mba|m\.?\s?e\b|mca|m\.?\s?com)"),
    ("Bachelor", r"\b(bachelor'?s?|b\.?\s?tech|b\.?\s?sc|b\.?\s?e\b|b\.?\s?s\b|bca|b\.?\s?com|undergraduate degree)"),
    ("Diploma", r"\b(diploma|associate degree|polytechnic)\b"),
]


def extract_education(text: str) -> dict:
    """Detect degrees mentioned in the text and return the highest level."""
    lowered = (text or "").lower()
    degrees = [level for level, pattern in _DEGREE_RULES if re.search(pattern, lowered)]
    highest = "None"
    for level in reversed(EDUCATION_LEVELS):  # PhD first
        if level in degrees:
            highest = level
            break
    # Capture lines mentioning degrees/institutions for display purposes.
    lines = [
        ln.strip()
        for ln in (text or "").splitlines()
        if re.search(r"(university|college|institute|school|bachelor|master|b\.?tech|m\.?tech|ph\.?d|diploma|b\.?sc|m\.?sc)", ln, re.I)
    ]
    return {
        "highest_level": highest,
        "level_index": EDUCATION_LEVELS.index(highest),
        "degrees_found": degrees,
        "details": lines[:6],
    }


# --------------------------------------------------------------- experience
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
_YEARS_RE = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:\w+\s+){0,3}?experience", re.I)
_YEARS_LOOSE_RE = re.compile(r"experience\s*(?:of|:)?\s*(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", re.I)
_RANGE_RE = re.compile(
    r"(?:(?P<m1>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?P<y1>(?:19|20)\d{2})"
    r"\s*(?:-|–|—|to)\s*"
    r"(?:(?:(?P<m2>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?P<y2>(?:19|20)\d{2})|(?P<present>present|current|now|till date))",
    re.I,
)


def extract_experience(text: str, today: date | None = None) -> dict:
    """Estimate total years of professional experience.

    Priority: an explicit statement like "5+ years of experience" wins; otherwise
    the date ranges found in the text are summed (overlaps are merged).
    Education date ranges can inflate the result, so ranges on lines that look
    like education entries are skipped.
    """
    today = today or date.today()
    text = text or ""
    explicit = [float(m) for m in _YEARS_RE.findall(text)] + [float(m) for m in _YEARS_LOOSE_RE.findall(text)]

    intervals: list[tuple[float, float]] = []
    for line in text.splitlines():
        if re.search(r"(university|college|school|institute|bachelor|master|b\.?tech|m\.?tech|degree|diploma)", line, re.I):
            continue
        for m in _RANGE_RE.finditer(line):
            start = int(m.group("y1")) + (_MONTHS.get((m.group("m1") or "jan")[:3].lower(), 1) - 1) / 12
            if m.group("present"):
                end = today.year + (today.month - 1) / 12
            else:
                end = int(m.group("y2")) + (_MONTHS.get((m.group("m2") or "dec")[:3].lower(), 12) - 1) / 12
            if end >= start and end - start < 45:
                intervals.append((start, end))

    # Merge overlapping intervals so concurrent jobs are not double counted.
    intervals.sort()
    merged: list[list[float]] = []
    for s, e in intervals:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    from_ranges = round(sum(e - s for s, e in merged), 1)

    if explicit:
        years, method = max(explicit), "explicit_statement"
    elif merged:
        years, method = from_ranges, "date_ranges"
    else:
        years, method = 0.0, "not_found"
    return {
        "total_years": round(years, 1),
        "method": method,
        "date_ranges_years": from_ranges,
        "positions_found": len(intervals),
    }


def extract_contact(text: str) -> dict:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text or "")
    phone = re.search(r"(\+?\d[\d\s\-()]{8,}\d)", text or "")
    first_line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    name = first_line if 1 < len(first_line.split()) <= 4 and not re.search(r"[@\d]", first_line) else ""
    return {"name": name, "email": email.group(0) if email else "", "phone": phone.group(0).strip() if phone else ""}
