"""Pydantic request/response models for the FastAPI AI service."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ai_service.skill_extraction.skills_db import EDUCATION_LEVELS


class TextIn(BaseModel):
    text: str = Field(..., min_length=20, max_length=100_000, description="Raw resume or job text")
    include_deep_learning: bool = False


class SkillsOut(BaseModel):
    skills: list[str]
    skills_by_domain: dict[str, list[str]]
    count: int


class CandidateIn(BaseModel):
    id: int | str
    text: str = Field("", max_length=100_000)
    skills: list[str] = Field(default_factory=list)
    years_experience: float = Field(0, ge=0, le=60)

    @field_validator("skills")
    @classmethod
    def lower_skills(cls, v: list[str]) -> list[str]:
        return sorted({s.strip().lower() for s in v if s.strip()})


class JobIn(BaseModel):
    id: int | str
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field("", max_length=50_000)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience: float = Field(0, ge=0, le=60)
    category: str = ""

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def lower_skills(cls, v: list[str]) -> list[str]:
        return sorted({s.strip().lower() for s in v if s.strip()})


class MatchIn(BaseModel):
    candidate: CandidateIn
    job: JobIn


class RecommendIn(BaseModel):
    candidate: CandidateIn
    jobs: list[JobIn] = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(10, ge=1, le=200)


class RankIn(BaseModel):
    job: JobIn
    candidates: list[CandidateIn] = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(50, ge=1, le=1000)


class ProfileIn(BaseModel):
    """Structured candidate profile used by the prediction endpoints."""
    model_config = ConfigDict(json_schema_extra={"example": {
        "skills": ["python", "pandas", "scikit-learn", "tensorflow", "sql"], "years_experience": 3,
        "education_level": "Master", "num_projects": 4, "num_certifications": 1}})
    skills: list[str] = Field(..., min_length=1)
    years_experience: float = Field(0, ge=0, le=60)
    education_level: str = "Bachelor"
    num_projects: int = Field(0, ge=0, le=100)
    num_certifications: int = Field(0, ge=0, le=100)
    resume_text: str = ""

    @field_validator("education_level")
    @classmethod
    def valid_level(cls, v: str) -> str:
        if v not in EDUCATION_LEVELS:
            raise ValueError(f"education_level must be one of {EDUCATION_LEVELS}")
        return v

    @field_validator("skills")
    @classmethod
    def lower_skills(cls, v: list[str]) -> list[str]:
        return sorted({s.strip().lower() for s in v if s.strip()})


class SkillGapIn(BaseModel):
    candidate_skills: list[str]
    target_skills: list[str] = Field(..., min_length=1)


class ErrorOut(BaseModel):
    detail: Any
