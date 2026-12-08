"""Lazy loading of trained models from MODELS_DIR (defaults to ./trained_models)."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = Path(os.getenv("MODELS_DIR", ROOT / "trained_models"))

_lock = threading.Lock()
_cache: dict[str, object] = {}

JOBLIB_MODELS = {
    "category_classifier": "category_classifier.joblib",
    "readiness_regressor": "readiness_regressor.joblib",
    "skill_clusters": "skill_clusters.joblib",
    "recommender_tfidf": "recommender_tfidf.joblib",
    "demand_skills": "demand_skills.joblib",
}
DL_MODELS = {
    "keras_skill_classifier": "keras_skill_classifier.keras",
    "cnn_document_classifier": "cnn_document_classifier.keras",
    "pytorch_seniority_classifier": "pytorch_seniority_classifier.pt",
}


class ModelNotAvailableError(RuntimeError):
    pass


def _load(name: str):
    if name in JOBLIB_MODELS:
        path = MODELS_DIR / JOBLIB_MODELS[name]
        if not path.exists():
            raise ModelNotAvailableError(f"Model '{name}' not found at {path}. Run: python -m ai_service.training.train_all")
        return joblib.load(path)
    if name in DL_MODELS:
        if not (MODELS_DIR / DL_MODELS[name]).exists():
            raise ModelNotAvailableError(f"Model '{name}' has not been trained. Run the training script.")
        if name == "keras_skill_classifier":
            from ai_service.deep_learning.keras_skill_classifier import KerasSkillClassifier
            return KerasSkillClassifier(MODELS_DIR)
        if name == "cnn_document_classifier":
            from ai_service.deep_learning.cnn_document_classifier import DocumentCNN
            return DocumentCNN(MODELS_DIR)
        from ai_service.deep_learning.pytorch_profile_classifier import SeniorityClassifier
        return SeniorityClassifier(MODELS_DIR)
    raise ModelNotAvailableError(f"Unknown model '{name}'")


def get(name: str):
    if name not in _cache:
        with _lock:
            if name not in _cache:
                _cache[name] = _load(name)
    return _cache[name]


def demand_skills() -> set[str]:
    try:
        return set(get("demand_skills"))
    except ModelNotAvailableError:
        return set()


def status() -> dict:
    files = {**JOBLIB_MODELS, **DL_MODELS}
    metrics_file = MODELS_DIR / "metrics.json"
    return {
        "models_dir": str(MODELS_DIR),
        "available": {n: (MODELS_DIR / f).exists() for n, f in files.items()},
        "loaded": sorted(_cache.keys()),
        "trained_at": json.loads(metrics_file.read_text()).get("trained_at") if metrics_file.exists() else None,
    }


def metrics() -> dict:
    path = MODELS_DIR / "metrics.json"
    return json.loads(path.read_text()) if path.exists() else {}
