# TalentMatch AI — AI-Powered Resume Screening & Job Recommendation System

A full-stack recruitment platform. Candidates upload resumes. The system extracts skills, education and experience, analyses the profile with machine-learning models and recommends jobs with an explainable match percentage. Recruiters publish jobs, rank applicants against job requirements, search the talent pool by skills and view analytics.

> **Honesty note.** All training data is **synthetic** and clearly labelled (`scripts/generate_datasets.py`). No real people or companies are represented. Model metrics show how well the models learn the generator's patterns. They are **not** estimates of real-world performance. The readiness score is **experimental** and must never be used as a hiring decision.

![Candidate resume analysis](docs/screenshots/06_resume_analysis.png)

## Architecture at a glance

```
Browser (HTML/CSS/JS SPA pages)
   │  JWT (Bearer)
   ▼
Django + Django REST Framework  ──HTTP + X-API-Key──▶  FastAPI AI service
(auth, candidates, recruiters,                         (resume parsing, OCR, skill extraction,
 jobs, resumes, applications,                           TF-IDF matching, scikit-learn, Keras,
 recommendations, analytics)                            CNN, PyTorch models)
   │                                                        │
   ▼                                                        ▼
MySQL 8/9 (11 tables)                                 trained_models/ (joblib, .keras, .pt)
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Features

| Candidate | Recruiter / Admin |
|---|---|
| Registration, login, JWT with refresh and logout blacklist | Registration, login, recruiter dashboard |
| Profile with manual skills | Create, edit, deactivate and delete jobs (required and preferred skills) |
| PDF/DOCX upload, validation, text extraction, OCR for scans | View applicants per job, update status and notes |
| Skill, education and experience extraction; resume analysis | Rank applicants or the whole talent pool for a job (TF-IDF + coverage) |
| Skill-gap analysis (against a job or the market) | Search candidates by skills, experience, category and education |
| Recommended jobs with match percentage and its components | View a candidate's resume analysis and stored model predictions |
| Apply, view application history, withdraw | Analytics: demand vs. supply, funnels, score distributions, PNG charts |

## Easiest way to run it (Windows)

After installing the requirements once (see below), run this from the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File start.ps1
```

It prepares the database, loads demo data, starts both services and opens http://127.0.0.1:8010 in your browser. It uses SQLite by default, so no MySQL setup is needed. Log in as `candidate@example.com` or `recruiter@example.com` with the `DEMO_PASSWORD` value from `.env`.

To use MySQL instead, run `scripts\setup_mysql.ps1` (it asks for your MySQL root password), set `DB_ENGINE=mysql` in `.env`, and check it with `scripts\verify_mysql.ps1`.

## Full manual setup (Windows PowerShell)

```powershell
git clone <your-repo-url> resume-screening-system
```
```powershell
cd resume-screening-system
```
```powershell
py -3.12 -m venv .venv
```
```powershell
.\.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env   # then edit secrets (see docs/INSTALLATION.md)
```
```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_mysql.ps1   # prompts for your MySQL root password
```
```powershell
python scripts\generate_datasets.py
```
```powershell
python -m ai_service.training.train_all
```
```powershell
cd backend; python manage.py migrate; python manage.py seed_data; cd ..
```
Start the two services in two terminals:
```powershell
uvicorn ai_service.main:app --port 8001
```
```powershell
cd backend; python manage.py runserver 8000
```
Open http://localhost:8000. Log in as `candidate@example.com` or `recruiter@example.com`, using the `DEMO_PASSWORD` value from `.env`. AI service docs are at http://localhost:8001/docs.

**Docker:** `docker compose up --build` runs MySQL, the AI service and Django (see [docs/INSTALLATION.md](docs/INSTALLATION.md)).

## Documentation

| Document | Contents |
|---|---|
| [INSTALLATION.md](docs/INSTALLATION.md) | Exact install and run commands (local and Docker), troubleshooting |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, request flows, folder structure, design decisions |
| [API.md](docs/API.md) | Every Django REST and FastAPI endpoint |
| [DATABASE.md](docs/DATABASE.md) | MySQL schema, keys, relationships, indexes ([database/schema.sql](database/schema.sql)) |
| [ML_MODELS.md](docs/ML_MODELS.md) | Data pipeline, EDA findings, statistics, every model and its measured metrics |
| [TESTING.md](docs/TESTING.md) | Test suites and results |
| [AWS_DEPLOYMENT.md](docs/AWS_DEPLOYMENT.md) | EC2, RDS MySQL, S3, IAM, security — step by step |
| [TECHNOLOGIES.md](docs/TECHNOLOGIES.md) | Where and how each technology is used, plus the end-to-end workflow |
| [GITHUB.md](docs/GITHUB.md) | Publishing to GitHub |
| [PROJECT_SUMMARY.md](docs/PROJECT_SUMMARY.md) | Resume-ready project description |

## Measured results (synthetic data, held-out test split)

| Model | Metric |
|---|---|
| Category classifier (scikit-learn LogisticRegression, chosen on validation) | accuracy 0.990, macro-F1 0.990 |
| Readiness regression (GradientBoosting, experimental) | MAE 4.30, RMSE 5.73, R² 0.828 (baseline MAE 11.31) |
| K-Means skill clusters (k=7 by silhouette) | test silhouette 0.371 |
| Keras MLP category classifier | accuracy 0.993, macro-F1 0.993 |
| Keras CNN document-type classifier (synthetic images) | accuracy 1.000 |
| PyTorch seniority classifier (digit-free text) | accuracy 0.608, macro-F1 0.574 (majority baseline 0.461) |

The values come from `trained_models/metrics.json`, which is written by the training run. The high classification scores reflect how separable the synthetic skill pools are.

## Known limitations

* **OCR** requires the Tesseract binary. It is installed in the AI Docker image. On a machine without it, scanned PDFs return a clear warning and never invented text.
* The datasets are synthetic, so real-world accuracy has not been measured.
* Docker and AWS configurations are provided and documented. Whether they were run in this build environment is stated in [docs/TESTING.md](docs/TESTING.md).

## License

MIT. Synthetic data is free to use.
