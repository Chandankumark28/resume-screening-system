# Architecture

## Components
| Component | Tech | Responsibility |
|---|---|---|
| Frontend | HTML5, CSS, vanilla JS (`frontend/`) | 14 pages, JWT storage + silent refresh, role-based navigation, CSS charts |
| Main backend | Django 6 + DRF + SimpleJWT (`backend/`) | auth, business logic, permissions, persistence, pagination/search/filtering, analytics |
| AI micro-service | FastAPI + Pydantic (`ai_service/`) | resume parsing, OCR, NLP cleaning, skill extraction, TF-IDF matching, ML/DL inference |
| Database | MySQL (`mysqlclient`) | 11 relational tables (see DATABASE.md) |
| Model store | `trained_models/` | joblib (sklearn), `.keras` (TensorFlow), `.pt` (PyTorch), `metrics.json` |
| File storage | local `MEDIA_ROOT` or **S3** (`USE_S3=true`, django-storages) | uploaded resumes with random names |

Django never imports TensorFlow/PyTorch; it talks to FastAPI over HTTP with a shared `X-API-Key`. This keeps the web tier light and lets the AI tier scale or be redeployed independently.

## Resume upload flow
```
POST /api/resumes/ (multipart, JWT candidate)
 ├─ DRF validation: extension, size ≤ 5 MB, magic bytes (%PDF / PK..)
 ├─ Resume row (status=pending), file stored as resumes/<candidate>/<uuid>.pdf
 └─ ai_client.analyze_resume() ──▶ FastAPI POST /api/v1/resume/analyze
        ├─ validate again (defence in depth)
        ├─ pdfplumber / python-docx text extraction
        │     └─ page without text layer → render 300 DPI → OpenCV (gray, upscale, denoise,
        │        adaptive threshold, deskew) → Tesseract OCR
        ├─ normalise + clean text (URLs, emails, phones, symbols, stop-words)
        ├─ skill extraction (85-skill taxonomy, aliases, boundary-aware regex)
        ├─ education level + experience years (explicit statements / merged date ranges)
        └─ predictions: category (sklearn), readiness (regression), cluster (K-Means),
           Keras category, PyTorch seniority
 ├─ persist: Resume.analysis JSON, CandidateProfile fields, CandidateSkill rows,
 │           ModelPrediction audit rows (single transaction)
 └─ refresh_recommendations(): all active jobs → FastAPI /recommend → JobRecommendation rows
```

## Matching score
`score = 100 × (0.35·cosine(TF-IDF resume, TF-IDF job) + 0.45·required-skill coverage + 0.10·preferred coverage + 0.10·experience fit)`.
The TF-IDF vocabulary/IDF is fitted on training resumes + job postings only. Every component is returned to the UI so the score is explainable.

## Security design
* JWT access (60 min) + rotating refresh tokens (7 days) with blacklist on logout/rotation.
* Role permissions (`IsCandidate`, `IsRecruiter`, `IsJobOwnerOrReadOnly`) and queryset scoping: candidates only see their own resumes/applications; recruiters only their jobs' applicants.
* All secrets from environment variables; `.env` is git-ignored; seed passwords never in code.
* Uploads: size limit, extension + signature checks in both services, random storage names, private S3 ACL.
* Service-to-service API key compared with `secrets.compare_digest`.
* Non-root users in Docker images; MySQL not published to the host in compose.

## Folder structure
```
resume-screening-system/
├── ai_service/                 FastAPI micro-service + all ML code
│   ├── main.py                 endpoints, error handling, API-key auth
│   ├── schemas.py              Pydantic models
│   ├── analyzer.py             orchestration of the analysis pipeline
│   ├── model_registry.py       lazy, thread-safe model loading
│   ├── features.py             feature engineering shared by training & inference
│   ├── resume_parser/          validation, pdf_extractor, docx_extractor, ocr
│   ├── preprocessing/          text_cleaner, image_preprocessing (OpenCV)
│   ├── skill_extraction/       skills_db (taxonomy), extractor
│   ├── recommendation/         TF-IDF matcher, skill gap
│   ├── classification/ regression/ clustering/   scikit-learn models
│   ├── deep_learning/          keras_skill_classifier, cnn_document_classifier, pytorch_profile_classifier
│   └── training/               data_pipeline (cleaning/splits), eda, train_all
├── backend/                    Django project
│   ├── config/                 settings, urls, wsgi/asgi
│   ├── common/                 ai_client, permissions, pagination, exception handler
│   ├── authentication/ candidates/ recruiters/ jobs/ resumes/
│   ├── applications/ recommendations/ analytics/ core/ (seed_data command)
│   └── tests/                  Django unit/API/DB tests
├── frontend/                   14 HTML pages, css/, js/app.js
├── data/raw | processed | sample
├── notebooks/                  01 EDA, 02 model evaluation (executed)
├── trained_models/             model artefacts + metrics.json
├── database/                   setup_mysql.sql, schema.sql
├── tests/ai_service/           pytest suite for FastAPI + ML
├── docker/                     Dockerfile.django, Dockerfile.fastapi, entrypoint, mysql-init
├── scripts/                    dataset generation, MySQL setup, smoke test, screenshots, notebooks, packaging
├── docs/                       documentation, figures/, screenshots/
├── Dockerfile  docker-compose.yml  requirements*.txt  .env.example  .gitignore  README.md
```
