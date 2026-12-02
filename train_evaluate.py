"""Train and evaluate PolyLingo's TF-IDF + Logistic Regression classifiers."""
import json
from ml.evaluation import run_evaluation

if __name__ == "__main__":
    results = run_evaluation()
    print("\nPOLYLINGO MODEL EVALUATION")
    print("Algorithm:", results["algorithm"])
    for item in results["experiments"]:
        print(f"\n{item['target']} ({item['dataset']})")
        print(f"Train: {item['train_samples']} | Test: {item['test_samples']}")
        print(f"Accuracy: {item['accuracy'] * 100:.2f}%")
        print(f"Precision: {item['precision_weighted'] * 100:.2f}%")
        print(f"Recall: {item['recall_weighted'] * 100:.2f}%")
        print(f"F1-score: {item['f1_weighted'] * 100:.2f}%")
        print("Confusion matrix:")
        for row in item["confusion_matrix"]:
            print(" ", row)
        print("Limitation:", item["limitation"])
    print("\nDetailed metrics: artifacts/evaluation_results.json")
    print("Trained models: artifacts/*.joblib")
