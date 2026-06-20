import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from app.ml.dimension import pca_2d


def run_kmeans(X: pd.DataFrame, n_clusters: int = 4) -> dict:
    scaler = StandardScaler()
    scaled = scaler.fit_transform(X)
    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = model.fit_predict(scaled)
    return _build_result("kmeans", X, labels, scaled)


def run_dbscan(X: pd.DataFrame, eps: float = 0.5, min_samples: int = 5) -> dict:
    scaler = StandardScaler()
    scaled = scaler.fit_transform(X)
    model = DBSCAN(eps=eps, min_samples=min_samples)
    labels = model.fit_predict(scaled)
    return _build_result("dbscan", X, labels, scaled, eps=eps, min_samples=min_samples)


def _build_result(
    algorithm: str,
    X: pd.DataFrame,
    labels: np.ndarray,
    scaled: np.ndarray,
    **params,
) -> dict:
    unique = set(labels.tolist())
    n_clusters = len(unique - {-1}) if -1 in unique else len(unique)
    n_noise = int((labels == -1).sum()) if -1 in unique else 0

    metrics: dict = {"n_clusters": n_clusters, "n_noise": n_noise}
    warning = None

    if n_clusters >= 2 and n_noise < len(labels):
        valid_mask = labels != -1
        if valid_mask.sum() >= 2 and len(set(labels[valid_mask])) >= 2:
            valid_count = int(valid_mask.sum())
            sample_size = min(2000, valid_count)
            metrics["silhouette"] = round(
                float(
                    silhouette_score(
                        scaled[valid_mask],
                        labels[valid_mask],
                        sample_size=sample_size,
                        random_state=42,
                    )
                ),
                4,
            )
            metrics["calinski_harabasz"] = round(float(calinski_harabasz_score(scaled[valid_mask], labels[valid_mask])), 2)
            metrics["davies_bouldin"] = round(float(davies_bouldin_score(scaled[valid_mask], labels[valid_mask])), 4)
    elif algorithm == "dbscan" and (n_clusters == 0 or n_noise == len(labels)):
        warning = "DBSCAN 未识别有效簇（可能全为噪声），建议调大 eps 或减小 min_samples。"

    cluster_sizes: dict[str, int] = {}
    for lb in sorted(unique):
        cluster_sizes[str(int(lb))] = int((labels == lb).sum())

    cluster_means = []
    for lb in sorted(unique):
        if lb == -1:
            continue
        subset = X.loc[labels == lb]
        means = {col: round(float(subset[col].mean()), 2) for col in X.columns}
        cluster_means.append({"cluster": int(lb), "size": int(len(subset)), "means": means})

    pca = pca_2d(X, labels)

    return {
        "algorithm": algorithm,
        "params": params,
        "metrics": metrics,
        "cluster_sizes": cluster_sizes,
        "cluster_means": cluster_means,
        "pca": pca,
        "warning": warning,
    }
