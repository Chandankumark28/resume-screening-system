"""FastAPI endpoint tests (success and failure paths)."""
from .conftest import HEADERS, SAMPLES

JOB = {"id": 1, "title": "Backend Developer", "description": "Django REST APIs on MySQL",
       "required_skills": ["Python", "django", "mysql"], "preferred_skills": ["docker"], "min_experience": 2}
CAND = {"id": 7, "text": "Python developer building Django REST APIs with MySQL", "skills": ["python", "django"], "years_experience": 3}
PROFILE = {"skills": ["sql", "excel", "power bi", "tableau", "pandas"], "years_experience": 2, "education_level": "Bachelor",
           "num_projects": 2, "num_certifications": 1}


def test_health_is_public(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_api_key_required(client):
    assert client.post("/api/v1/skills/extract", json={"text": "python and docker experience"}).status_code == 401
    assert client.post("/api/v1/skills/extract", json={"text": "python and docker experience"}, headers={"X-API-Key": "wrong"}).status_code == 401


def test_openapi_docs(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/resume/analyze" in paths and "/api/v1/recommend" in paths


def test_analyze_resume_upload(client, sample_resume_bytes):
    r = client.post("/api/v1/resume/analyze?include_deep_learning=true", headers=HEADERS,
                    files={"file": ("ananya.pdf", sample_resume_bytes, "application/pdf")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "pytorch" in body["skills"] and body["education"]["highest_level"] == "Master"
    p = body["predictions"]
    assert p["category"]["category"] == "Machine Learning Engineer"
    assert {"readiness", "cluster", "keras_category", "pytorch_seniority"} <= set(p)
    assert "disclaimer" in p["readiness"]


def test_analyze_docx(client):
    data = (SAMPLES / "resumes" / "liam_novak.docx").read_bytes()
    r = client.post("/api/v1/resume/analyze", headers=HEADERS, files={"file": ("liam.docx", data)})
    assert r.status_code == 200 and "react" in r.json()["skills"]


def test_analyze_rejects_bad_files(client):
    assert client.post("/api/v1/resume/analyze", headers=HEADERS, files={"file": ("a.txt", b"hello")}).status_code == 422
    assert client.post("/api/v1/resume/analyze", headers=HEADERS, files={"file": ("a.pdf", b"%PDF-1.4 broken")}).status_code == 422
    assert client.post("/api/v1/resume/analyze", headers=HEADERS).status_code == 422  # no file


def test_skill_extract_and_validation(client):
    r = client.post("/api/v1/skills/extract", headers=HEADERS, json={"text": "Experienced with Kubernetes, Terraform and AWS"})
    assert r.status_code == 200 and r.json()["skills"] == ["aws", "kubernetes", "terraform"]
    assert client.post("/api/v1/skills/extract", headers=HEADERS, json={"text": "short"}).status_code == 422


def test_match_and_recommend(client):
    r = client.post("/api/v1/match", headers=HEADERS, json={"candidate": CAND, "job": JOB})
    assert r.status_code == 200
    assert r.json()["missing_skills"] == ["mysql"]
    jobs = [JOB, {**JOB, "id": 2, "title": "iOS Developer", "description": "Swift apps", "required_skills": ["swift", "ios"]}]
    rec = client.post("/api/v1/recommend", headers=HEADERS, json={"candidate": CAND, "jobs": jobs, "top_k": 5}).json()
    assert [x["job_id"] for x in rec["recommendations"]] == [1, 2]
    assert client.post("/api/v1/recommend", headers=HEADERS, json={"candidate": CAND, "jobs": []}).status_code == 422


def test_rank_candidates(client):
    cands = [CAND, {"id": 8, "text": "Swift iOS developer", "skills": ["swift", "ios"], "years_experience": 5}]
    r = client.post("/api/v1/rank-candidates", headers=HEADERS, json={"job": JOB, "candidates": cands})
    assert r.status_code == 200 and r.json()["ranking"][0]["candidate_id"] == 7


def test_classify_and_predict_endpoints(client):
    r = client.post("/api/v1/classify", headers=HEADERS, json=PROFILE)
    assert r.status_code == 200 and r.json()["category"]["category"] == "Data Analyst"
    for model in ("category_classifier", "readiness_regressor", "skill_clusters", "keras_skill_classifier"):
        res = client.post(f"/api/v1/predict/{model}", headers=HEADERS, json=PROFILE)
        assert res.status_code == 200, (model, res.text)
    assert client.post("/api/v1/predict/pytorch_seniority_classifier", headers=HEADERS, json=PROFILE).status_code == 422
    assert client.post("/api/v1/predict/unknown_model", headers=HEADERS, json=PROFILE).status_code == 404
    assert client.post("/api/v1/predict/category_classifier", headers=HEADERS, json={**PROFILE, "education_level": "Wizard"}).status_code == 422
    assert client.post("/api/v1/predict/category_classifier", headers=HEADERS, json={**PROFILE, "years_experience": -1}).status_code == 422


def test_document_cnn_endpoint(client):
    img = (SAMPLES / "documents" / "sample_resume.png").read_bytes()
    r = client.post("/api/v1/predict/document-type", headers=HEADERS, files={"file": ("doc.png", img)})
    assert r.status_code == 200 and r.json()["document_type"] in ("resume", "certificate", "other")
    assert client.post("/api/v1/predict/document-type", headers=HEADERS, files={"file": ("x.png", b"notanimage")}).status_code == 422


def test_skill_gap_and_models(client):
    r = client.post("/api/v1/skills/gap", headers=HEADERS, json={"candidate_skills": ["Python"], "target_skills": ["python", "aws"]})
    assert r.json()["missing"] == ["aws"]
    m = client.get("/api/v1/models", headers=HEADERS).json()
    assert m["status"]["available"]["category_classifier"] is True
