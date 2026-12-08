"""
Client for the FastAPI AI micro-service.

Modes (settings.AI_SERVICE_MODE):
  http                - call the service over HTTP only (production / Docker)
  inprocess           - run the same FastAPI app in-process via its ASGI test client
                        (no second server needed; used by the test-suite)
  http_with_fallback  - try HTTP, fall back to in-process if the service is unreachable
Responses are always produced by the real AI code; nothing is mocked here.
"""
from __future__ import annotations

import logging
from functools import lru_cache

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    def __init__(self, detail, status_code: int = 502):
        super().__init__(str(detail))
        self.detail = detail
        self.status_code = status_code


@lru_cache(maxsize=1)
def _inprocess_client():
    from fastapi.testclient import TestClient

    from ai_service.main import app

    return TestClient(app)


def _headers():
    return {"X-API-Key": settings.AI_SERVICE_API_KEY} if settings.AI_SERVICE_API_KEY else {}


def _handle(response) -> dict:
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        # 422 from the AI service = bad input from the user -> surface as 400.
        raise AIServiceError(detail, 400 if response.status_code == 422 else 503 if response.status_code == 503 else 502)
    return response.json()


def _request(method: str, path: str, **kwargs) -> dict:
    mode = settings.AI_SERVICE_MODE
    if mode in ("http", "http_with_fallback"):
        try:
            with httpx.Client(base_url=settings.AI_SERVICE_URL, timeout=settings.AI_SERVICE_TIMEOUT) as client:
                return _handle(client.request(method, path, headers=_headers(), **kwargs))
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            if mode == "http":
                raise AIServiceError(f"AI service unreachable at {settings.AI_SERVICE_URL}: {exc}", 503)
            logger.warning("AI service unreachable (%s); using in-process fallback", exc)
    return _handle(_inprocess_client().request(method, path, headers=_headers(), **kwargs))


def health() -> dict:
    try:
        data = _request("GET", "/health")
        return {"status": data.get("status"), "ocr_available": data.get("ocr_available"), "mode": settings.AI_SERVICE_MODE}
    except Exception as exc:  # health must never raise
        return {"status": "unavailable", "detail": str(exc)}


def analyze_resume(filename: str, content: bytes) -> dict:
    return _request("POST", "/api/v1/resume/analyze", files={"file": (filename, content)},
                    params={"include_deep_learning": "true"})


def recommend(candidate: dict, jobs: list[dict], top_k: int = 20) -> dict:
    return _request("POST", "/api/v1/recommend", json={"candidate": candidate, "jobs": jobs, "top_k": top_k})


def match(candidate: dict, job: dict) -> dict:
    return _request("POST", "/api/v1/match", json={"candidate": candidate, "job": job})


def rank_candidates(job: dict, candidates: list[dict], top_k: int = 100) -> dict:
    return _request("POST", "/api/v1/rank-candidates", json={"job": job, "candidates": candidates, "top_k": top_k})


def skill_gap(candidate_skills: list[str], target_skills: list[str]) -> dict:
    return _request("POST", "/api/v1/skills/gap", json={"candidate_skills": candidate_skills, "target_skills": target_skills})


def classify(profile: dict) -> dict:
    return _request("POST", "/api/v1/classify", json=profile)


def predict(model_name: str, profile: dict) -> dict:
    return _request("POST", f"/api/v1/predict/{model_name}", json=profile)
