"""
FastAPI AI / ML inference micro-service.

Run:  uvicorn ai_service.main:app --port 8001 --reload   (from the project root)
Docs: http://localhost:8001/docs  (Swagger UI)  and /redoc

If the AI_SERVICE_API_KEY environment variable is set, every /api/v1 request
must send the same value in the X-API-Key header (service-to-service auth
between Django and this service).
"""
from __future__ import annotations

import logging
import os
import secrets

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ai_service import analyzer, model_registry
from ai_service.classification import category_classifier
from ai_service.clustering import skill_clusters
from ai_service.features import numeric_vector
from ai_service.preprocessing.image_preprocessing import decode_image
from ai_service.recommendation.matcher import CandidateDoc, JobDoc, TfidfMatcher, skill_gap
from ai_service.regression import readiness_model
from ai_service.resume_parser import ResumeValidationError, extract_text
from ai_service.resume_parser.ocr import is_ocr_available
from ai_service.schemas import (MatchIn, ProfileIn, RankIn, RecommendIn, SkillGapIn, SkillsOut, TextIn)
from ai_service.skill_extraction.extractor import extract_skills, skills_by_domain

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("ai_service")

app = FastAPI(
    title="Resume Screening AI Service",
    version="1.0.0",
    description="Resume parsing, skill extraction, TF-IDF job matching and ML/DL model inference. "
                "Models are trained on SYNTHETIC data; scores are experimental.",
)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("AI_CORS_ORIGINS", "http://localhost:8000").split(","),
                   allow_methods=["*"], allow_headers=["*"])


