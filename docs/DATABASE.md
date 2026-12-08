# MySQL Database Schema

Created by Django migrations (`backend/*/migrations/0001_initial.py`). The equivalent DDL is in [`database/schema.sql`](../database/schema.sql) (regenerate with `scripts/export_schema_sql.py`). Charset is `utf8mb4`, the engine is InnoDB, and every primary key is `BIGINT AUTO_INCREMENT`.

## Entity relationships
```
users 1──1 candidate_profiles 1──* resumes
  │              │  1──* candidate_skills *──1 skills 1──* job_skills *──1 jobs
  │              │  1──* applications *──1 jobs                               │
  │              │  1──* job_recommendations *──1 jobs                         │
  │              └─ 1──* model_predictions *──0..1 resumes                     │
  └──1──1 recruiter_profiles 1──────────────────────────────────────* jobs ───┘
```

## Tables
| Table | Key columns | Relationships and constraints | Indexes |
|---|---|---|---|
| `users` | id, email (unique), password (PBKDF2 hash), role, is_active, created_at | — | `role`, unique `email` |
| `candidate_profiles` | id, user_id, full_name, phone, location, headline, summary, years_experience DECIMAL(4,1), education_level, predicted_category, readiness_score, cluster_name, is_synthetic | FK `user_id` → users (1:1, CASCADE) | unique `user_id`, `predicted_category`, `idx_cand_experience` |
| `recruiter_profiles` | id, user_id, full_name, company_name, company_website, designation, phone | FK `user_id` → users (1:1, CASCADE) | unique `user_id` |
| `skills` | id, name (unique), domain | lookup table shared by candidates and jobs | unique `name`, `domain` |
| `candidate_skills` | id, candidate_id, skill_id, source (resume/manual) | FKs → candidate_profiles, skills (CASCADE); **UNIQUE(candidate_id, skill_id)** | FK indexes |
| `jobs` | id, recruiter_id, title, company, description, category, location, employment_type, min_experience, salary_min/max, is_active, created_at | FK `recruiter_id` → recruiter_profiles (CASCADE) | `idx_jobs_category`, `idx_jobs_active_created(is_active, created_at)`, `idx_jobs_location` |
| `job_skills` | id, job_id, skill_id, importance (required/preferred) | FKs → jobs, skills (CASCADE); **UNIQUE(job_id, skill_id)** | FK indexes |
| `resumes` | id, candidate_id, file, original_filename, file_type, file_size, status, extracted_text, cleaned_text, education JSON, experience JSON, analysis JSON, error_message, uploaded_at, processed_at | FK → candidate_profiles (CASCADE) | `status` |
| `applications` | id, candidate_id, job_id, resume_id, status, cover_letter, match_score, recruiter_notes, applied_at | FKs → candidate_profiles, jobs (CASCADE), resumes (SET NULL); **UNIQUE(candidate_id, job_id)** | `idx_app_status` |
| `job_recommendations` | id, candidate_id, job_id, match_score, components JSON, matched_skills JSON, missing_skills JSON, created_at | FKs → candidate_profiles, jobs (CASCADE); **UNIQUE(candidate_id, job_id)** | `match_score` |
| `model_predictions` | id, candidate_id, resume_id, model_name, model_version, prediction JSON, confidence, created_at | FKs → candidate_profiles (CASCADE), resumes (SET NULL) | `model_name` |

Django also creates its framework tables: `auth_group`, `auth_permission`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`, and SimpleJWT's `token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken`.

## Design notes
* **Normalisation.** Skills are stored once in `skills` and linked through `candidate_skills` and `job_skills`, which act as association tables with attributes. This allows SQL such as "candidates having all of these skills" and demand counts per skill.
* **JSON columns** hold the variable-shape AI output (analysis, model outputs, score components). Values used for filtering, such as `predicted_category`, `readiness_score` and `match_score`, are also stored in typed, indexed columns.
* **Audit trail.** `model_predictions` keeps every model output with its model name and version.
* **Integrity.** Unique constraints prevent duplicate applications, recommendations and skill links. Cascades remove dependent rows when a user is deleted. Applications keep existing with `resume_id = NULL` if the resume is deleted.

## Sample seed data
`python manage.py seed_data` loads all 85 taxonomy skills, 3 demo recruiters, 56 synthetic jobs, 56 synthetic candidates (unusable passwords), about 300 applications with real match scores, and a demo candidate whose sample resume is processed by the real AI pipeline. Every seeded record uses the reserved `example.com` domain, so `seed_data --reset` removes it cleanly.

## Useful queries
```sql
-- Most demanded skills among active jobs
SELECT s.name, COUNT(*) AS postings FROM job_skills js
JOIN skills s ON s.id = js.skill_id JOIN jobs j ON j.id = js.job_id
WHERE j.is_active AND js.importance = 'required' GROUP BY s.name ORDER BY postings DESC LIMIT 10;

-- Candidates who have every required skill of job 5
SELECT c.full_name FROM candidate_profiles c
JOIN candidate_skills cs ON cs.candidate_id = c.id
JOIN job_skills js ON js.skill_id = cs.skill_id AND js.job_id = 5 AND js.importance = 'required'
GROUP BY c.id HAVING COUNT(*) = (SELECT COUNT(*) FROM job_skills WHERE job_id = 5 AND importance = 'required');

-- Application funnel per job
SELECT j.title, a.status, COUNT(*) FROM applications a JOIN jobs j ON j.id = a.job_id GROUP BY j.title, a.status;
```
