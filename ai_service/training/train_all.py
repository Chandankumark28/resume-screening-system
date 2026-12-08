"""
Train every model in the project and write metrics + figures.

    python -m ai_service.training.train_all            (from the project root)

Steps: build clean splits -> EDA/statistics -> TF-IDF recommender ->
classification -> regression -> clustering -> Keras MLP -> Keras CNN ->
PyTorch MLP. All metrics come from actually running the code; they are
written to trained_models/metrics.json (nothing is hand-edited).
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from ai_service.classification import category_classifier
from ai_service.clustering import skill_clusters
from ai_service.recommendation.matcher import TfidfMatcher
from ai_service.regression import readiness_model
from ai_service.training import data_pipeline, eda
from ai_service.training.data_pipeline import ROOT

MODELS = ROOT / "trained_models"
FIG = ROOT / "docs" / "figures"


def plot_confusion(metrics: dict, title: str, filename: str):
    labels = metrics["labels"]
    fig, ax = plt.subplots(figsize=(1.1 * len(labels) + 3, 0.9 * len(labels) + 2.5))
    sns.heatmap(metrics["confusion_matrix"], annot=True, fmt="d", cmap="Blues", xticklabels=labels, yticklabels=labels, ax=ax)
    ax.set(title=title, xlabel="Predicted", ylabel="Actual")
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    fig.tight_layout()
    fig.savefig(FIG / filename, dpi=110)
    plt.close(fig)


def main(skip_deep_learning: bool = False):
    MODELS.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    timings, metrics = {}, {"trained_at": datetime.now(timezone.utc).isoformat(), "dataset": "synthetic (scripts/generate_datasets.py)"}

    t = time.time()
    built = data_pipeline.build_splits()
    splits = data_pipeline.load_splits()
    train, val, test = splits["train"], splits["val"], splits["test"]
    metrics["data"] = built["report"]
    metrics["eda_tests"] = eda.run()["tests"]
    timings["data_and_eda"] = time.time() - t

    # Recommender TF-IDF vocabulary: train resumes + job postings (no val/test text).
    t = time.time()
    jobs = built["jobs"]
    corpus = list(train["resume_text"]) + list(jobs["title"] + " " + jobs["description"])
    TfidfMatcher().fit(corpus).save(MODELS / "recommender_tfidf.joblib")
    joblib.dump(sorted(built["demand_skills"]), MODELS / "demand_skills.joblib")
    timings["recommender"] = time.time() - t

    t = time.time()
    clf, m = category_classifier.train_and_select(train, val, test)
    joblib.dump(clf, MODELS / "category_classifier.joblib")
    metrics["classification"] = m
    plot_confusion(m["test"], f"Category classifier ({m['selected_model']}) - test", "cm_category_classifier.png")
    timings["classification"] = time.time() - t

    t = time.time()
    reg, m = readiness_model.train_and_select(train, val, test)
    joblib.dump(reg, MODELS / "readiness_regressor.joblib")
    metrics["regression"] = m
    timings["regression"] = time.time() - t

    t = time.time()
    km, m = skill_clusters.train(train, test)
    joblib.dump(km, MODELS / "skill_clusters.joblib")
    metrics["clustering"] = m
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(list(m["silhouette_by_k_train"].keys()), list(m["silhouette_by_k_train"].values()), marker="o")
    ax.set(title="K-Means silhouette score by k (train)", xlabel="k", ylabel="Silhouette")
    fig.tight_layout()
    fig.savefig(FIG / "kmeans_silhouette.png", dpi=110)
    plt.close(fig)
    timings["clustering"] = time.time() - t

    if not skip_deep_learning:
        from ai_service.deep_learning import cnn_document_classifier, keras_skill_classifier, pytorch_profile_classifier

        t = time.time()
        metrics["keras_skill_classifier"] = keras_skill_classifier.train(train, val, test, MODELS)
        plot_confusion(metrics["keras_skill_classifier"]["test"], "Keras MLP category classifier - test", "cm_keras_classifier.png")
        timings["keras_mlp"] = time.time() - t

        t = time.time()
        metrics["cnn_document_classifier"] = cnn_document_classifier.train(data_pipeline.load_document_split(), MODELS)
        plot_confusion(metrics["cnn_document_classifier"]["test"], "CNN document classifier - test", "cm_cnn_documents.png")
        timings["cnn"] = time.time() - t

        t = time.time()
        metrics["pytorch_seniority_classifier"] = pytorch_profile_classifier.train(train, val, test, MODELS)
        plot_confusion(metrics["pytorch_seniority_classifier"]["test"], "PyTorch seniority classifier - test", "cm_pytorch_seniority.png")
        timings["pytorch_mlp"] = time.time() - t

    metrics["training_seconds"] = {k: round(v, 1) for k, v in timings.items()}
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    short = {
        "classification_test": {k: metrics["classification"]["test"][k] for k in ("accuracy", "precision_macro", "recall_macro", "f1_macro")},
        "regression_test": metrics["regression"]["test"],
        "clustering": {k: metrics["clustering"][k] for k in ("k_selected", "silhouette_test")},
    }
    for key in ("keras_skill_classifier", "cnn_document_classifier", "pytorch_seniority_classifier"):
        if key in metrics:
            short[key] = {k: metrics[key]["test"][k] for k in ("accuracy", "f1_macro")}
    print(json.dumps(short, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--skip-deep-learning", action="store_true")
    main(p.parse_args().skip_deep_learning)
