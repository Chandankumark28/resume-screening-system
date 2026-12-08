"""
Generate CLEARLY LABELLED SYNTHETIC datasets for the project.

No real people or companies are represented. Everything produced here is
randomly generated from the skill taxonomy so the project can be run end to
end without downloading licensed data. Real-world performance of models
trained on this data is NOT claimed anywhere in the project.

Outputs
  data/raw/synthetic_resumes.csv        candidate profiles + generated resume text
  data/raw/synthetic_jobs.csv           job postings
  data/raw/synthetic_applications.csv   candidate -> job applications
  data/raw/documents/<class>/*.png      synthetic scanned document images (CNN)
  data/sample/resumes/*.pdf|*.docx      sample resumes for upload testing
  data/sample/documents/*.png           sample images for the CNN endpoint

Usage:  python scripts/generate_datasets.py [--seed 42]
"""
from __future__ import annotations

import argparse
import random
import sys
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai_service.skill_extraction.skills_db import (  # noqa: E402
    CATEGORIES, CATEGORY_SKILLS, EDUCATION_LEVELS, SKILL_LIST, SOFT_SKILLS,
)

RAW = ROOT / "data" / "raw"
SAMPLE = ROOT / "data" / "sample"

FIRST_NAMES = ["Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Sneha", "Arjun", "Kavya", "Rahul", "Meera",
               "Daniel", "Sofia", "Liam", "Emma", "Noah", "Olivia", "Ethan", "Ava", "Lucas", "Mia",
               "Karan", "Divya", "Imran", "Fatima", "Chen", "Yuki", "Mateo", "Zara", "Ishaan", "Nisha"]
LAST_NAMES = ["Sharma", "Patel", "Reddy", "Iyer", "Gupta", "Nair", "Khan", "Singh", "Das", "Menon",
              "Smith", "Garcia", "Brown", "Lee", "Martin", "Lopez", "Wilson", "Kim", "Silva", "Novak"]
COMPANIES = ["Northwind Analytics", "Bluepeak Systems", "Quantix Labs", "Cedar Cloudworks", "Orbitly",
             "Lumen Data Co", "Pixelforge Studio", "Ironclad Software", "Greenleaf Health Tech",
             "Skyline Fintech", "Nimbus Logistics", "Vertex Retail Digital", "Helios Energy IT",
             "Sparrow Mobile", "Trellis EdTech"]
CITIES = ["Bengaluru", "Hyderabad", "Pune", "Chennai", "Mumbai", "Delhi NCR", "Kolkata", "Remote"]
UNIVERSITIES = ["State Institute of Technology", "City University", "National College of Engineering",
                "Metropolitan University", "Institute of Applied Sciences"]
DEGREES = {
    "Diploma": ["Diploma in Computer Engineering", "Diploma in Information Technology"],
    "Bachelor": ["B.Tech in Computer Science", "Bachelor of Science in Information Technology", "BCA", "B.E. in Electronics"],
    "Master": ["M.Tech in Computer Science", "Master of Science in Data Science", "MCA", "MBA in Business Analytics"],
    "PhD": ["PhD in Computer Science", "PhD in Machine Learning"],
}
TITLE_VARIANTS = {
    "Backend Developer": ["Backend Developer", "Python Developer", "Django Developer", "Java Backend Engineer", "API Engineer"],
    "Frontend Developer": ["Frontend Developer", "React Developer", "UI Engineer", "Angular Developer"],
    "Full Stack Developer": ["Full Stack Developer", "MERN Stack Developer", "Software Engineer - Full Stack"],
    "Data Analyst": ["Data Analyst", "Business Intelligence Analyst", "Reporting Analyst", "Junior Data Analyst"],
    "Machine Learning Engineer": ["Machine Learning Engineer", "Data Scientist", "AI Engineer", "NLP Engineer"],
    "DevOps Engineer": ["DevOps Engineer", "Site Reliability Engineer", "Cloud Engineer", "Platform Engineer"],
    "Mobile Developer": ["Android Developer", "iOS Developer", "Flutter Developer", "Mobile App Developer"],
}
ACTIVITIES = {
    "Backend Developer": ["built REST APIs for an order management platform", "optimised SQL queries cutting latency",
                          "designed microservices with JWT based authentication", "wrote unit tests for payment services"],
    "Frontend Developer": ["developed responsive dashboards", "migrated a legacy UI to component architecture",
                           "improved Lighthouse performance score", "built a reusable design system"],
    "Full Stack Developer": ["delivered end-to-end features from database to UI", "built an e-commerce storefront",
                             "integrated third-party payment APIs", "containerised services for deployment"],
    "Data Analyst": ["created weekly KPI dashboards for management", "cleaned and merged sales datasets",
                     "performed cohort and funnel analysis", "automated monthly Excel reports"],
    "Machine Learning Engineer": ["trained classification models for churn prediction", "deployed NLP models as APIs",
                                  "built an image classification pipeline", "tuned hyperparameters and tracked experiments"],
    "DevOps Engineer": ["automated CI/CD pipelines", "managed Kubernetes clusters in production",
                        "wrote Terraform modules for cloud infrastructure", "set up monitoring and alerting"],
    "Mobile Developer": ["published apps with 50k+ downloads", "implemented offline sync with Firebase",
                         "built cross-platform screens", "integrated push notifications and REST APIs"],
}