def require_api_key(x_api_key: str | None = Header(default=None)):
    expected = os.getenv("AI_SERVICE_API_KEY", "")
    if expected and not (x_api_key and secrets.compare_digest(x_api_key, expected)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing X-API-Key header")


@app.exception_handler(model_registry.ModelNotAvailableError)
async def model_missing_handler(_: Request, exc: model_registry.ModelNotAvailableError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(ResumeValidationError)
async def validation_handler(_: Request, exc: ResumeValidationError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def _matcher() -> TfidfMatcher:
    try:
        return TfidfMatcher(model_registry.get("recommender_tfidf"))
    except model_registry.ModelNotAvailableError:
        return TfidfMatcher()  # fits TF-IDF on the request texts instead


def _cand(c) -> CandidateDoc:
    skills = c.skills or extract_skills(c.text)
    return CandidateDoc(id=c.id, text=c.text or " ".join(skills), skills=skills, years_experience=c.years_experience)


def _job(j) -> JobDoc:
    return JobDoc(**j.model_dump())


# ------------------------------------------------------------------ routes
@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "ocr_available": is_ocr_available(), "models": model_registry.status()}


@app.get("/api/v1/models", tags=["system"], dependencies=[Depends(require_api_key)])
def models():
    """Model availability and the evaluation metrics recorded at training time."""
    return {"status": model_registry.status(), "metrics": model_registry.metrics()}


@app.post("/api/v1/resume/analyze", tags=["resume"], dependencies=[Depends(require_api_key)])
async def analyze_resume(file: UploadFile = File(...), include_deep_learning: bool = False):
    """Upload a PDF/DOCX resume: validate -> extract text (OCR for scans) -> clean -> extract -> predict."""
    data = await file.read()
    try:
        extracted = extract_text(file.filename or "", data)
    except ResumeValidationError:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    if not extracted["text"].strip():
        raise HTTPException(status_code=422, detail={"message": "No text could be extracted from the file.",
                                                     "warnings": extracted["warnings"]})
    result = analyzer.analyze_text(extracted["text"], include_deep_learning)
    result["extraction"] = {k: extracted[k] for k in ("file_type", "page_count", "ocr_pages", "warnings")}
    result["raw_text"] = extracted["text"]
    return result


@app.post("/api/v1/resume/analyze-text", tags=["resume"], dependencies=[Depends(require_api_key)])
def analyze_resume_text(body: TextIn):
    return analyzer.analyze_text(body.text, body.include_deep_learning)


@app.post("/api/v1/skills/extract", tags=["skills"], response_model=SkillsOut, dependencies=[Depends(require_api_key)])
def skills_extract(body: TextIn):
    skills = extract_skills(body.text)
    return {"skills": skills, "skills_by_domain": skills_by_domain(skills), "count": len(skills)}


@app.post("/api/v1/skills/gap", tags=["skills"], dependencies=[Depends(require_api_key)])
def skills_gap(body: SkillGapIn):
    return skill_gap([s.lower() for s in body.candidate_skills], [s.lower() for s in body.target_skills])


@app.post("/api/v1/match", tags=["matching"], dependencies=[Depends(require_api_key)])
def match(body: MatchIn):
    """Match one candidate against one job (TF-IDF cosine + skill coverage)."""
    return _matcher().match(_cand(body.candidate), _job(body.job))


@app.post("/api/v1/recommend", tags=["matching"], dependencies=[Depends(require_api_key)])
def recommend(body: RecommendIn):
    """Rank the supplied jobs for a candidate."""
    results = _matcher().recommend(_cand(body.candidate), [_job(j) for j in body.jobs], body.top_k)
    return {"candidate_id": body.candidate.id, "count": len(results), "recommendations": results}


@app.post("/api/v1/rank-candidates", tags=["matching"], dependencies=[Depends(require_api_key)])
def rank_candidates(body: RankIn):
    results = _matcher().rank_candidates(_job(body.job), [_cand(c) for c in body.candidates], body.top_k)
    return {"job_id": body.job.id, "count": len(results), "ranking": results}


@app.post("/api/v1/classify", tags=["prediction"], dependencies=[Depends(require_api_key)])
def classify(body: ProfileIn):
    """Predict the candidate's job category (scikit-learn) and cluster (K-Means)."""
    profile = body.model_dump()
    numeric = numeric_vector(profile, model_registry.demand_skills())
    return {
        "category": category_classifier.predict(model_registry.get("category_classifier"), {**numeric, "skills": ";".join(body.skills)}),
        "cluster": skill_clusters.predict(model_registry.get("skill_clusters"), body.skills),
    }


PREDICTORS = {"category_classifier", "readiness_regressor", "skill_clusters", "keras_skill_classifier",
              "pytorch_seniority_classifier"}


@app.post("/api/v1/predict/document-type", tags=["prediction"], dependencies=[Depends(require_api_key)])
async def predict_document_type(file: UploadFile = File(...)):
    """CNN (Keras) classification of a scanned document image: resume / certificate / other."""
    data = await file.read()
    if not data or len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="Upload a non-empty image under 10 MB.")
    try:
        image = decode_image(data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return model_registry.get("cnn_document_classifier").predict(image)


@app.post("/api/v1/predict/{model_name}", tags=["prediction"], dependencies=[Depends(require_api_key)])
def predict(model_name: str, body: ProfileIn):
    """Run a single named model on a structured profile."""
    if model_name not in PREDICTORS:
        raise HTTPException(status_code=404, detail=f"Unknown model '{model_name}'. Choose from {sorted(PREDICTORS)}")
    profile = body.model_dump()
    numeric = numeric_vector(profile, model_registry.demand_skills())
    model = model_registry.get(model_name)
    if model_name == "category_classifier":
        result = category_classifier.predict(model, {**numeric, "skills": ";".join(body.skills)})
    elif model_name == "readiness_regressor":
        result = readiness_model.predict(model, numeric)
    elif model_name == "skill_clusters":
        result = skill_clusters.predict(model, body.skills)
    elif model_name == "keras_skill_classifier":
        result = model.predict(body.skills, numeric)
    else:
        if not body.resume_text.strip():
            raise HTTPException(status_code=422, detail="pytorch_seniority_classifier needs resume_text")
        result = model.predict(body.resume_text)
    return {"model": model_name, "features": numeric, "prediction": result}
