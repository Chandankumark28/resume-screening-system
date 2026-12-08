"""
Job recommendation / candidate ranking with TF-IDF + cosine similarity.

Match score (0-100) is a weighted blend of engineered features:
  text_similarity   cosine similarity of TF-IDF vectors (resume text vs. job text)   35%
  required_coverage share of the job's required skills the candidate has               45%
  preferred_coverage share of the job's preferred skills the candidate has             10%
  experience_fit    min(1, candidate years / job minimum years)                        10%
The weights are a documented design choice, not a learned model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai_service.preprocessing.text_cleaner import clean_text

WEIGHTS = {"text_similarity": 0.35, "required_coverage": 0.45, "preferred_coverage": 0.10, "experience_fit": 0.10}


@dataclass
class JobDoc:
    id: int | str
    title: str
    description: str = ""
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    min_experience: float = 0
    category: str = ""

    def text(self) -> str:
        return " ".join([self.title, self.category, self.description, " ".join(self.required_skills), " ".join(self.preferred_skills)])


@dataclass
class CandidateDoc:
    id: int | str
    text: str
    skills: list[str]
    years_experience: float = 0


class TfidfMatcher:
    def __init__(self, vectorizer: TfidfVectorizer | None = None):
        self.vectorizer = vectorizer

    # ---------------------------------------------------------------- training
    def fit(self, corpus: list[str]) -> "TfidfMatcher":
        """Fit vocabulary/IDF on a background corpus (training resumes + job postings)."""
        self.vectorizer = TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), min_df=2,
                                          max_features=20000, sublinear_tf=True, token_pattern=r"[a-z0-9+#./\-]+")
        self.vectorizer.fit(corpus)
        return self

    def save(self, path: Path):
        joblib.dump(self.vectorizer, path)

    @classmethod
    def load(cls, path: Path) -> "TfidfMatcher":
        return cls(joblib.load(path))

    # --------------------------------------------------------------- inference
    def _vectorizer_for(self, texts: list[str]) -> TfidfVectorizer:
        if self.vectorizer is not None:
            return self.vectorizer
        # No pre-fitted model: fit on the texts being compared (still a valid TF-IDF space).
        return TfidfVectorizer(preprocessor=clean_text, sublinear_tf=True, token_pattern=r"[a-z0-9+#./\-]+").fit(texts)

    @staticmethod
    def _components(cand: CandidateDoc, job: JobDoc, text_sim: float) -> dict:
        cs = set(cand.skills)
        req, pref = set(job.required_skills), set(job.preferred_skills)
        req_cov = len(cs & req) / len(req) if req else 0.0
        pref_cov = len(cs & pref) / len(pref) if pref else 0.0
        exp_fit = 1.0 if job.min_experience <= 0 else min(1.0, cand.years_experience / job.min_experience)
        comps = {"text_similarity": float(text_sim), "required_coverage": req_cov,
                 "preferred_coverage": pref_cov, "experience_fit": exp_fit}
        score = 100 * sum(WEIGHTS[k] * v for k, v in comps.items())
        return {
            "match_score": round(score, 2),
            "components": {k: round(v, 4) for k, v in comps.items()},
            "matched_skills": sorted(cs & (req | pref)),
            "missing_skills": sorted(req - cs),
            "missing_preferred_skills": sorted(pref - cs),
        }

    def match(self, cand: CandidateDoc, job: JobDoc) -> dict:
        return self.recommend(cand, [job], top_k=1)[0]

    def recommend(self, cand: CandidateDoc, jobs: list[JobDoc], top_k: int = 10) -> list[dict]:
        """Rank jobs for one candidate."""
        if not jobs:
            return []
        job_texts = [j.text() for j in jobs]
        vec = self._vectorizer_for(job_texts + [cand.text])
        sims = cosine_similarity(vec.transform([cand.text + " " + " ".join(cand.skills)]), vec.transform(job_texts))[0]
        results = [{"job_id": j.id, "title": j.title, **self._components(cand, j, s)} for j, s in zip(jobs, sims)]
        results.sort(key=lambda r: r["match_score"], reverse=True)
        return results[:top_k]

    def rank_candidates(self, job: JobDoc, candidates: list[CandidateDoc], top_k: int = 50) -> list[dict]:
        """Rank candidates for one job (recruiter view)."""
        if not candidates:
            return []
        texts = [c.text + " " + " ".join(c.skills) for c in candidates]
        vec = self._vectorizer_for(texts + [job.text()])
        sims = cosine_similarity(vec.transform([job.text()]), vec.transform(texts))[0]
        results = [{"candidate_id": c.id, **self._components(c, job, s)} for c, s in zip(candidates, sims)]
        results.sort(key=lambda r: r["match_score"], reverse=True)
        return results[:top_k]


def skill_gap(candidate_skills: list[str], target_skills: list[str]) -> dict:
    cs, ts = set(candidate_skills), set(target_skills)
    return {
        "have": sorted(cs & ts),
        "missing": sorted(ts - cs),
        "extra": sorted(cs - ts),
        "coverage_percent": round(100 * len(cs & ts) / len(ts), 1) if ts else 0.0,
    }


__all__ = ["TfidfMatcher", "JobDoc", "CandidateDoc", "skill_gap", "WEIGHTS", "np"]
