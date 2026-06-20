import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from app.ml.preprocess import RANDOM_STATE


def run_logistic_regression(X, y) -> dict:
    return _run_classifier(
        "logistic_regression",
        LogisticRegression(max_iter=1000, solver="liblinear", random_state=RANDOM_STATE),
        X,
        y,
    )


def run_random_forest(X, y) -> dict:
    return _run_classifier(
        "random_forest",
        RandomForestClassifier(n_estimators=100, random_state=RANDOM_STATE, max_depth=10),
        X,
        y,
    )


def run_decision_tree(X, y) -> dict:
    return _run_classifier(
        "decision_tree",
        DecisionTreeClassifier(max_depth=8, random_state=RANDOM_STATE),
        X,
        y,
    )


def _run_classifier(name: str, model, X, y) -> dict:
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y if len(set(y)) > 1 else None
    )
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
    }
    cm = confusion_matrix(y_test, y_pred)
    importance = _feature_importance(model, list(X.columns))

    return {
        "algorithm": name,
        "metrics": metrics,
        "confusion_matrix": {
            "labels": [0, 1],
            "matrix": cm.tolist(),
        },
        "feature_importance": importance,
    }


def _feature_importance(model, feature_names: list[str]) -> list[dict]:
    if hasattr(model, "feature_importances_"):
        vals = model.feature_importances_
    elif hasattr(model, "coef_"):
        vals = np.abs(model.coef_[0])
    else:
        return []
    pairs = sorted(zip(feature_names, vals), key=lambda x: x[1], reverse=True)[:15]
    return [{"feature": f, "importance": round(float(v), 4)} for f, v in pairs]
