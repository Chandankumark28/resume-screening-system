# Technologies — where and how each is used

| Technology | Where | What it does in this project |
|---|---|---|
| **Python** | everywhere | single language for backend, AI service, data science and scripts |
| **SQL / MySQL** | `backend/*/models.py`, `database/` | 11 normalised tables, FKs, unique constraints, composite indexes; raw SQL in `setup_mysql.sql` and `schema.sql`; MySQL driver `mysqlclient` |
| **Django** | `backend/` | project, ORM, migrations, admin, management command `seed_data`, file storage abstraction |
| **Django REST Framework** | `backend/*/serializers.py, views.py` | serializers with validation, ViewSets/generic views, routers, permissions, pagination, search/filter/ordering, custom exception envelope |
| **JWT** | SimpleJWT | access + rotating refresh tokens, blacklist on logout, role claim |
| **FastAPI** | `ai_service/main.py` | separate inference micro-service, OpenAPI docs, API-key dependency, custom exception handlers |
| **Pydantic** | `ai_service/schemas.py` | request validation (ranges, enums, lengths, normalisation) |
| **REST APIs** | both services | Django calls FastAPI over HTTP (`common/ai_client.py`) |
| **NumPy** | features, matcher, analytics, image arrays | multi-hot vectors, histograms, percentiles, image tensors |
| **Pandas** | data pipeline, EDA, analytics service, seed | loading, cleaning, dedupe, imputation, groupby/crosstab, aggregations for dashboards |
| **Matplotlib / Seaborn** | `training/eda.py`, notebooks, `analytics/charts.py` | EDA figures, confusion matrices, server-rendered PNG charts |
| **EDA / Statistics (SciPy)** | `training/eda.py`, notebook 01 | describe, skewness, ANOVA, χ², Pearson, Spearman, Welch t-test |
| **Scikit-learn** | classification, regression, clustering, recommendation | TfidfVectorizer, ColumnTransformer/Pipeline, LogisticRegression/LinearSVC/RandomForest, Ridge/RF/GradientBoosting, TruncatedSVD + KMeans, metrics |
| **TF-IDF + cosine similarity** | `recommendation/matcher.py` | job recommendation & candidate ranking |
| **Feature engineering** | `ai_service/features.py` | education ordinal, demand ratio, skill counts, multi-hot, TF-IDF |
| **Model evaluation** | training modules | accuracy, precision, recall, F1, confusion matrix, MAE, RMSE, R², silhouette, ARI, baselines |
| **TensorFlow / Keras** | `deep_learning/keras_skill_classifier.py` | MLP category classifier |
| **CNN (Keras)** | `deep_learning/cnn_document_classifier.py` | document-image classifier |
| **PyTorch** | `deep_learning/pytorch_profile_classifier.py` | seniority MLP with manual training loop |
| **OpenCV** | `preprocessing/image_preprocessing.py`, dataset generator | grayscale, resize, denoise, threshold, deskew, drawing synthetic documents |
| **OCR (Tesseract via pytesseract)** | `resume_parser/ocr.py` | text from scanned PDF pages |
| **pdfplumber / python-docx** | `resume_parser/` | text extraction |
| **joblib** | model registry | persisting sklearn models |
| **Git / GitHub** | repo | `.gitignore`, see GITHUB.md |
| **VS Code** | `.vscode/` | launch configs (Django, FastAPI, training) and pytest settings |
| **Docker** | `docker/`, `Dockerfile`, `docker-compose.yml` | images for Django and FastAPI, MySQL service, health checks, non-root users |
| **AWS** | `docs/AWS_DEPLOYMENT.md`, S3 settings | EC2, RDS MySQL, S3 storage via django-storages, IAM roles |

## End-to-end workflow
1. **Data** — `generate_datasets.py` creates labelled synthetic data → `data_pipeline` cleans, dedupes, splits and imputes without leakage → `eda.py` + notebooks analyse it.
2. **Training** — `train_all.py` fits the TF-IDF recommender, selects the best classifier/regressor on validation, picks k for K-Means, trains the Keras MLP, CNN and PyTorch MLP, evaluates once on test and saves artefacts + `metrics.json`.
3. **Serving** — FastAPI loads models lazily; Django (the system of record) calls it.
4. **Candidate** registers → uploads resume → Django validates & stores → FastAPI extracts text (OCR if scanned), cleans it, extracts skills/education/experience and runs the models → Django saves analysis, skills and predictions to MySQL → recommendations are computed against all active jobs → candidate sees analysis, skill gap, recommended jobs with match %, applies.
5. **Recruiter** posts jobs (skills normalised into the `skills` table) → views applicants → ranks applicants or the whole pool → shortlists → follows analytics.
6. **Deployment** — Docker Compose locally; EC2 + RDS + S3 on AWS.
