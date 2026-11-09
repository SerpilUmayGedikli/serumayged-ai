"""Train a small synthetic classification model; no network, GPU or sensitive data."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "ai/phase-21-demo/artifacts"


def train() -> dict[str, object]:
    features, labels = make_classification(n_samples=240, n_features=6, n_informative=4, n_redundant=0, random_state=21)
    x_train, x_test, y_train, y_test = train_test_split(features, labels, test_size=0.25, random_state=21, stratify=labels)
    model = LogisticRegression(max_iter=500, random_state=21).fit(x_train, y_train)
    prediction = model.predict(x_test)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ARTIFACTS / "synthetic-classifier.joblib")
    report: dict[str, object] = {"dataset": "synthetic make_classification", "samples": 240, "features": 6, "accuracy": accuracy_score(y_test, prediction), "precision": precision_score(y_test, prediction), "recall": recall_score(y_test, prediction), "f1": f1_score(y_test, prediction), "confusion_matrix": confusion_matrix(y_test, prediction).tolist(), "artifact": "synthetic-classifier.joblib"}
    (ARTIFACTS / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
