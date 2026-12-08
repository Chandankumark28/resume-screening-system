"""
EXPERIMENT 1 (TensorFlow / Keras): neural-network skill-category classifier.

Input : multi-hot vector over the skill taxonomy + standardised numeric profile
        features (same information as the scikit-learn classifier, so the two
        can be compared fairly).
Output: softmax over the 7 job categories.
Trained on the synthetic train split, early-stopped on validation, evaluated
once on test.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import numpy as np
import pandas as pd

from ai_service.features import NUMERIC_FEATURES, multi_hot
from ai_service.skill_extraction.skills_db import CATEGORIES

MODEL_FILE = "keras_skill_classifier.keras"
META_FILE = "keras_skill_classifier_meta.json"


def _features(df: pd.DataFrame, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    hot = np.stack([multi_hot(s.split(";")) for s in df["skills"]])
    num = (df[NUMERIC_FEATURES].to_numpy(np.float32) - mean) / std
    return np.hstack([hot, num]).astype(np.float32)


def build_model(input_dim: int, n_classes: int):
    from tensorflow import keras

    model = keras.Sequential([
        keras.layers.Input(shape=(input_dim,)),
        keras.layers.Dense(128, activation="relu"),
        keras.layers.Dropout(0.3),
        keras.layers.Dense(64, activation="relu"),
        keras.layers.Dropout(0.2),
        keras.layers.Dense(n_classes, activation="softmax"),
    ])
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def train(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame, out_dir: Path, seed: int = 42) -> dict:
    import tensorflow as tf
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

    tf.keras.utils.set_random_seed(seed)
    mean = train[NUMERIC_FEATURES].to_numpy(np.float32).mean(axis=0)
    std = train[NUMERIC_FEATURES].to_numpy(np.float32).std(axis=0) + 1e-6
    idx = {c: i for i, c in enumerate(CATEGORIES)}
    X = {n: _features(d, mean, std) for n, d in (("train", train), ("val", val), ("test", test))}
    y = {n: d["category"].map(idx).to_numpy() for n, d in (("train", train), ("val", val), ("test", test))}

    model = build_model(X["train"].shape[1], len(CATEGORIES))
    stop = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=8, restore_best_weights=True)
    hist = model.fit(X["train"], y["train"], validation_data=(X["val"], y["val"]), epochs=100,
                     batch_size=32, callbacks=[stop], verbose=0)
    pred = model.predict(X["test"], verbose=0).argmax(axis=1)
    model.save(out_dir / MODEL_FILE)
    (out_dir / META_FILE).write_text(json.dumps({"mean": mean.tolist(), "std": std.tolist(), "classes": CATEGORIES}))
    return {
        "epochs_run": len(hist.history["loss"]),
        "best_val_loss": round(float(min(hist.history["val_loss"])), 4),
        "history": {k: [round(float(v), 4) for v in vals] for k, vals in hist.history.items()},
        "test": {
            "accuracy": round(accuracy_score(y["test"], pred), 4),
            "precision_macro": round(precision_score(y["test"], pred, average="macro", zero_division=0), 4),
            "recall_macro": round(recall_score(y["test"], pred, average="macro", zero_division=0), 4),
            "f1_macro": round(f1_score(y["test"], pred, average="macro"), 4),
            "labels": CATEGORIES,
            "confusion_matrix": confusion_matrix(y["test"], pred).tolist(),
        },
    }


class KerasSkillClassifier:
    def __init__(self, model_dir: Path):
        from tensorflow import keras

        self.model = keras.models.load_model(model_dir / MODEL_FILE)
        meta = json.loads((model_dir / META_FILE).read_text())
        self.mean, self.std, self.classes = np.array(meta["mean"]), np.array(meta["std"]), meta["classes"]

    def predict(self, skills: list[str], numeric: dict) -> dict:
        row = pd.DataFrame([{**numeric, "skills": ";".join(skills)}])
        probs = self.model.predict(_features(row, self.mean, self.std), verbose=0)[0]
        order = probs.argsort()[::-1]
        return {"category": self.classes[order[0]], "confidence": round(float(probs[order[0]]), 4),
                "top_categories": [(self.classes[i], round(float(probs[i]), 4)) for i in order[:3]]}
