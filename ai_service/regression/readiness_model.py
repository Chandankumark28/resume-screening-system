"""
EXPERIMENTAL job-readiness score regression (0-100).

IMPORTANT: the target is a synthetic, formula-generated score (see
scripts/generate_datasets.py::readiness_formula). The model therefore learns
that invented formula. It is a demonstration of a regression workflow and must
NOT be used as a hiring decision or an employment prediction.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ai_service.features import NUMERIC_FEATURES

DISCLAIMER = ("Experimental score from a model trained on synthetic data. "
              "It is not a hiring decision or a prediction of employment.")

CANDIDATE_MODELS = {
    "ridge": lambda: Pipeline([("scale", StandardScaler()), ("model", Ridge(alpha=1.0))]),
    "random_forest": lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=42, n_jobs=-1),
    "gradient_boosting": lambda: GradientBoostingRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, random_state=42),
}


def evaluate(model, X, y) -> dict:
    pred = model.predict(X)
    return {"mae": round(mean_absolute_error(y, pred), 3),
            "rmse": round(float(np.sqrt(mean_squared_error(y, pred))), 3),
            "r2": round(r2_score(y, pred), 4)}


def train_and_select(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame):
    X = {n: d[NUMERIC_FEATURES] for n, d in (("train", train), ("val", val), ("test", test))}
    y = {n: d["readiness_score"] for n, d in (("train", train), ("val", val), ("test", test))}
    baseline_mae = mean_absolute_error(y["test"], np.full(len(y["test"]), y["train"].mean()))
    comparison = {}
    for name, factory in CANDIDATE_MODELS.items():
        comparison[name] = evaluate(factory().fit(X["train"], y["train"]), X["val"], y["val"])
    best = min(comparison, key=lambda k: comparison[k]["mae"])
    final = CANDIDATE_MODELS[best]().fit(X["train"], y["train"])
    metrics = {"selected_model": best, "validation_by_model": comparison,
               "test": evaluate(final, X["test"], y["test"]),
               "test_baseline_mae_predict_mean": round(baseline_mae, 3),
               "disclaimer": DISCLAIMER}
    if hasattr(final, "feature_importances_"):
        metrics["feature_importances"] = {f: round(float(v), 4) for f, v in zip(NUMERIC_FEATURES, final.feature_importances_)}
    return final, metrics


def predict(model, features: dict) -> dict:
    value = float(model.predict(pd.DataFrame([features])[NUMERIC_FEATURES])[0])
    return {"readiness_score": round(float(np.clip(value, 0, 100)), 1), "disclaimer": DISCLAIMER}
