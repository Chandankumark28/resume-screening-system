# API Reference

## Django REST API (`http://localhost:8000/api/`)
Auth: `Authorization: Bearer <access>` unless marked *public*. Lists are paginated (`?page=`, `?page_size=` ≤ 100) and return `{count, next, previous, results}`. Errors return `{"error": code, "detail": message}` or field errors.

### Authentication
| Method | Path | Role | Description |
|---|---|---|---|
| POST | `/auth/register/` | public | `{email, password, role: candidate\|recruiter, full_name, company_name*}` → user + tokens (*recruiters) |
| POST | `/auth/login/` | public | `{email, password}` → `{access, refresh, user}` |
| POST | `/auth/refresh/` | public | `{refresh}` → new access + rotated refresh |
| POST | `/auth/verify/` | public | `{token}` |
| POST | `/auth/logout/` | any | `{refresh}` → blacklists token (205) |
| GET | `/auth/me/` | any | current user |
| GET | `/health/` | public | DB + AI service status |

### Candidates
| Method | Path | Role | Description |
|---|---|---|---|
| GET/PATCH | `/candidates/me/` | candidate | profile; PATCH accepts `manual_skills: [..]` |
| GET | `/candidates/me/dashboard/` | candidate | stats, top recommendations, latest resume |
| GET | `/candidates/me/skill-gap/?job_id=` | candidate | gap vs one job; without `job_id` → market gap (`?category=`) |
| GET | `/candidates/search/?skills=a,b&match=all&min_experience=&category=&education=&q=` | recruiter | talent search ordered by matched-skill count |
| GET | `/candidates/{id}/` | recruiter | profile, resume analysis, predictions, applications to my jobs |

### Recruiters
| GET/PATCH | `/recruiters/me/` | recruiter | profile |
|---|---|---|---|
| GET | `/recruiters/me/dashboard/` | recruiter | job stats, applications by status, recent applications |

### Jobs
| Method | Path | Role | Description |
|---|---|---|---|
| GET | `/jobs/` | any | filters: `category, employment_type, location, is_active, skill=a,b, min_experience_max, salary_at_least, mine=true`; `search=`; `ordering=created_at,salary_max,...` |
| POST | `/jobs/` | recruiter | `{title, description, category, location, employment_type, min_experience, salary_min, salary_max, required_skills[], preferred_skills[]}` |
| GET/PATCH/PUT/DELETE | `/jobs/{id}/` | read: any · write: owner | |
| GET | `/jobs/{id}/applicants/?status=` | owner | applicants ordered by match score |
| POST | `/jobs/{id}/rank-candidates/` | owner | `{scope: applicants\|all}` → TF-IDF ranking; stores scores on applications |
| GET | `/jobs/{id}/match/` | candidate | match score + components + missing skills |
| GET | `/jobs/skills/?search=&domain=` | any | skill catalogue |

### Resumes
| GET | `/resumes/` | candidate | own resumes |
|---|---|---|---|
| POST | `/resumes/` | candidate | multipart `file` (PDF/DOCX ≤ 5 MB) → full analysis (201) |
| GET | `/resumes/{id}/` | candidate | includes extracted & cleaned text |
| DELETE | `/resumes/{id}/` | candidate | deletes row and file |

### Applications
| GET | `/applications/?status=&job=&search=&ordering=` | candidate: own · recruiter: to own jobs |
|---|---|---|
| POST | `/applications/` | candidate `{job, cover_letter}` → computes match score; duplicates rejected |
| PATCH | `/applications/{id}/` | recruiter `{status, recruiter_notes}` |
| POST | `/applications/{id}/withdraw/` | candidate |

### Recommendations & analytics
| GET | `/recommendations/?min_score=&job__category=` | candidate | stored recommendations |
|---|---|---|---|
| POST | `/recommendations/refresh/` | candidate | re-score all active jobs |
| GET | `/recommendations/predictions/?model_name=` | candidate | model prediction history |
| GET | `/analytics/platform/` | any | demand, supply, gap, categories, experience, statuses, score histogram |
| GET | `/analytics/recruiter/` | recruiter | own applicant statistics |
| GET | `/analytics/charts/{name}.png` | any | Matplotlib PNG: `most-demanded-skills, job-categories, candidate-skills, experience, application-status, skill-gap` |

## FastAPI AI service (`http://localhost:8001`, Swagger at `/docs`, ReDoc at `/redoc`)
Header `X-API-Key` required when `AI_SERVICE_API_KEY` is set. Validation errors → 422, missing model → 503, bad key → 401.

| Method | Path | Body | Purpose |
|---|---|---|---|
| GET | `/health` | – | status, OCR availability, model availability |
| GET | `/api/v1/models` | – | availability + recorded metrics |
| POST | `/api/v1/resume/analyze?include_deep_learning=` | multipart `file` | **resume analysis** (extract → clean → skills/education/experience → predictions) |
| POST | `/api/v1/resume/analyze-text` | `{text}` | same from raw text |
| POST | `/api/v1/skills/extract` | `{text}` | **skill extraction** |
| POST | `/api/v1/skills/gap` | `{candidate_skills, target_skills}` | skill gap |
| POST | `/api/v1/match` | `{candidate, job}` | **job matching** score |
| POST | `/api/v1/recommend` | `{candidate, jobs[], top_k}` | **job recommendation** ranking |
| POST | `/api/v1/rank-candidates` | `{job, candidates[], top_k}` | candidate ranking |
| POST | `/api/v1/classify` | profile | **candidate classification** (category + cluster) |
| POST | `/api/v1/predict/{model}` | profile | **model prediction**: `category_classifier, readiness_regressor, skill_clusters, keras_skill_classifier, pytorch_seniority_classifier` |
| POST | `/api/v1/predict/document-type` | multipart image | CNN document classifier |

Example:
```bash
curl -X POST http://localhost:8001/api/v1/skills/extract -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
     -d '{"text": "5 years building Django REST APIs on MySQL and Docker"}'
# {"skills":["django","docker","mysql","rest api"],"skills_by_domain":{...},"count":4}
```
