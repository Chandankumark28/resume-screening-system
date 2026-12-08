# Testing

## Suites
| Suite | Location | Command | Covers |
|---|---|---|---|
| Django unit, API and database tests (38) | `backend/tests/` | `cd backend; python manage.py test tests` | registration and validation, login, JWT refresh and blacklist, role permissions, job CRUD, ownership, search, filter and pagination, PDF and DOCX upload, wrong extension, spoofed signature, oversized and corrupt files, per-user isolation, applications (scoring, duplicates, inactive jobs, withdraw, recruiter status rules), ranking, skill gap, recommendations, predictions, candidate search, analytics and PNG charts, table names, unique constraints, cascades, indexes |
| FastAPI and ML tests (37) | `tests/ai_service/` | `python -m pytest` | text cleaning, skill extraction (including ambiguous terms), education and experience parsing, file validation, PDF/DOCX extraction, the OCR path, OpenCV shapes, no split leakage, metrics file, classifier accuracy matching the recorded metric, regression bounds and monotonicity, cluster naming, matcher ranking, skill gap, Keras/PyTorch/CNN inference, API-key auth, every endpoint's success and failure paths (422/401/404) |
| End-to-end smoke test (14 checks) | `scripts/smoke_test.py` | `python scripts/smoke_test.py --base http://localhost:8000` | live Django and FastAPI: health, docs, frontend, login, PDF and DOCX upload, recommendations, skill gap, apply, recruiter dashboard, ranking, search, analytics, role blocking |

The Django tests call the **real** FastAPI app in-process (`AI_SERVICE_MODE=inprocess`). The parsing and ML paths are exercised for real, and nothing is mocked.

## Results recorded during the build (Windows 11, Python 3.12.10, CPU)
| Suite | Result |
|---|---|
| FastAPI and ML (`pytest`) | **37 passed** in 68 s |
| Django (`manage.py test tests`) on the documented **SQLite fallback** | **38 passed** in 227 s |
| Smoke test against live servers (Django + FastAPI over HTTP) | **14 / 14 checks passed** |
| Notebooks 01 and 02 | executed without errors (`scripts/build_notebooks.py`) |
| Django against **MySQL 9.6** | **not run yet.** It needs the MySQL root password, which only the machine owner can enter. Run `scripts\setup_mysql.ps1`, then `scripts\verify_mysql.ps1`. |
| Docker Compose | **not run.** Docker is not installed on the build machine. The Dockerfiles and compose file are provided but untested. |
| OCR on scanned PDFs | Tesseract is not installed on the build machine. The test checks that a clear warning is returned instead of invented text. Docker installs Tesseract. |

## Bugs found and fixed during testing
* pandas 3 `groupby().apply()` drops the grouping column, which broke `seed_data`. Replaced with `groupby().head()`.
* `company` was required on job creation although it defaults to the recruiter's company. Made it optional.
* DOCX headings in title case ("Projects") were not recognised as sections, so projects counted as 0. Section detection is now case-insensitive.
* Test settings overrode the AI API key, which gave 401s between services. Tests now use the same key as the service.
* The schema export needed a live MySQL connection. The script now stubs the version and storage-engine introspection.
