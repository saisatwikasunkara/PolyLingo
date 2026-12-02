from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "datasets"
ARTIFACTS = ROOT / "artifacts"


def build_pipeline():
    features = FeatureUnion([
        ("word_tfidf", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True)),
        ("char_tfidf", TfidfVectorizer(analyzer="char", ngram_range=(2, 5), sublinear_tf=True)),
    ])
    return Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(max_iter=2000, class_weight="balanced", C=3.0)),
    ])


def evaluate_dataset(filename: str, target: str, model_filename: str):
    frame = pd.read_csv(DATASETS / filename).dropna(subset=["text", target, "split"])
    train = frame[frame["split"].astype(str).str.lower() == "train"]
    test = frame[frame["split"].astype(str).str.lower() == "test"]
    if train.empty or test.empty:
        raise ValueError(f"{filename} must contain non-empty train and test splits")

    model = build_pipeline()
    model.fit(train["text"].astype(str), train[target].astype(str))
    predictions = model.predict(test["text"].astype(str))
    labels = sorted(frame[target].astype(str).unique().tolist())
    precision, recall, f1, _ = precision_recall_fscore_support(
        test[target].astype(str), predictions, average="weighted", zero_division=0
    )
    result = {
        "dataset": filename,
        "target": target,
        "train_samples": int(len(train)),
        "test_samples": int(len(test)),
        "correct_predictions": int((predictions == test[target].astype(str).to_numpy()).sum()),
        "accuracy": round(float(accuracy_score(test[target].astype(str), predictions)), 4),
        "precision_weighted": round(float(precision), 4),
        "recall_weighted": round(float(recall), 4),
        "f1_weighted": round(float(f1), 4),
        "labels": labels,
        "confusion_matrix": confusion_matrix(test[target].astype(str), predictions, labels=labels).tolist(),
        "classification_report": classification_report(
            test[target].astype(str), predictions, labels=labels, output_dict=True, zero_division=0
        ),
        "limitation": "Synthetic/curated educational dataset; results are not a real-world benchmark.",
    }
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(model, ARTIFACTS / model_filename)
    return result


def run_evaluation():
    ARTIFACTS.mkdir(exist_ok=True)
    results = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "algorithm": "TF-IDF (word 1-2 grams + character 2-5 grams) + Logistic Regression",
        "experiments": [
            evaluate_dataset("multilingual_intent_dataset.csv", "intent", "intent_classifier.joblib"),
            evaluate_dataset("language_detection_dataset.csv", "language_label", "language_classifier.joblib"),
        ],
    }
    output = ARTIFACTS / "evaluation_results.json"
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def load_classifier(task: str):
    filenames = {"intent": "intent_classifier.joblib", "language": "language_classifier.joblib"}
    if task not in filenames:
        raise ValueError("task must be 'intent' or 'language'")
    path = ARTIFACTS / filenames[task]
    if not path.exists():
        run_evaluation()
    return joblib.load(path)
