"""Tests for the trained models (run python -m ai_service.training.train_all first)."""
import json

import pandas as pd
import pytest

from ai_service import model_registry
from ai_service.classification import category_classifier
from ai_service.clustering import skill_clusters
from ai_service.features import numeric_vector
from ai_service.recommendation.matcher import CandidateDoc, JobDoc, TfidfMatcher, skill_gap
from ai_service.regression import readiness_model
from ai_service.skill_extraction.skills_db import CATEGORIES
from ai_service.training.data_pipeline import PROCESSED, load_splits

ML_PROFILE = {"skills": ["python", "machine learning", "tensorflow", "pytorch", "scikit-learn", "nlp", "pandas"],
              "years_experience": 4, "education_level": "Master", "num_projects": 4, "num_certifications": 1}


def test_splits_have_no_leakage():
    s = load_splits()
    ids = [set(s[n]["candidate_id"]) for n in ("train", "val", "test")]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    report = json.loads((PROCESSED / "cleaning_report.json").read_text())
    assert report["duplicates_removed"] > 0
    assert s["train"]["years_experience"].isna().sum() == 0  # imputed


def test_metrics_file_contains_all_models():
    m = model_registry.metrics()
    for key in ("classification", "regression", "clustering", "keras_skill_classifier", "cnn_document_classifier", "pytorch_seniority_classifier"):
        assert key in m
    assert 0 <= m["classification"]["test"]["f1_macro"] <= 1
    assert m["regression"]["test"]["mae"] < m["regression"]["test_baseline_mae_predict_mean"]  # beats naive baseline
    assert -1 <= m["clustering"]["silhouette_test"] <= 1


def test_classifier_predicts_valid_category():
    clf = model_registry.get("category_classifier")
    pred = category_classifier.predict(clf, {**numeric_vector(ML_PROFILE, model_registry.demand_skills()), "skills": ";".join(ML_PROFILE["skills"])})
    assert pred["category"] == "Machine Learning Engineer"
    assert 0 < pred["confidence"] <= 1


def test_classifier_accuracy_on_test_split_matches_recorded_metric():
    test = load_splits()["test"]
    clf = model_registry.get("category_classifier")
    cols = ["skills", "years_experience", "education_index", "num_skills", "num_projects", "num_certifications", "demand_ratio"]
    acc = (clf.predict(test[cols]) == test["category"]).mean()
    assert acc == pytest.approx(model_registry.metrics()["classification"]["test"]["accuracy"], abs=1e-3)


def test_readiness_is_bounded_and_monotonic_in_experience():
    reg = model_registry.get("readiness_regressor")
    demand = model_registry.demand_skills()
    low = readiness_model.predict(reg, numeric_vector({**ML_PROFILE, "years_experience": 0}, demand))["readiness_score"]
    high = readiness_model.predict(reg, numeric_vector({**ML_PROFILE, "years_experience": 8}, demand))["readiness_score"]
    assert 0 <= low < high <= 100


def test_clustering_assigns_named_cluster():
    res = skill_clusters.predict(model_registry.get("skill_clusters"), ["sql", "excel", "power bi", "tableau", "statistics"])
    assert "Data Analyst" in res["cluster_name"]


def test_matcher_ranks_relevant_job_first():
    m = TfidfMatcher(model_registry.get("recommender_tfidf"))
    cand = CandidateDoc(1, "Machine learning engineer building NLP models with PyTorch", ML_PROFILE["skills"], 4)
    jobs = [JobDoc(1, "Android Developer", "Kotlin mobile apps", ["android", "kotlin"], [], 2),
            JobDoc(2, "ML Engineer", "Train deep learning NLP models", ["python", "pytorch", "nlp"], ["docker"], 3)]
    res = m.recommend(cand, jobs)
    assert res[0]["job_id"] == 2 and res[0]["match_score"] > res[1]["match_score"]
    assert res[0]["missing_skills"] == [] and res[0]["missing_preferred_skills"] == ["docker"]
    assert 0 <= res[1]["match_score"] <= 100


def test_matcher_without_pretrained_vectorizer():
    res = TfidfMatcher().recommend(CandidateDoc(1, "python django developer", ["python", "django"], 1),
                                   [JobDoc(1, "Django dev", "python django", ["python", "django"])])
    assert res[0]["components"]["required_coverage"] == 1.0


def test_skill_gap():
    g = skill_gap(["python", "sql"], ["python", "docker", "aws"])
    assert g == {"have": ["python"], "missing": ["aws", "docker"], "extra": ["sql"], "coverage_percent": 33.3}


def test_keras_and_pytorch_models_load_and_predict():
    k = model_registry.get("keras_skill_classifier").predict(ML_PROFILE["skills"], numeric_vector(ML_PROFILE, set()))
    assert k["category"] in CATEGORIES and abs(sum(p for _, p in k["top_categories"])) <= 1.0001
    text = load_splits()["test"]["resume_text"].iloc[0]
    t = model_registry.get("pytorch_seniority_classifier").predict(text)
    assert t["seniority"] in ("Junior", "Mid", "Senior")
    assert sum(t["probabilities"].values()) == pytest.approx(1, abs=1e-3)


def test_cnn_classifies_sample_documents():
    import cv2

    from .conftest import SAMPLES
    cnn = model_registry.get("cnn_document_classifier")
    for label in ("resume", "certificate", "other"):
        res = cnn.predict(cv2.imread(str(SAMPLES / "documents" / f"sample_{label}.png")))
        assert res["document_type"] in ("resume", "certificate", "other")
        assert sum(res["probabilities"].values()) == pytest.approx(1, abs=1e-3)


def test_unknown_model_raises():
    with pytest.raises(model_registry.ModelNotAvailableError):
        model_registry.get("does_not_exist")
    _ = pd  # pandas used indirectly by load_splits
