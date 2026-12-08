"""
EXPERIMENT 3 (PyTorch): candidate seniority classifier from resume text.

Task  : predict the seniority band (Junior < 2y, Mid 2-5y, Senior > 5y).
Input : TF-IDF of the cleaned resume text with ALL DIGITS REMOVED, so the
        model cannot simply read "5 years" or date ranges; it must rely on
        textual cues such as the number of positions/projects listed.
Model : 2-hidden-layer MLP, Adam, cross-entropy, early stopping on val loss.
This is separate from the Keras experiment by design (different task,
input representation and framework).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from torch import nn

from ai_service.preprocessing.text_cleaner import clean_text

LEVELS = ["Junior", "Mid", "Senior"]
MODEL_FILE = "pytorch_seniority_classifier.pt"
VEC_FILE = "pytorch_seniority_tfidf.joblib"
META_FILE = "pytorch_seniority_meta.json"


def text_without_digits(text: str) -> str:
    return re.sub(r"\d+", " ", clean_text(text or ""))


def seniority(years: float) -> str:
    return "Junior" if years < 2 else "Mid" if years <= 5 else "Senior"


class ProfileMLP(nn.Module):
    def __init__(self, input_dim: int, n_classes: int = 3):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 256), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(256, 64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64, n_classes),
        )

    def forward(self, x):
        return self.net(x)


def _labels(df: pd.DataFrame) -> np.ndarray:
    return df["years_experience"].map(lambda y: LEVELS.index(seniority(float(y)))).to_numpy()


def train(train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame, out_dir: Path, seed: int = 42) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

    torch.manual_seed(seed)
    np.random.seed(seed)
    # Rows whose experience was imputed have an unreliable label: exclude them.
    train_df, val_df, test_df = (d[~d["years_imputed"].astype(str).str.lower().eq("true")] for d in (train_df, val_df, test_df))
    vec = TfidfVectorizer(preprocessor=text_without_digits, max_features=3000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    X_tr = torch.tensor(vec.fit_transform(train_df["resume_text"]).toarray(), dtype=torch.float32)
    X_va = torch.tensor(vec.transform(val_df["resume_text"]).toarray(), dtype=torch.float32)
    X_te = torch.tensor(vec.transform(test_df["resume_text"]).toarray(), dtype=torch.float32)
    y_tr, y_va, y_te = (torch.tensor(_labels(d)) for d in (train_df, val_df, test_df))

    model = ProfileMLP(X_tr.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss()
    best, best_state, patience, history = float("inf"), None, 0, {"train_loss": [], "val_loss": [], "val_accuracy": []}
    for epoch in range(100):
        model.train()
        perm = torch.randperm(len(X_tr))
        epoch_loss = 0.0
        for i in range(0, len(perm), 32):
            b = perm[i:i + 32]
            opt.zero_grad()
            loss = loss_fn(model(X_tr[b]), y_tr[b])
            loss.backward()
            opt.step()
            epoch_loss += loss.item() * len(b)
        model.eval()
        with torch.no_grad():
            logits = model(X_va)
            val_loss = loss_fn(logits, y_va).item()
            val_acc = (logits.argmax(1) == y_va).float().mean().item()
        history["train_loss"].append(round(epoch_loss / len(X_tr), 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_accuracy"].append(round(val_acc, 4))
        if val_loss < best - 1e-4:
            best, best_state, patience = val_loss, {k: v.clone() for k, v in model.state_dict().items()}, 0
        else:
            patience += 1
            if patience >= 8:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        pred = model(X_te).argmax(1).numpy()
    y_true = y_te.numpy()
    torch.save(model.state_dict(), out_dir / MODEL_FILE)
    joblib.dump(vec, out_dir / VEC_FILE)
    (out_dir / META_FILE).write_text(json.dumps({"input_dim": X_tr.shape[1], "classes": LEVELS}))
    majority = np.bincount(y_tr.numpy()).argmax()
    return {
        "task": "seniority band from digit-free resume text",
        "split_sizes": {"train": len(y_tr), "val": len(y_va), "test": len(y_te)},
        "epochs_run": len(history["train_loss"]),
        "history": history,
        "test": {
            "accuracy": round(accuracy_score(y_true, pred), 4),
            "precision_macro": round(precision_score(y_true, pred, average="macro", zero_division=0), 4),
            "recall_macro": round(recall_score(y_true, pred, average="macro", zero_division=0), 4),
            "f1_macro": round(f1_score(y_true, pred, average="macro"), 4),
            "labels": LEVELS,
            "confusion_matrix": confusion_matrix(y_true, pred).tolist(),
            "majority_class_baseline_accuracy": round(float((y_true == majority).mean()), 4),
        },
    }


class SeniorityClassifier:
    def __init__(self, model_dir: Path):
        meta = json.loads((model_dir / META_FILE).read_text())
        self.vec = joblib.load(model_dir / VEC_FILE)
        self.model = ProfileMLP(meta["input_dim"])
        self.model.load_state_dict(torch.load(model_dir / MODEL_FILE, map_location="cpu", weights_only=True))
        self.model.eval()
        self.classes = meta["classes"]

    def predict(self, resume_text: str) -> dict:
        x = torch.tensor(self.vec.transform([resume_text]).toarray(), dtype=torch.float32)
        with torch.no_grad():
            probs = torch.softmax(self.model(x), dim=1)[0].numpy()
        i = int(probs.argmax())
        return {"seniority": self.classes[i], "confidence": round(float(probs[i]), 4),
                "probabilities": {c: round(float(p), 4) for c, p in zip(self.classes, probs)}}