# ---------------------------------------------------------------- candidates
def sample_candidate_skills(rng: random.Random, category: str) -> list[str]:
    pool = CATEGORY_SKILLS[category]
    core = rng.sample(pool, rng.randint(4, min(10, len(pool))))
    others = [s for s in SKILL_LIST if s not in pool and s not in SOFT_SKILLS]
    noise = rng.sample(others, rng.randint(0, 3))  # cross-domain skills create realistic overlap
    soft = rng.sample(SOFT_SKILLS, rng.randint(0, 2))
    return sorted(set(core + noise + soft))


def readiness_formula(years, edu_idx, n_skills, projects, certs, demand_ratio, rng: np.random.Generator) -> float:
    """Synthetic ground truth for the regression experiment (documented in docs/ML_MODELS.md).

    This is an invented formula plus Gaussian noise; it is NOT a real hiring signal.
    """
    score = (18 + 5.5 * min(years, 10) + 4.5 * edu_idx + 1.4 * min(n_skills, 20)
             + 2.8 * min(projects, 8) + 2.0 * min(certs, 5) + 12 * demand_ratio
             + rng.normal(0, 5))
    return float(np.clip(score, 0, 100))


def build_resume_text(rng: random.Random, name: str, category: str, skills: list[str], years: float,
                      edu_level: str, projects: int, certs: int) -> str:
    title = rng.choice(TITLE_VARIANTS[category])
    lines = [name, f"{title} | {rng.choice(CITIES)}",
             f"{name.split()[0].lower()}.{name.split()[1].lower()}@example.com | +91 98{rng.randint(10000000, 99999999)}",
             "SUMMARY",
             f"{title} with {years:g} years of experience. Passionate about {rng.choice(skills)} and {rng.choice(skills)}.",
             "SKILLS", ", ".join(skills), "EXPERIENCE"]
    end_year = date.today().year
    remaining = years
    while remaining > 0.4:
        span = min(remaining, rng.choice([1, 1.5, 2, 3, 4]))
        start = end_year - span
        end_text = "Present" if end_year == date.today().year else str(end_year)
        lines.append(f"{rng.choice(TITLE_VARIANTS[category])} - {rng.choice(COMPANIES)} ({int(start)} - {end_text})")
        lines.append(f"Responsible for: {rng.choice(ACTIVITIES[category])} using {rng.choice(skills)}.")
        end_year = int(start)
        remaining -= span
    if edu_level != "None":
        grad = date.today().year - int(years) - rng.randint(0, 2)
        lines += ["EDUCATION", f"{rng.choice(DEGREES[edu_level])}, {rng.choice(UNIVERSITIES)}, {grad - 4} - {grad}"]
    lines.append("PROJECTS")
    for i in range(projects):
        lines.append(f"Project {i + 1}: {rng.choice(ACTIVITIES[category])} with {rng.choice(skills)}")
    if certs:
        lines.append("CERTIFICATIONS")
        lines += [f"Certified {rng.choice(skills).title()} Practitioner" for _ in range(certs)]
    return "\n".join(lines)


