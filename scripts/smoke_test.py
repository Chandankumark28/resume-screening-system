"""
End-to-end smoke test against RUNNING servers (Django :8000 and FastAPI :8001).
Requires seeded demo data (python manage.py seed_data) and DEMO_PASSWORD in .env.

    python scripts/smoke_test.py [--base http://localhost:8000]
"""
import argparse
import os
import sys
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def check(label, cond, detail=""):
    print(f"[{'PASS' if cond else 'FAIL'}] {label} {detail}")
    return bool(cond)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://localhost:8000")
    p.add_argument("--ai", default="http://localhost:8001")
    a = p.parse_args()
    pw = os.environ["DEMO_PASSWORD"]
    for _ in range(60):  # wait for both servers
        try:
            if httpx.get(a.ai + "/health").status_code == 200 and httpx.get(a.base + "/api/health/").status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(2)
    ok = []
    c = httpx.Client(base_url=a.base, timeout=120)
    h = c.get("/api/health/").json()
    ok.append(check("Django health + DB", h["status"] == "ok", f"(database={h['database']}, ai={h['ai_service']['status']})"))
    ok.append(check("FastAPI docs", httpx.get(a.ai + "/docs").status_code == 200))
    ok.append(check("Frontend landing page", "TalentMatch" in c.get("/").text))
    ok.append(check("Bad login rejected", c.post("/api/auth/login/", json={"email": "candidate@example.com", "password": "wrong"}).status_code == 401))

    tok = c.post("/api/auth/login/", json={"email": "candidate@example.com", "password": pw}).json()
    c.headers["Authorization"] = f"Bearer {tok['access']}"
    with open(ROOT / "data/sample/resumes/rohan_mehta.docx", "rb") as fh:
        up = c.post("/api/resumes/", files={"file": ("rohan_mehta.docx", fh)})
    ok.append(check("Candidate uploads DOCX resume", up.status_code == 201, f"skills={len(up.json().get('analysis', {}).get('skills', []))}"))
    with open(ROOT / "data/sample/resumes/ananya_iyer.pdf", "rb") as fh:
        up = c.post("/api/resumes/", files={"file": ("ananya_iyer.pdf", fh)})
    ok.append(check("Candidate uploads PDF resume", up.status_code == 201, f"category={up.json()['analysis']['predictions']['category']['category']}"))
    recs = c.get("/api/recommendations/").json()
    ok.append(check("Recommendations generated", recs["count"] > 0, f"top={recs['results'][0]['job']['title']} {recs['results'][0]['match_score']}%"))
    job_id = recs["results"][0]["job"]["id"]
    ok.append(check("Skill gap", c.get(f"/api/candidates/me/skill-gap/?job_id={job_id}").status_code == 200))
    ap = c.post("/api/applications/", json={"job": job_id, "cover_letter": "Smoke test"})
    ok.append(check("Apply to job", ap.status_code in (201, 400), f"status={ap.status_code}"))

    rec = httpx.Client(base_url=a.base, timeout=120)
    rtok = rec.post("/api/auth/login/", json={"email": "recruiter@example.com", "password": pw}).json()
    rec.headers["Authorization"] = f"Bearer {rtok['access']}"
    dash = rec.get("/api/recruiters/me/dashboard/").json()
    ok.append(check("Recruiter dashboard", dash["stats"]["jobs_total"] > 0, f"jobs={dash['stats']['jobs_total']} apps={dash['stats']['applications_total']}"))
    my_job = dash["jobs"][0]["id"]
    rank = rec.post(f"/api/jobs/{my_job}/rank-candidates/", json={"scope": "all"})
    ok.append(check("Rank candidates", rank.status_code == 200 and rank.json()["count"] > 0, f"top score={rank.json()['ranking'][0]['match_score']}"))
    ok.append(check("Candidate search", rec.get("/api/candidates/search/?skills=python,django").json()["count"] > 0))
    ok.append(check("Analytics", rec.get("/api/analytics/platform/").status_code == 200 and rec.get("/api/analytics/charts/skill-gap.png").content[:4] == b"\x89PNG"))
    ok.append(check("Candidate blocked from recruiter API", c.get("/api/recruiters/me/dashboard/").status_code == 403))
    print(f"\n{sum(ok)}/{len(ok)} checks passed")
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
