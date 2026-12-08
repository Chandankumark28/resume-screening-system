"""Analytics aggregations built with Pandas/NumPy on top of ORM querysets."""
import numpy as np
import pandas as pd

from applications.models import Application
from candidates.models import CandidateProfile, CandidateSkill
from jobs.models import Job, JobSkill


def _counts(series: pd.Series, top: int | None = None) -> list[dict]:
    vc = series.value_counts()
    if top:
        vc = vc.head(top)
    return [{"label": str(k), "value": int(v)} for k, v in vc.items()]


def platform_stats() -> dict:
    jobs = pd.DataFrame(Job.objects.filter(is_active=True).values("id", "category", "location", "min_experience"))
    job_skills = pd.DataFrame(JobSkill.objects.filter(job__is_active=True, importance="required").values("skill__name"))
    cands = pd.DataFrame(CandidateProfile.objects.values("id", "predicted_category", "years_experience", "education_level", "readiness_score"))
    cand_skills = pd.DataFrame(CandidateSkill.objects.values("skill__name"))
    apps = pd.DataFrame(Application.objects.values("status", "match_score", "job__category"))

    out = {"totals": {"active_jobs": len(jobs), "candidates": len(cands), "applications": len(apps)}}
    out["most_demanded_skills"] = _counts(job_skills["skill__name"], 15) if len(job_skills) else []
    out["job_category_distribution"] = _counts(jobs["category"]) if len(jobs) else []
    out["candidate_top_skills"] = _counts(cand_skills["skill__name"], 15) if len(cand_skills) else []
    if len(cands):
        cands["years_experience"] = cands["years_experience"].astype(float)
        bins = pd.cut(cands["years_experience"], bins=[-0.1, 1, 3, 5, 8, 60], labels=["0-1", "1-3", "3-5", "5-8", "8+"])
        out["experience_distribution"] = [{"label": str(k), "value": int(v)} for k, v in bins.value_counts(sort=False).items()]
        out["candidate_category_distribution"] = _counts(cands["predicted_category"].replace("", "Not analysed"))
        out["education_distribution"] = _counts(cands["education_level"])
        rs = cands["readiness_score"].dropna().astype(float)
        out["readiness_summary"] = ({"mean": round(float(rs.mean()), 1), "median": round(float(rs.median()), 1),
                                     "std": round(float(rs.std(ddof=0)), 1), "n": int(len(rs))} if len(rs) else None)
    if len(apps):
        out["application_status"] = _counts(apps["status"])
        out["applications_by_category"] = _counts(apps["job__category"])
        scores = apps["match_score"].dropna().astype(float)
        hist, edges = np.histogram(scores, bins=[0, 20, 40, 60, 80, 100]) if len(scores) else ([], [])
        out["match_score_histogram"] = [{"label": f"{int(edges[i])}-{int(edges[i + 1])}", "value": int(h)} for i, h in enumerate(hist)]
    # Skill gap = demand share - supply share (percentage points).
    if len(job_skills) and len(cand_skills):
        d = job_skills["skill__name"].value_counts(normalize=True)
        s = cand_skills["skill__name"].value_counts(normalize=True)
        gap = (d - s.reindex(d.index).fillna(0)).sort_values(ascending=False).head(10) * 100
        out["skill_gap"] = [{"label": k, "value": round(float(v), 2)} for k, v in gap.items()]
    return out


def recruiter_stats(user) -> dict:
    apps = pd.DataFrame(Application.objects.filter(job__recruiter__user=user)
                        .values("id", "status", "match_score", "job__title", "candidate_id"))
    out = {"applications": len(apps)}
    if not len(apps):
        return out
    out["status_distribution"] = _counts(apps["status"])
    out["applications_per_job"] = _counts(apps["job__title"], 10)
    scores = apps["match_score"].dropna().astype(float)
    if len(scores):
        out["match_score_stats"] = {"mean": round(float(scores.mean()), 1), "median": round(float(scores.median()), 1),
                                    "p90": round(float(np.percentile(scores, 90)), 1), "n": int(len(scores))}
        hist, edges = np.histogram(scores, bins=[0, 20, 40, 60, 80, 100])
        out["match_score_histogram"] = [{"label": f"{int(edges[i])}-{int(edges[i + 1])}", "value": int(h)} for i, h in enumerate(hist)]
    skills = pd.DataFrame(CandidateSkill.objects.filter(candidate_id__in=apps["candidate_id"].unique()).values("skill__name"))
    out["applicant_top_skills"] = _counts(skills["skill__name"], 12) if len(skills) else []
    return out