def generate_resumes(n: int, seed: int, demand_skills: set[str]) -> pd.DataFrame:
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        category = rng.choice(CATEGORIES)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        skills = sample_candidate_skills(rng, category)
        years = round(float(np.clip(nrng.gamma(2.0, 1.8), 0, 20)), 1)
        edu_level = rng.choices(EDUCATION_LEVELS, weights=[3, 10, 55, 27, 5])[0]
        projects = int(np.clip(nrng.poisson(3), 0, 10))
        certs = int(np.clip(nrng.poisson(1.2), 0, 6))
        demand_ratio = len(set(skills) & demand_skills) / max(len(skills), 1)
        rows.append({
            "candidate_id": f"SYN-C{i + 1:05d}",
            "name": name,
            "category": category,
            "skills": ";".join(skills),
            "num_skills": len(skills),
            "years_experience": years,
            "education_level": edu_level,
            "num_projects": projects,
            "num_certifications": certs,
            "location": rng.choice(CITIES),
            "resume_text": build_resume_text(rng, name, category, skills, years, edu_level, projects, certs),
            "readiness_score": round(readiness_formula(
                years, EDUCATION_LEVELS.index(edu_level), len(skills), projects, certs, demand_ratio, nrng), 2),
            "is_synthetic": True,
        })
    df = pd.DataFrame(rows)
    # Inject realistic data-quality problems so the cleaning step is meaningful.
    for col, frac in [("education_level", 0.04), ("years_experience", 0.03), ("location", 0.05), ("num_projects", 0.02)]:
        idx = df.sample(frac=frac, random_state=seed + len(col)).index
        df.loc[idx, col] = np.nan
    dupes = df.sample(frac=0.03, random_state=seed)
    return pd.concat([df, dupes], ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)


# ---------------------------------------------------------------------- jobs
def generate_jobs(n: int, seed: int) -> pd.DataFrame:
    rng = random.Random(seed + 1)
    rows = []
    for i in range(n):
        category = rng.choice(CATEGORIES)
        pool = CATEGORY_SKILLS[category]
        required = rng.sample(pool, rng.randint(4, 7))
        preferred = rng.sample([s for s in pool if s not in required] + SOFT_SKILLS, 2)
        title = rng.choice(TITLE_VARIANTS[category])
        level = rng.choices(["Junior", "Mid", "Senior"], weights=[3, 4, 3])[0]
        min_exp = {"Junior": rng.choice([0, 1]), "Mid": rng.choice([2, 3, 4]), "Senior": rng.choice([5, 6, 8])}[level]
        base = {"Junior": 4, "Mid": 9, "Senior": 18}[level] * 100000
        company = rng.choice(COMPANIES)
        description = (
            f"{company} is hiring a {level} {title}. You will {rng.choice(ACTIVITIES[category])} and "
            f"{rng.choice(ACTIVITIES[category])}. Required skills: {', '.join(required)}. "
            f"Nice to have: {', '.join(preferred)}. Minimum {min_exp} years of experience."
        )
        rows.append({
            "job_id": f"SYN-J{i + 1:04d}", "title": f"{level} {title}", "company": company, "category": category,
            "location": rng.choice(CITIES), "employment_type": rng.choices(["Full-time", "Contract", "Internship"], [8, 1, 1])[0],
            "min_experience": min_exp, "salary_min": base, "salary_max": int(base * rng.uniform(1.3, 1.8)),
            "required_skills": ";".join(required), "preferred_skills": ";".join(preferred),
            "description": description, "is_synthetic": True,
        })
    return pd.DataFrame(rows)


