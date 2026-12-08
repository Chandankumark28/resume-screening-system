# Installation & Running

## Prerequisites
| Tool | Version used | Notes |
|---|---|---|
| Python | 3.12 | TensorFlow 2.22 and PyTorch 2.15 provide 3.12 wheels |
| MySQL Server | 8.x / 9.x (tested on 9.6) | or the `mysql` container from docker-compose |
| Git | any | |
| Tesseract OCR | optional | only needed to OCR *scanned* PDFs locally (installed automatically in Docker) |
| Docker Desktop | optional | for `docker compose` |

## One-click start (Windows)

After installing the requirements (section 1), run:

```powershell
powershell -ExecutionPolicy Bypass -File start.ps1
```

The script migrates the database, seeds demo data, starts the AI service (port 8001) and Django (port 8010) in minimized windows, and opens http://127.0.0.1:8010. The generated `.env` uses `DB_ENGINE=sqlite`, so it works without MySQL. To switch to MySQL, run `scripts\setup_mysql.ps1`, set `DB_ENGINE=mysql` in `.env`, then run `scripts\verify_mysql.ps1`. Close the two minimized windows to stop the servers.

## 1. Local installation (Windows PowerShell; Linux/macOS equivalents in brackets)

```powershell
git clone <repo-url> resume-screening-system
```
```powershell
cd resume-screening-system
```
```powershell
py -3.12 -m venv .venv            # [python3.12 -m venv .venv]
```
```powershell
.\.venv\Scripts\Activate.ps1      # [source .venv/bin/activate]
```
```powershell
pip install -r requirements.txt   # includes CPU-only PyTorch via extra index (~1.5 GB total)
```

> Tip: if the project lives in a OneDrive/Dropbox folder, create the virtualenv **outside** it (e.g. `C:\venvs\resume-screening`) so gigabytes of libraries are not synced.

### 2. Configure environment
```powershell
Copy-Item .env.example .env
```
Generate secrets and paste them into `.env` (`DJANGO_SECRET_KEY`, `JWT_SIGNING_KEY`, `MYSQL_PASSWORD`, `AI_SERVICE_API_KEY`, `DEMO_PASSWORD`):
```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### 3. Create the MySQL database and least-privilege user
```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_mysql.ps1
```
(Linux/macOS: `bash scripts/setup_mysql.sh`). You are prompted for **your MySQL root password**; the script creates `resume_screening`, the user `resume_app` with the password from `.env`, and grants rights on `test_resume_screening` for the test-suite.

### 4. Data, models, database
```powershell
python scripts\generate_datasets.py          # synthetic CSVs, document images, sample resumes
```
```powershell
python -m ai_service.training.train_all      # trains all 8 artefacts, writes trained_models/metrics.json (~2 min CPU)
```
```powershell
cd backend
```
```powershell
python manage.py migrate
```
```powershell
python manage.py seed_data                   # skills, demo accounts, 56 synthetic jobs/candidates, applications
```
```powershell
python manage.py createsuperuser             # optional: Django admin at /admin/
```

### 5. Run
Terminal 1 (project root):
```powershell
uvicorn ai_service.main:app --port 8001
```
Terminal 2:
```powershell
cd backend; python manage.py runserver 8000
```
* App: http://localhost:8000 — demo logins `candidate@example.com`, `recruiter@example.com` (password = `DEMO_PASSWORD` in `.env`)
* AI service Swagger UI: http://localhost:8001/docs
* API root: http://localhost:8000/api/

If port 8000 is taken, use `python manage.py runserver 8010` and add `http://localhost:8010` to `CORS_ALLOWED_ORIGINS`.

`AI_SERVICE_MODE=http_with_fallback` (default) means Django calls the FastAPI service over HTTP and, only if it is unreachable, runs the **same** FastAPI app in-process. Use `http` in production.

### Optional: OCR for scanned PDFs on Windows
Install Tesseract (UB-Mannheim build), then set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `.env`.

## 6. Docker Compose
```powershell
Copy-Item .env.example .env    # fill in all secrets, including MYSQL_ROOT_PASSWORD
```
```powershell
docker compose up --build
```
Services: `mysql` (8.4, internal only), `ai_service` (:8001, includes Tesseract), `backend` (:8000, gunicorn; runs migrations and — when `SEED_ON_START=true` — seed data on start). Stop with `docker compose down` (add `-v` to delete the database volume).

## 7. Tests
```powershell
python -m pytest                                  # FastAPI + ML tests (project root)
```
```powershell
cd backend; python manage.py test tests           # Django tests (uses test_resume_screening on MySQL)
```
```powershell
python scripts\smoke_test.py --base http://localhost:8000    # end-to-end against running servers
```

## Troubleshooting
| Symptom | Fix |
|---|---|
| `Access denied for user 'resume_app'` | re-run `scripts\setup_mysql.ps1`; check `MYSQL_PASSWORD` in `.env` |
| `Model 'x' not found` (HTTP 503) | run `python -m ai_service.training.train_all` |
| Scanned PDF returns warning "Tesseract OCR engine is not installed" | install Tesseract or use Docker |
| `ImproperlyConfigured: DJANGO_SECRET_KEY is required` | `.env` missing or not in project root |
| Without MySQL (quick demo only) | set `DB_ENGINE=sqlite` — documented fallback, not the target database |
