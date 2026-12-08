"""
K-Means clustering of candidates by skill profile.

skills -> TF-IDF -> TruncatedSVD (dense, 20 dims) -> L2 normalise -> K-Means.
k is chosen on the TRAIN split by silhouette score (k = 4..9). Each cluster is
named after the dominant category of its members plus its top skills, giving
groups such as "Data Analyst" or "Machine Learning Engineer".
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer

from ai_service.features import split_skills


def _embedder() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(tokenizer=split_skills, lowercase=False, token_pattern=None)),
        ("svd", TruncatedSVD(n_components=20, random_state=42)),
        ("norm", Normalizer()),
    ])


def train(train_df: pd.DataFrame, test_df: pd.DataFrame, k_range=range(4, 10)) -> tuple[dict, dict]:
    embedder = _embedder().fit(train_df["skills"])
    Z = embedder.transform(train_df["skills"])
    sil = {}
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(Z)
        sil[k] = round(float(silhouette_score(Z, km.labels_)), 4)
    best_k = max(sil, key=sil.get)
    km = KMeans(n_clusters=best_k, n_init=10, random_state=42).fit(Z)

    # Name clusters from the training members.
    names, top_skills = {}, {}
    frame = train_df.assign(cluster=km.labels_)
    for c, grp in frame.groupby("cluster"):
        dominant = grp["category"].value_counts()
        skills = grp["skills"].str.split(";").explode().value_counts().head(6).index.tolist()
        share = dominant.iloc[0] / len(grp)
        names[int(c)] = dominant.index[0] if share >= 0.5 else f"Mixed: {dominant.index[0]} / {dominant.index[1]}"
        top_skills[int(c)] = skills

    Zt = embedder.transform(test_df["skills"])
    test_labels = km.predict(Zt)
    metrics = {
        "k_selected": best_k,
        "silhouette_by_k_train": sil,
        "silhouette_test": round(float(silhouette_score(Zt, test_labels)), 4),
        "adjusted_rand_index_vs_category_test": round(float(adjusted_rand_score(test_df["category"], test_labels)), 4),
        "cluster_names": names,
        "cluster_top_skills": top_skills,
        "cluster_sizes_train": frame["cluster"].value_counts().sort_index().astype(int).to_dict(),
    }
    model = {"embedder": embedder, "kmeans": km, "names": names, "top_skills": top_skills}
    return model, metrics


def predict(model: dict, skills: list[str]) -> dict:
    z = model["embedder"].transform([";".join(sorted(set(skills)))])
    c = int(model["kmeans"].predict(z)[0])
    dist = np.linalg.norm(model["kmeans"].cluster_centers_ - z, axis=1)
    return {"cluster_id": c, "cluster_name": model["names"][c], "cluster_top_skills": model["top_skills"][c],
            "distance_to_centroid": round(float(dist[c]), 4)}
