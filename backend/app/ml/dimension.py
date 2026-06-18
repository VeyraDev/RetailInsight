import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


def pca_2d(X: pd.DataFrame, labels: np.ndarray | None = None) -> dict:
    scaler = StandardScaler()
    scaled = scaler.fit_transform(X)
    coords = PCA(n_components=2, random_state=42).fit_transform(scaled)
    points = []
    for i in range(len(coords)):
        pt = {"x": round(float(coords[i, 0]), 4), "y": round(float(coords[i, 1]), 4)}
        if labels is not None:
            pt["cluster"] = int(labels[i])
        points.append(pt)
    return {"points": points, "n_components": 2}
