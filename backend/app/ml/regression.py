import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from app.ml.preprocess import RANDOM_STATE


def run_linear_regression(X, y) -> dict:
    return _run_regressor("linear_regression", LinearRegression(), X, y)


def run_random_forest_regressor(X, y) -> dict:
    return _run_regressor(
        "random_forest",
        RandomForestRegressor(n_estimators=100, random_state=RANDOM_STATE, max_depth=12),
        X,
        y,
    )


def run_gradient_boosting_regressor(X, y) -> dict:
    return _run_regressor(
        "gradient_boosting",
        GradientBoostingRegressor(n_estimators=100, random_state=RANDOM_STATE, max_depth=5),
        X,
        y,
    )


def _run_regressor(name: str, model, X, y) -> dict:
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RANDOM_STATE)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
        "mse": round(float(mean_squared_error(y_test, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
    }

    scatter = [
        {"actual": round(float(a), 2), "predicted": round(float(p), 2)}
        for a, p in zip(y_test[:200], y_pred[:200])
    ]

    importance = []
    if hasattr(model, "feature_importances_"):
        pairs = sorted(zip(X.columns, model.feature_importances_), key=lambda x: x[1], reverse=True)[:15]
        importance = [{"feature": f, "importance": round(float(v), 4)} for f, v in pairs]
    elif hasattr(model, "coef_"):
        pairs = sorted(zip(X.columns, np.abs(model.coef_)), key=lambda x: x[1], reverse=True)[:15]
        importance = [{"feature": f, "importance": round(float(v), 4)} for f, v in pairs]

    return {
        "algorithm": name,
        "metrics": metrics,
        "prediction_scatter": scatter,
        "feature_importance": importance,
    }