def generate_applications(resumes: pd.DataFrame, jobs: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    rng = random.Random(seed + 2)
    cands = resumes.drop_duplicates("candidate_id")
    by_cat = jobs.groupby("category")["job_id"].apply(list).to_dict()
    rows = []
    for k in range(n):
        c = cands.iloc[rng.randrange(len(cands))]
        # 75% of applications go to the candidate's own category.
        cat = c["category"] if rng.random() < 0.75 else rng.choice(CATEGORIES)
        job_id = rng.choice(by_cat[cat])
        status = rng.choices(["applied", "reviewing", "shortlisted", "rejected", "hired"], [30, 25, 20, 20, 5])[0]
        rows.append({"application_id": f"SYN-A{k + 1:05d}", "candidate_id": c["candidate_id"], "job_id": job_id,
                     "status": status, "days_since_applied": rng.randint(0, 120), "is_synthetic": True})
    return pd.DataFrame(rows).drop_duplicates(["candidate_id", "job_id"])


# ----------------------------------------------------------- document images
def _text_line(img, x, y, width, thickness, color):
    """Draw a 'line of text' as a run of short word blocks (looks like text at low resolution)."""
    cx = x
    while cx < x + width:
        w = random.randint(8, 34)
        cv2.line(img, (cx, y), (min(cx + w, x + width), y), color, thickness)
        cx += w + random.randint(4, 9)


def draw_resume(h=320, w=240) -> np.ndarray:
    img = np.full((h, w), 255, np.uint8)
    y = random.randint(14, 24)
    _text_line(img, 16, y, random.randint(90, 150), 5, 20)          # name, bold
    y += 14
    _text_line(img, 16, y, random.randint(120, 200), 1, 90)          # contact line
    two_col = random.random() < 0.35
    right = w - 16 if not two_col else int(w * 0.62)
    if two_col:  # side bar with skill list
        cv2.rectangle(img, (int(w * 0.66), y + 8), (w - 8, h - 10), random.randint(215, 240), -1)
        for yy in range(y + 20, h - 20, 12):
            _text_line(img, int(w * 0.69), yy, random.randint(25, 55), 1, 70)
    y += 18
    while y < h - 30:
        _text_line(img, 16, y, random.randint(50, 80), 3, 30)        # section header
        cv2.line(img, (16, y + 5), (right, y + 5), 120, 1)
        y += 16
        for _ in range(random.randint(2, 5)):
            indent = 16 + random.choice([0, 0, 8])
            _text_line(img, indent, y, random.randint(80, right - indent), 1, 60)
            y += 9
        y += 8
    return img


def draw_certificate(h=240, w=320) -> np.ndarray:
    img = np.full((h, w), random.randint(235, 255), np.uint8)
    cv2.rectangle(img, (6, 6), (w - 7, h - 7), 40, random.randint(3, 6))
    cv2.rectangle(img, (14, 14), (w - 15, h - 15), 90, 1)
    cy = random.randint(45, 60)
    tw = random.randint(150, 220)
    _text_line(img, (w - tw) // 2, cy, tw, 8, 30)                    # big title
    for k in range(random.randint(2, 4)):
        lw = random.randint(120, 240)
        _text_line(img, (w - lw) // 2, cy + 35 + k * 16, lw, 2 if k == 1 else 1, 70)
    seal = (random.randint(50, 90), h - random.randint(45, 60))
    cv2.circle(img, seal, random.randint(18, 26), 60, -1 if random.random() < 0.5 else 3)
    cv2.line(img, (w - 130, h - 45), (w - 40, h - 45), 50, 1)       # signature line
    pts = np.array([[w - 125 + i * 9, h - 52 + random.randint(-6, 6)] for i in range(10)], np.int32)
    cv2.polylines(img, [pts], False, 30, 1)
    img = cv2.resize(img, (240, 320)) if random.random() < 0.3 else img  # some portrait certificates
    return img


def draw_other(h=320, w=240) -> np.ndarray:
    kind = random.choice(["table", "photo", "receipt", "slide"])
    img = np.full((h, w), 255, np.uint8)
    if kind == "table":
        rows, cols = random.randint(8, 18), random.randint(3, 6)
        top = random.randint(30, 60)
        for r in range(rows + 1):
            cv2.line(img, (10, top + r * 14), (w - 10, top + r * 14), 80, 1)
        for c in range(cols + 1):
            x = 10 + c * (w - 20) // cols
            cv2.line(img, (x, top), (x, top + rows * 14), 80, 1)
        _text_line(img, 10, 18, 100, 4, 30)
    elif kind == "photo":
        img = np.uint8(np.clip(cv2.GaussianBlur(np.random.randint(0, 255, (h, w)).astype(np.uint8), (0, 0), 25) * 1.8 - 80, 0, 255))
        for _ in range(random.randint(2, 5)):
            cv2.circle(img, (random.randint(0, w), random.randint(0, h)), random.randint(15, 60), random.randint(0, 255), -1)
    elif kind == "receipt":
        img[:, :] = 0
        x0, x1 = w // 2 - 50, w // 2 + 50
        img[:, x0:x1] = 245
        for y in range(20, h - 20, 10):
            _text_line(img, x0 + 6, y, random.randint(40, 85), 1, 60)
    else:  # presentation slide: big title + bullets + a chart block
        img[:, :] = random.randint(180, 250)
        _text_line(img, 20, 30, 160, 7, 20)
        for k in range(4):
            cv2.circle(img, (26, 70 + k * 22), 3, 40, -1)
            _text_line(img, 36, 70 + k * 22, random.randint(60, 120), 2, 50)
        for b in range(5):
            bh = random.randint(20, 90)
            cv2.rectangle(img, (40 + b * 30, h - 20 - bh), (60 + b * 30, h - 20), random.randint(30, 120), -1)
    return img


def augment(img: np.ndarray) -> np.ndarray:
    """Simulate scanning: slight rotation, blur, noise and contrast changes."""
    h, w = img.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), random.uniform(-4, 4), random.uniform(0.95, 1.05))
    img = cv2.warpAffine(img, m, (w, h), borderValue=random.randint(200, 255))
    if random.random() < 0.5:
        img = cv2.GaussianBlur(img, (3, 3), 0)
    noise = np.random.normal(0, random.uniform(2, 12), img.shape)
    img = np.clip(img.astype(np.float32) * random.uniform(0.85, 1.05) + noise, 0, 255).astype(np.uint8)
    return img


def generate_document_images(per_class: int, seed: int):
    random.seed(seed)
    np.random.seed(seed)
    drawers = {"resume": draw_resume, "certificate": draw_certificate, "other": draw_other}
    for label, fn in drawers.items():
        out = RAW / "documents" / label
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.png"):
            old.unlink()
        for i in range(per_class):
            img = augment(fn())
            img = cv2.resize(img, (128, 160), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out / f"{label}_{i:04d}.png"), img)
    # A few full-resolution samples for manually testing the CNN endpoint.
    (SAMPLE / "documents").mkdir(parents=True, exist_ok=True)
    random.seed(seed + 99)
    for label, fn in drawers.items():
        cv2.imwrite(str(SAMPLE / "documents" / f"sample_{label}.png"), augment(fn()))


