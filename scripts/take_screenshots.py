"""
Capture screenshots of every frontend page from the RUNNING app (uses the installed
Microsoft Edge or Chrome through Playwright, so no browser download is required).

    python scripts/take_screenshots.py --base http://localhost:8000
"""
import argparse
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"
load_dotenv(ROOT / ".env")

PUBLIC = [("01_landing", "/"), ("02_register", "/register.html"), ("03_login", "/login.html")]
CANDIDATE = [("04_candidate_dashboard", "/candidate-dashboard.html"), ("05_resume_upload", "/resume-upload.html"),
             ("06_resume_analysis", "/resume-analysis.html"), ("07_skill_gap", "/skill-gap.html"),
             ("08_recommended_jobs", "/recommended-jobs.html"), ("09_job_details", "/job-details.html?id={job}"),
             ("10_application_history", "/applications.html")]
RECRUITER = [("11_recruiter_dashboard", "/recruiter-dashboard.html"), ("12_job_management", "/job-management.html"),
             ("13_candidate_search", "/candidate-search.html?job={myjob}"), ("14_analytics_dashboard", "/analytics.html")]


def tokens(base, email):
    return httpx.post(f"{base}/api/auth/login/", json={"email": email, "password": os.environ["DEMO_PASSWORD"]}, timeout=60).json()


def shoot(browser, base, pages, auth=None, fmt=None):
    ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    page = ctx.new_page()
    if auth:
        page.goto(base + "/login.html")
        page.evaluate("""(d) => { localStorage.setItem('access', d.access); localStorage.setItem('refresh', d.refresh);
                                 localStorage.setItem('user', JSON.stringify(d.user)); }""", auth)
    for name, path in pages:
        page.goto(base + path.format(**(fmt or {})))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
        print("saved", name)
    ctx.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://localhost:8000")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cand = tokens(a.base, "candidate@example.com")
    rec = tokens(a.base, "recruiter@example.com")
    job = httpx.get(f"{a.base}/api/recommendations/", headers={"Authorization": f"Bearer {cand['access']}"}).json()["results"][0]["job"]["id"]
    myjob = httpx.get(f"{a.base}/api/recruiters/me/dashboard/", headers={"Authorization": f"Bearer {rec['access']}"}).json()["jobs"][0]["id"]
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="msedge")
        except Exception:
            browser = pw.chromium.launch(channel="chrome")
        shoot(browser, a.base, PUBLIC)
        shoot(browser, a.base, CANDIDATE, cand, {"job": job})
        shoot(browser, a.base, RECRUITER, rec, {"myjob": myjob})
        browser.close()


if __name__ == "__main__":
    main()
