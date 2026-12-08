"""
Data science pipeline: load -> clean -> transform -> split.

Leakage prevention
  * duplicates are removed BEFORE splitting, so the same candidate can never
    appear in both train and test;
  * imputation statistics (medians / modes) are computed on the TRAIN split
    only and then applied to validation and test;
  * the skill-demand list used as a feature is computed from the jobs table,
    which is independent of the candidate labels.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from ai_service.features import education_index
from ai_service.skill_extraction.skills_db import SKILL_LIST

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"


def load_raw() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    resumes = pd.read_csv(RAW / "synthetic_resumes.csv")
    jobs = pd.read_csv(RAW / "synthetic_jobs.csv")
    apps = pd.read_csv(RAW / "synthetic_applications.csv")
    return resumes, jobs, apps


def compute_demand_skills(jobs: pd.DataFrame, min_share: float = 0.05) -> tuple[set[str], pd.Series]:
    counts = jobs["required_skills"].str.split(";").explode().value_counts()
    return set(counts[counts >= min_share * len(jobs)].index), counts


def clean_resumes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Structural cleaning that does not need statistics (safe before the split)."""
    report = {"rows_in": int(len(df)), "missing_before": df.isna().sum().astype(int).to_dict()}
    df = df.drop_duplicates(subset="candidate_id", keep="first").copy()
    report["duplicates_removed"] = report["rows_in"] - int(len(df))
    df = df[df["skills"].notna() & (df["skills"].str.len() > 0)]
    # Keep only skills that exist in the taxonomy and normalise their order.
    valid = set(SKILL_LIST)
    df["skills"] = df["skills"].str.split(";").apply(lambda xs: ";".join(sorted({x.strip() for x in xs if x.strip() in valid})))
    df["num_skills"] = df["skills"].str.split(";").str.len()
    df["resume_text"] = df["resume_text"].fillna("")
    report["rows_out"] = int(len(df))
    return df.reset_index(drop=True), report


def fit_imputer(train: pd.DataFrame) -> dict:
    return {
        "years_experience": float(train["years_experience"].median()),
        "num_projects": float(train["num_projects"].median()),
        "education_level": str(train["education_level"].mode().iloc[0]),
        "location": "Unknown",
    }


def apply_imputer(df: pd.DataFrame, stats: dict, demand_skills: set[str]) -> pd.DataFrame:
    df = df.copy()
    df["years_imputed"] = df["years_experience"].isna()  # lets experiments exclude imputed labels
    df = df.fillna(stats)
    df["education_index"] = df["education_level"].map(education_index)
    df["demand_ratio"] = df["skills"].str.split(";").apply(lambda xs: len(set(xs) & demand_skills) / max(len(xs), 1))
    # Seniority band derived from experience (used for EDA only).
    df["seniority"] = pd.cut(df["years_experience"], bins=[-0.1, 2, 5, 100], labels=["Junior", "Mid", "Senior"]).astype(str)
    return df


def build_splits(seed: int = 42) -> dict:
    """Create train/val/test CSVs (70/15/15, stratified by category) in data/processed/."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    resumes, jobs, apps = load_raw()
    resumes, report = clean_resumes(resumes)
    demand_skills, demand_counts = compute_demand_skills(jobs)

    train, temp = train_test_split(resumes, test_size=0.30, stratify=resumes["category"], random_state=seed)
    val, test = train_test_split(temp, test_size=0.50, stratify=temp["category"], random_state=seed)
    stats = fit_imputer(train)
    splits = {name: apply_imputer(part, stats, demand_skills) for name, part in
              {"train": train, "val": val, "test": test}.items()}
    for name, part in splits.items():
        part.to_csv(PROCESSED / f"resumes_{name}.csv", index=False)

    jobs_clean = jobs.drop_duplicates("job_id").dropna(subset=["title", "required_skills"])
    jobs_clean.to_csv(PROCESSED / "jobs_clean.csv", index=False)
    apps.drop_duplicates(["candidate_id", "job_id"]).to_csv(PROCESSED / "applications_clean.csv", index=False)

    overlap = set(splits["train"]["candidate_id"]) & set(splits["test"]["candidate_id"])
    assert not overlap, "Data leakage: candidate present in both train and test"
    report.update({
        "split_sizes": {k: int(len(v)) for k, v in splits.items()},
        "imputer_stats_from_train": stats,
        "demand_skills": sorted(demand_skills),
        "top_demand_counts": demand_counts.head(15).astype(int).to_dict(),
        "train_test_candidate_overlap": len(overlap),
    })
    (PROCESSED / "cleaning_report.json").write_text(json.dumps(report, indent=2, default=str))
    return {"splits": splits, "jobs": jobs_clean, "demand_skills": demand_skills, "report": report}


def load_splits() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(PROCESSED / f"resumes_{n}.csv", keep_default_na=False, na_values=[""]) for n in ("train", "val", "test")}


def load_document_split(seed: int = 42) -> dict[str, tuple[list[Path], list[int]]]:
    """Stratified file-level split of the synthetic document images (70/15/15)."""
    classes = ["certificate", "other", "resume"]
    paths, labels = [], []
    for idx, c in enumerate(classes):
        files = sorted((RAW / "documents" / c).glob("*.png"))
        paths += files
        labels += [idx] * len(files)
    p_train, p_tmp, y_train, y_tmp = train_test_split(paths, labels, test_size=0.3, stratify=labels, random_state=seed)
    p_val, p_test, y_val, y_test = train_test_split(p_tmp, y_tmp, test_size=0.5, stratify=y_tmp, random_state=seed)
    return {"classes": classes, "train": (p_train, y_train), "val": (p_val, y_val), "test": (p_test, y_test)}


if __name__ == "__main__":
    out = build_splits()
    print(json.dumps(out["report"], indent=2, default=str)[:2000])
