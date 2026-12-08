"""
Job-category classifier (scikit-learn).

Input features: TF-IDF over the candidate's extracted skills + scaled numeric
profile features. The free resume text is deliberately NOT used: in the
synthetic data it contains job titles, which would make the task trivial and
the metrics meaningless.

Several algorithms are compared on the VALIDATION split; the best by macro-F1
is refit on train and evaluated once on the held-out TEST split.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from ai_service.features import NUMERIC_FEATURES, split_skills


def build_pipeline(estimator) -> Pipeline:
    features = ColumnTransformer([
        ("skills", TfidfVectorizer(tokenizer=split_skills, lowercase=False, token_pattern=None), "skills"),
        ("numeric", StandardScaler(), NUMERIC_FEATURES),
    ])
    return Pipeline([("features", features), ("model", estimator)])


CANDIDATE_MODELS = {
    "logistic_regression": lambda: LogisticRegression(max_iter=3000, C=2.0),
    "linear_svc": lambda: LinearSVC(C=0.5),
    "random_forest": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1),
}


def evaluate(pipe: Pipeline, X: pd.DataFrame, y: pd.Series) -> dict:
    pred = pipe.predict(X)
    labels = sorted(y.unique())
    return {
        "accuracy": round(accuracy_score(y, pred), 4),
        "precision_macro": round(precision_score(y, pred, average="macro", zero_division=0), 4),
        "recall_macro": round(recall_score(y, pred, average="macro", zero_division=0), 4),
        "f1_macro": round(f1_score(y, pred, average="macro"), 4),
        "labels": labels,
        "confusion_matrix": confusion_matrix(y, pred, labels=labels).tolist(),
        "per_class": classification_report(y, pred, output_dict=True, zero_division=0),
    }


def train_and_select(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame) -> tuple[Pipeline, dict]:
    cols = ["skills", *NUMERIC_FEATURES]
    comparison = {}
    for name, factory in CANDIDATE_MODELS.items():
        pipe = build_pipeline(factory()).fit(train[cols], train["category"])
        comparison[name] = evaluate(pipe, val[cols], val["category"])["f1_macro"]
    best = max(comparison, key=comparison.get)
    final = build_pipeline(CANDIDATE_MODELS[best]()).fit(train[cols], train["category"])
    metrics = {"selected_model": best, "validation_f1_macro_by_model": comparison,
               "validation": evaluate(final, val[cols], val["category"]),
               "test": evaluate(final, test[cols], test["category"])}
    return final, metrics


def predict(pipe: Pipeline, features: dict) -> dict:
    row = pd.DataFrame([features])
    label = pipe.predict(row)[0]
    model = pipe.named_steps["model"]
    probabilities = {}
    if hasattr(model, "predict_proba"):
        probs = pipe.predict_proba(row)[0]
        probabilities = {c: round(float(p), 4) for c, p in zip(model.classes_, probs)}
    elif hasattr(model, "decision_function"):
        # Softmax over SVM margins gives a relative (uncalibrated) confidence.
        d = pipe.decision_function(row)[0]
        e = np.exp(d - d.max())
        probabilities = {c: round(float(p), 4) for c, p in zip(model.classes_, e / e.sum())}
    top = sorted(probabilities.items(), key=lambda kv: kv[1], reverse=True)[:3]
    return {"category": str(label), "confidence": probabilities.get(label), "top_categories": top}
