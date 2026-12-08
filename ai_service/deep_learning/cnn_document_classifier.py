"""
EXPERIMENT 2 (TensorFlow / Keras CNN): scanned document-image classification.

Classes: resume, certificate, other. The CNN only learns VISUAL LAYOUT
(text blocks, borders, seals, tables). It does not read or understand resume
content. It is trained on synthetic, procedurally drawn document images (see
scripts/generate_datasets.py), so accuracy on real scans is unknown.

OpenCV preprocessing: grayscale -> Gaussian denoise -> resize 64x64 -> [0,1].
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import cv2
import numpy as np

from ai_service.preprocessing.image_preprocessing import preprocess_for_cnn

IMG_SIZE = 64
MODEL_FILE = "cnn_document_classifier.keras"
META_FILE = "cnn_document_classifier_meta.json"


def load_images(paths: list[Path]) -> np.ndarray:
    return np.stack([preprocess_for_cnn(cv2.imread(str(p)), IMG_SIZE) for p in paths])[..., None]


def build_model(n_classes: int):
    from tensorflow import keras

    model = keras.Sequential([
        keras.layers.Input(shape=(IMG_SIZE, IMG_SIZE, 1)),
        keras.layers.Conv2D(16, 3, activation="relu", padding="same"),
        keras.layers.MaxPooling2D(),
        keras.layers.Conv2D(32, 3, activation="relu", padding="same"),
        keras.layers.MaxPooling2D(),
        keras.layers.Conv2D(64, 3, activation="relu", padding="same"),
        keras.layers.MaxPooling2D(),
        keras.layers.GlobalAveragePooling2D(),
        keras.layers.Dense(64, activation="relu"),
        keras.layers.Dropout(0.3),
        keras.layers.Dense(n_classes, activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model


def train(split: dict, out_dir: Path, seed: int = 42) -> dict:
    import tensorflow as tf
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

    tf.keras.utils.set_random_seed(seed)
    X = {n: load_images(split[n][0]) for n in ("train", "val", "test")}
    y = {n: np.array(split[n][1]) for n in ("train", "val", "test")}
    model = build_model(len(split["classes"]))
    stop = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    hist = model.fit(X["train"], y["train"], validation_data=(X["val"], y["val"]), epochs=40, batch_size=32,
                     callbacks=[stop], verbose=0)
    pred = model.predict(X["test"], verbose=0).argmax(axis=1)
    model.save(out_dir / MODEL_FILE)
    (out_dir / META_FILE).write_text(json.dumps({"classes": split["classes"], "img_size": IMG_SIZE}))
    return {
        "split_sizes": {n: int(len(y[n])) for n in y},
        "epochs_run": len(hist.history["loss"]),
        "history": {k: [round(float(v), 4) for v in vals] for k, vals in hist.history.items()},
        "test": {
            "accuracy": round(accuracy_score(y["test"], pred), 4),
            "precision_macro": round(precision_score(y["test"], pred, average="macro", zero_division=0), 4),
            "recall_macro": round(recall_score(y["test"], pred, average="macro", zero_division=0), 4),
            "f1_macro": round(f1_score(y["test"], pred, average="macro"), 4),
            "labels": split["classes"],
            "confusion_matrix": confusion_matrix(y["test"], pred).tolist(),
        },
        "note": "Synthetic document images; performance on real scans is not measured.",
    }


class DocumentCNN:
    def __init__(self, model_dir: Path):
        from tensorflow import keras

        self.model = keras.models.load_model(model_dir / MODEL_FILE)
        self.classes = json.loads((model_dir / META_FILE).read_text())["classes"]

    def predict(self, image_bgr: np.ndarray) -> dict:
        x = preprocess_for_cnn(image_bgr, IMG_SIZE)[None, ..., None]
        probs = self.model.predict(x, verbose=0)[0]
        i = int(probs.argmax())
        return {"document_type": self.classes[i], "confidence": round(float(probs[i]), 4),
                "probabilities": {c: round(float(p), 4) for c, p in zip(self.classes, probs)},
                "note": "Layout-based classification only; the CNN does not read resume content."}
