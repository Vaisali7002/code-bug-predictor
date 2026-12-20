import json
import os
import random
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

FEATURES = ["loc", "params", "complexity", "max_nesting", "bare_excepts"]


def generate_dataset(n_samples: int = 500, seed: int = 42) -> pd.DataFrame:
    """Generate a starter labeled dataset of Python function metrics."""
    rng = random.Random(seed)
    rows = []

    for _ in range(n_samples):
        loc = rng.randint(3, 90)
        params = rng.randint(0, 8)
        complexity = rng.randint(1, 20)
        max_nesting = rng.randint(0, 6)
        bare_excepts = rng.choices([0, 1, 2], weights=[0.78, 0.17, 0.05])[0]

        # Hidden risk score with noise to mimic real-world defect patterns
        risk = (
            (complexity >= 8) * 2.2
            + (max_nesting >= 3) * 1.8
            + (loc >= 40) * 1.5
            + (params >= 5) * 1.0
            + (bare_excepts > 0) * 2.5
            + rng.gauss(0, 1.0)
        )
        is_buggy = 1 if risk >= 3.2 else 0

        rows.append({
            "loc": loc,
            "params": params,
            "complexity": complexity,
            "max_nesting": max_nesting,
            "bare_excepts": bare_excepts,
            "is_buggy": is_buggy,
        })

    return pd.DataFrame(rows)


def main():
    os.makedirs("data", exist_ok=True)
    os.makedirs("models", exist_ok=True)

    df = generate_dataset(n_samples=500)
    df.to_csv("data/dataset.csv", index=False)

    X = df[FEATURES]
    y = df["is_buggy"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    report_dict = classification_report(
        y_test, y_pred, target_names=["Clean", "Buggy"], output_dict=True
    )
    cm = confusion_matrix(y_test, y_pred).tolist()
    importances = {
        name: round(float(imp), 4)
        for name, imp in zip(FEATURES, model.feature_importances_)
    }

    metrics_out = {
        "accuracy": round(float(report_dict["accuracy"]), 4),
        "precision": round(float(report_dict["Buggy"]["precision"]), 4),
        "recall": round(float(report_dict["Buggy"]["recall"]), 4),
        "f1": round(float(report_dict["Buggy"]["f1-score"]), 4),
        "confusion_matrix": cm,
        "feature_importances": importances,
        "test_samples": len(y_test),
        "total_samples": len(df),
    }

    with open("models/metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_out, f, indent=2)

    joblib.dump(model, "models/bug_model.joblib")
    print("=== Evaluation on Test Set ===")
    print(classification_report(y_test, y_pred, target_names=["Clean (0)", "Buggy (1)"]))
    print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred))
    print("\nSaved model to models/bug_model.joblib and metrics to models/metrics.json")


if __name__ == "__main__":
    main()
