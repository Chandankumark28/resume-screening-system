"""Feature engineering shared by training scripts and the inference service."""
from __future__ import annotations

import numpy as np

from ai_service.skill_extraction.skills_db import EDUCATION_LEVELS, SKILL_LIST

NUMERIC_FEATURES = [
    "years_experience", "education_index", "num_skills", "num_projects", "num_certifications", "demand_ratio",
]
_SKILL_INDEX = {s: i for i, s in enumerate(SKILL_LIST)}


def split_skills(value: str) -> list[str]:
    """Tokenizer for TF-IDF over ';'-joined skill strings (keeps multi-word skills intact).

    Defined at module level (not a lambda) so fitted vectorizers can be pickled with joblib.
    """
    return [s for s in (value or "").split(";") if s]


def join_skills(skills: list[str]) -> str:
    return ";".join(sorted(set(skills)))


def education_index(level: str | None) -> int:
    return EDUCATION_LEVELS.index(level) if level in EDUCATION_LEVELS else 0


def multi_hot(skills: list[str]) -> np.ndarray:
    vec = np.zeros(len(SKILL_LIST), dtype=np.float32)
    for s in skills:
        if s in _SKILL_INDEX:
            vec[_SKILL_INDEX[s]] = 1.0
    return vec


def demand_ratio(skills: list[str], demand_skills: set[str]) -> float:
    return len(set(skills) & demand_skills) / max(len(skills), 1)


def numeric_vector(profile: dict, demand_skills: set[str]) -> dict:
    """Build the numeric feature dict for one candidate profile."""
    skills = profile.get("skills") or []
    return {
        "years_experience": float(profile.get("years_experience") or 0),
        "education_index": education_index(profile.get("education_level")),
        "num_skills": len(skills),
        "num_projects": float(profile.get("num_projects") or 0),
        "num_certifications": float(profile.get("num_certifications") or 0),
        "demand_ratio": demand_ratio(skills, demand_skills),
    }