# ------------------------------------------------------------ sample resumes
SAMPLE_PROFILES = [
    ("Ananya Iyer", "Machine Learning Engineer", ["python", "machine learning", "scikit-learn", "tensorflow", "pytorch", "nlp", "pandas", "numpy", "docker", "sql"], 3.5, "Master", 4, 2),
    ("Rohan Mehta", "Backend Developer", ["python", "django", "django rest framework", "rest api", "mysql", "redis", "docker", "git", "jwt", "linux"], 4, "Bachelor", 3, 1),
    ("Sofia Garcia", "Data Analyst", ["sql", "excel", "power bi", "tableau", "python", "pandas", "statistics", "data visualization"], 2, "Bachelor", 3, 1),
    ("Liam Novak", "Frontend Developer", ["html", "css", "javascript", "typescript", "react", "redux", "tailwind css", "jest", "figma", "git"], 1.5, "Diploma", 2, 0),
    ("Karan Singh", "DevOps Engineer", ["aws", "docker", "kubernetes", "terraform", "jenkins", "ci/cd", "linux", "bash", "python", "monitoring"], 6, "Bachelor", 2, 3),
    ("Zara Khan", "Full Stack Developer", ["javascript", "react", "node.js", "express", "mongodb", "html", "css", "docker", "git", "rest api"], 2.5, "Bachelor", 5, 1),
]


