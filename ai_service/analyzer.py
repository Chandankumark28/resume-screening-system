"""Resume analysis orchestration: text -> cleaned text -> extracted info -> model predictions."""
from __future__ import annotations

import logging

from ai_service import model_registry
from ai_service.classification import category_classifier
from ai_service.clustering import skill_clusters
from ai_service.features import numeric_vector
from ai_service.preprocessing.text_cleaner import clean_text, normalize_text
from ai_service.regression import readiness_model
from ai_service.skill_extraction.extractor import (extract_contact, extract_education, extract_experience,
                                                   extract_skills, skills_by_domain)
from ai_service.skill_extraction.skills_db import CATEGORY_SKILLS

logger = logging.getLogger(__name__)


SECTION_WORDS = {"summary", "profile", "objective", "skills", "technical skills", "experience", "work experience",
                 "professional experience", "employment", "education", "projects", "academic projects",
                 "certifications", "certificates", "achievements", "awards", "languages", "interests"}


def _is_section_header(line: str) -> bool:
    plain = line.strip().strip(":").lower()
    return plain in SECTION_WORDS or (line.isupper() and len(line.split()) <= 3)


def count_section_items(text: str, header: str) -> int:
    """Count non-empty lines under a section header such as PROJECTS or CERTIFICATIONS (any letter case)."""
    lines = [ln.strip() for ln in text.splitlines()]
    count, inside = 0, False
    for ln in lines:
        if not ln:
            continue
        if _is_section_header(ln):
            inside = header.lower() in ln.lower()
            continue
        if inside:
            count += 1
    return count


def build_profile(text: str) -> dict:
    normalized = normalize_text(text)
    skills = extract_skills(normalized)
    education = extract_education(normalized)
    experience = extract_experience(normalized)
    return {
        "skills": skills,
        "years_experience": experience["total_years"],
        "education_level": education["highest_level"],
        "num_projects": count_section_items(normalized, "PROJECT"),
        "num_certifications": count_section_items(normalized, "CERTIFICATION"),
        "education": education,
        "experience": experience,
        "contact": extract_contact(normalized),
        "normalized_text": normalized,
    }


def predict_all(profile: dict, resume_text: str = "", include_deep_learning: bool = False) -> dict:
    """Run every available model; a missing model is reported, never faked."""
    numeric = numeric_vector(profile, model_registry.demand_skills())
    features = {**numeric, "skills": ";".join(profile["skills"])}
    out, errors = {}, {}
    runners = {
        "category": lambda: category_classifier.predict(model_registry.get("category_classifier"), features),
        "readiness": lambda: readiness_model.predict(model_registry.get("readiness_regressor"), numeric),
        "cluster": lambda: skill_clusters.predict(model_registry.get("skill_clusters"), profile["skills"]),
    }
    if include_deep_learning:
        runners["keras_category"] = lambda: model_registry.get("keras_skill_classifier").predict(profile["skills"], numeric)
        if resume_text:
            runners["pytorch_seniority"] = lambda: model_registry.get("pytorch_seniority_classifier").predict(resume_text)
    for key, fn in runners.items():
        try:
            out[key] = fn()
        except model_registry.ModelNotAvailableError as exc:
            errors[key] = str(exc)
        except Exception as exc:  # keep analysis usable if one model fails
            logger.exception("prediction %s failed", key)
            errors[key] = f"{type(exc).__name__}: {exc}"
    out["features"] = numeric
    if errors:
        out["errors"] = errors
    return out


def recommendations_for(profile: dict, predicted_category: str | None) -> list[str]:
    tips = []
    if predicted_category in CATEGORY_SKILLS:
        missing = [s for s in CATEGORY_SKILLS[predicted_category] if s not in profile["skills"]][:5]
        if missing:
            tips.append(f"Common {predicted_category} skills not found in your resume: {', '.join(missing)}.")
    if len(profile["skills"]) < 6:
        tips.append("List more technical skills explicitly in a dedicated SKILLS section.")
    if profile["experience"]["method"] == "not_found":
        tips.append("Add dates to your experience entries (e.g. Jan 2021 - Present) so experience can be measured.")
    if profile["education_level"] == "None":
        tips.append("Include your education details (degree, institution, years).")
    if profile["num_projects"] == 0:
        tips.append("Add a PROJECTS section describing what you built and the tools used.")
    return tips


def analyze_text(text: str, include_deep_learning: bool = False) -> dict:
    if not text or not text.strip():
        raise ValueError("No text could be extracted from the resume.")
    profile = build_profile(text)
    predictions = predict_all(profile, profile["normalized_text"], include_deep_learning)
    category = predictions.get("category", {}).get("category")
    return {
        "contact": profile["contact"],
        "skills": profile["skills"],
        "skills_by_domain": skills_by_domain(profile["skills"]),
        "education": profile["education"],
        "experience": profile["experience"],
        "num_projects": profile["num_projects"],
        "num_certifications": profile["num_certifications"],
        "cleaned_text": clean_text(profile["normalized_text"]),
        "word_count": len(profile["normalized_text"].split()),
        "predictions": predictions,
        "recommendations": recommendations_for(profile, category),
    }
