"""
Exploratory data analysis + statistical tests (Pandas, NumPy, Matplotlib, Seaborn, SciPy).

Produces the figures in docs/figures/ and data/processed/statistics.json.
Run after data_pipeline.build_splits(). Only the TRAIN split is used for
candidate statistics so that the test split stays untouched.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless rendering (servers, Docker, CI)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from ai_service.training.data_pipeline import PROCESSED, ROOT, load_splits

FIG = ROOT / "docs" / "figures"


def _save(fig, name: str):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=110)
    plt.close(fig)


def run() -> dict:
    sns.set_theme(style="whitegrid", palette="crest")
    train = load_splits()["train"]
    jobs = pd.read_csv(PROCESSED / "jobs_clean.csv")
    apps = pd.read_csv(PROCESSED / "applications_clean.csv")
    cand_skills = train.assign(skill=train["skills"].str.split(";")).explode("skill")
    job_skills = jobs.assign(skill=jobs["required_skills"].str.split(";")).explode("skill")

    # 1. Most demanded skills (jobs)
    demand = job_skills["skill"].value_counts().head(15)
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(x=demand.values, y=demand.index, ax=ax, color="#2563eb")
    ax.set(title="Most demanded skills in job postings (synthetic)", xlabel="Number of postings", ylabel="")
    _save(fig, "01_most_demanded_skills.png")

    # 2. Candidate skill distribution (number of skills + top skills)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sns.histplot(train["num_skills"], bins=range(2, 20), ax=axes[0], color="#0d9488")
    axes[0].set(title="Skills per candidate", xlabel="Number of skills")
    top_c = cand_skills["skill"].value_counts().head(12)
    sns.barplot(x=top_c.values, y=top_c.index, ax=axes[1], color="#0d9488")
    axes[1].set(title="Most common candidate skills", xlabel="Candidates", ylabel="")
    _save(fig, "02_candidate_skill_distribution.png")

    # 3. Job category distribution
    fig, ax = plt.subplots(figsize=(8, 4.5))
    order = jobs["category"].value_counts().index
    sns.countplot(y=jobs["category"], order=order, ax=ax, color="#7c3aed")
    ax.set(title="Job postings by category", xlabel="Postings", ylabel="")
    _save(fig, "03_job_category_distribution.png")

    # 4. Experience distribution
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sns.histplot(train["years_experience"], bins=30, kde=True, ax=axes[0], color="#ea580c")
    axes[0].set(title="Years of experience", xlabel="Years")
    sns.boxplot(data=train, y="category", x="years_experience", ax=axes[1], color="#fdba74")
    axes[1].set(title="Experience by category", xlabel="Years", ylabel="")
    _save(fig, "04_experience_distribution.png")

    # 5. Application statistics
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    status_counts = apps["status"].value_counts()
    axes[0].pie(status_counts.values, labels=status_counts.index, autopct="%1.0f%%", startangle=90,
                colors=sns.color_palette("Set2", len(status_counts)))
    axes[0].set_title("Application status share")
    per_job = apps.merge(jobs[["job_id", "category"]], on="job_id").groupby("category").size().sort_values()
    axes[1].barh(per_job.index, per_job.values, color="#2563eb")
    axes[1].set(title="Applications per job category", xlabel="Applications")
    _save(fig, "05_application_statistics.png")

    # 6. Skill gap analysis: demand share vs supply share per skill
    supply = cand_skills["skill"].value_counts(normalize=True)
    demand_share = job_skills["skill"].value_counts(normalize=True)
    gap = (demand_share - supply.reindex(demand_share.index).fillna(0)).sort_values()
    gap = pd.concat([gap.head(8), gap.tail(8)])
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(gap.index, gap.values * 100, color=np.where(gap.values > 0, "#dc2626", "#16a34a"))
    ax.axvline(0, color="black", lw=0.8)
    ax.set(title="Skill gap: demand share minus supply share (pp)", xlabel="Percentage points (red = under-supplied)")
    _save(fig, "06_skill_gap_analysis.png")

    # 7. Correlation heatmap of numeric features vs readiness score
    num_cols = ["years_experience", "education_index", "num_skills", "num_projects", "num_certifications",
                "demand_ratio", "readiness_score"]
    corr = train[num_cols].corr()
    fig, ax = plt.subplots(figsize=(7.5, 6))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="vlag", center=0, ax=ax)
    ax.set_title("Correlation matrix (train split)")
    _save(fig, "07_correlation_heatmap.png")

    # ---------------------------------------------------------- statistics
    groups = [g["years_experience"].values for _, g in train.groupby("category")]
    anova = stats.f_oneway(*groups)
    contingency = pd.crosstab(train["category"], train["education_level"])
    chi2, chi_p, dof, _ = stats.chi2_contingency(contingency)
    r, r_p = stats.pearsonr(train["years_experience"], train["readiness_score"])
    rho, rho_p = stats.spearmanr(train["num_skills"], train["readiness_score"])
    ml = train[train["category"] == "Machine Learning Engineer"]["num_skills"]
    da = train[train["category"] == "Data Analyst"]["num_skills"]
    t, t_p = stats.ttest_ind(ml, da, equal_var=False)
    summary = {
        "n_train_candidates": int(len(train)),
        "n_jobs": int(len(jobs)),
        "n_applications": int(len(apps)),
        "describe_numeric": train[num_cols].describe().round(3).to_dict(),
        "category_counts_train": train["category"].value_counts().to_dict(),
        "top_demanded_skills": demand.to_dict(),
        "most_undersupplied_skills_pp": (gap.tail(5)[::-1] * 100).round(2).to_dict(),
        "tests": {
            "anova_experience_across_categories": {"F": round(float(anova.statistic), 3), "p_value": float(anova.pvalue)},
            "chi2_category_vs_education": {"chi2": round(float(chi2), 3), "dof": int(dof), "p_value": float(chi_p)},
            "pearson_experience_vs_readiness": {"r": round(float(r), 4), "p_value": float(r_p)},
            "spearman_num_skills_vs_readiness": {"rho": round(float(rho), 4), "p_value": float(rho_p)},
            "welch_t_num_skills_ML_vs_DataAnalyst": {"t": round(float(t), 3), "p_value": float(t_p),
                                                       "mean_ml": round(float(ml.mean()), 3), "mean_da": round(float(da.mean()), 3)},
        },
        "application_status_counts": status_counts.to_dict(),
    }
    (PROCESSED / "statistics.json").write_text(json.dumps(summary, indent=2, default=float))
    return summary


if __name__ == "__main__":
    print(json.dumps(run()["tests"], indent=2))