def generate_sample_resumes(seed: int):
    from docx import Document
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    rng = random.Random(seed)
    out = SAMPLE / "resumes"
    out.mkdir(parents=True, exist_ok=True)
    texts = {}
    for i, (name, cat, skills, years, edu, projects, certs) in enumerate(SAMPLE_PROFILES):
        text = build_resume_text(rng, name, cat, skills, years, edu, projects, certs)
        texts[name] = text
        stem = name.lower().replace(" ", "_")
        if i % 2 == 0:  # PDF via reportlab (digital text layer)
            c = canvas.Canvas(str(out / f"{stem}.pdf"), pagesize=A4)
            y = 800
            for line in text.splitlines():
                bold = line.isupper() or line == name
                c.setFont("Helvetica-Bold" if bold else "Helvetica", 13 if line == name else 10)
                c.drawString(50, y, line[:110])
                y -= 16 if bold else 13
                if y < 50:
                    c.showPage()
                    y = 800
            c.save()
        else:  # DOCX via python-docx
            d = Document()
            for line in text.splitlines():
                if line == name:
                    d.add_heading(line, level=1)
                elif line.isupper():
                    d.add_heading(line.title(), level=2)
                else:
                    d.add_paragraph(line)
            d.save(str(out / f"{stem}.docx"))
    # Scanned resume: render text to an image, then embed ONLY the image in a PDF (no text layer).
    name = SAMPLE_PROFILES[1][0]
    page = np.full((1400, 1000), 255, np.uint8)
    y = 60
    for line in texts[name].splitlines():
        cv2.putText(page, line[:70], (50, y), cv2.FONT_HERSHEY_SIMPLEX, 0.75, 0, 2, cv2.LINE_AA)
        y += 38
    page = augment(page)
    img_path = out / "_scan_tmp.png"
    cv2.imwrite(str(img_path), page)
    c = canvas.Canvas(str(out / "scanned_resume_rohan_mehta.pdf"), pagesize=A4)
    c.drawImage(ImageReader(str(img_path)), 20, 20, width=555, height=800)
    c.save()
    img_path.unlink()
    # Invalid file for negative upload tests.
    (out / "not_a_resume.txt").write_text("This is a plain text file, not a PDF or DOCX resume.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--candidates", type=int, default=2000)
    parser.add_argument("--jobs", type=int, default=350)
    parser.add_argument("--images-per-class", type=int, default=400)
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    jobs = generate_jobs(args.jobs, args.seed)
    # Demand = skills that appear as required in at least 5% of job postings.
    demand_counts = pd.Series(";".join(jobs["required_skills"]).split(";")).value_counts()
    demand_skills = set(demand_counts[demand_counts >= 0.05 * len(jobs)].index)
    resumes = generate_resumes(args.candidates, args.seed, demand_skills)
    apps = generate_applications(resumes, jobs, 4000, args.seed)

    jobs.to_csv(RAW / "synthetic_jobs.csv", index=False)
    resumes.to_csv(RAW / "synthetic_resumes.csv", index=False)
    apps.to_csv(RAW / "synthetic_applications.csv", index=False)
    generate_document_images(args.images_per_class, args.seed)
    generate_sample_resumes(args.seed)
    print(f"resumes: {len(resumes)} rows (incl. injected duplicates), jobs: {len(jobs)}, applications: {len(apps)}")
    print(f"document images: {args.images_per_class} per class -> {RAW / 'documents'}")
    print(f"sample resumes -> {SAMPLE / 'resumes'}")


if __name__ == "__main__":
    main()
