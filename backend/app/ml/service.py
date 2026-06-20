import json

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository
from app.logs.service import LogService
from app.ml.classification import run_decision_tree, run_logistic_regression, run_random_forest
from app.ml.clustering import run_dbscan, run_kmeans
from app.ml.dimension import pca_2d
from app.ml.evaluator import classification_insights, clustering_insights, regression_insights
from app.ml.preprocess import DEFAULT_CLUSTER_FEATURES, prepare_cluster_features, prepare_supervised
from app.ml.regression import run_gradient_boosting_regressor, run_linear_regression, run_random_forest_regressor
from app.ml.repository import AnalysisTaskRepository
from app.ml.schemas import (
    MlClassificationRequest,
    MlClusteringRequest,
    MlDimensionRequest,
    MlRegressionRequest,
)


MAX_CLUSTER_ROWS = 3000


class MlService:
    def __init__(self, db: Session):
        self.db = db
        self.dataset_repo = DatasetRepository(db)
        self.task_repo = AnalysisTaskRepository(db)
        self.log_service = LogService(db)

    def _load(self, dataset_id: int, user_id: int, source: str):
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        if source == "processed" and not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据，请先清洗或选择原始数据")
        return load_dataframe(ds, source)

    def run_clustering(self, user_id: int, body: MlClusteringRequest) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        X, features = prepare_cluster_features(df, body.feature_columns)
        original_rows = len(X)
        if len(X) > MAX_CLUSTER_ROWS:
            X = X.sample(MAX_CLUSTER_ROWS, random_state=42)
        algos = body.algorithms or ["kmeans", "dbscan"]
        params = body.params or {}
        results = []

        runners = {
            "kmeans": lambda: run_kmeans(X, n_clusters=int(params.get("n_clusters", 4))),
            "dbscan": lambda: run_dbscan(
                X,
                eps=float(params.get("eps", 0.5)),
                min_samples=int(params.get("min_samples", 5)),
            ),
        }

        for name in algos:
            key = name.lower().replace("-", "_")
            if key not in runners:
                continue
            result = runners[key]()
            result["insights"] = clustering_insights(result)
            task = self.task_repo.create(
                user_id=user_id,
                dataset_id=body.dataset_id,
                task_name=f"聚类分析-{result['algorithm']}",
                analysis_type="clustering",
                algorithm=result["algorithm"],
                feature_columns=features,
                target_column=None,
                params=result.get("params", params),
                metrics=result,
            )
            result["task_id"] = task.id
            results.append(result)

        self.db.commit()
        self.log_service.log_action(
            user_id, "ml", "dataset", body.dataset_id, f"聚类分析完成（{len(results)} 个算法）"
        )
        self.db.commit()
        return {
            "dataset_id": body.dataset_id,
            "feature_columns": features,
            "sampled_rows": len(X),
            "original_rows": original_rows,
            "results": results,
        }

    def run_classification(self, user_id: int, body: MlClassificationRequest) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        X, y, features, label_desc = prepare_supervised(
            df, body.target_column, body.feature_columns, for_classification=True
        )
        algos = body.algorithms or ["logistic_regression", "random_forest"]
        results = []

        runners = {
            "logistic_regression": lambda: run_logistic_regression(X, y),
            "random_forest": lambda: run_random_forest(X, y),
            "decision_tree": lambda: run_decision_tree(X, y),
        }

        for name in algos:
            key = name.lower().replace("-", "_")
            if key not in runners:
                continue
            result = runners[key]()
            result["insights"] = classification_insights(result)
            task = self.task_repo.create(
                user_id=user_id,
                dataset_id=body.dataset_id,
                task_name=f"亏损识别-{result['algorithm']}",
                analysis_type="classification",
                algorithm=result["algorithm"],
                feature_columns=features,
                target_column=body.target_column,
                params={"target": "Profit<0"},
                metrics=result,
            )
            result["task_id"] = task.id
            results.append(result)

        self.db.commit()
        self.log_service.log_action(
            user_id, "ml", "dataset", body.dataset_id, f"分类分析完成（{len(results)} 个算法）"
        )
        self.db.commit()
        return {
            "dataset_id": body.dataset_id,
            "target_column": body.target_column,
            "label": label_desc or "Profit < 0 为亏损",
            "results": results,
        }

    def run_regression(self, user_id: int, body: MlRegressionRequest) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        X, y, features, _ = prepare_supervised(
            df, body.target_column, body.feature_columns, for_classification=False
        )
        algos = body.algorithms or ["linear_regression", "random_forest"]
        results = []

        runners = {
            "linear_regression": lambda: run_linear_regression(X, y),
            "random_forest": lambda: run_random_forest_regressor(X, y),
            "gradient_boosting": lambda: run_gradient_boosting_regressor(X, y),
        }

        for name in algos:
            key = name.lower().replace("-", "_")
            if key not in runners:
                continue
            result = runners[key]()
            result["insights"] = regression_insights(result)
            task = self.task_repo.create(
                user_id=user_id,
                dataset_id=body.dataset_id,
                task_name=f"销售预测-{result['algorithm']}",
                analysis_type="regression",
                algorithm=result["algorithm"],
                feature_columns=features,
                target_column=body.target_column,
                params={"target_column": body.target_column},
                metrics=result,
            )
            result["task_id"] = task.id
            results.append(result)

        self.db.commit()
        self.log_service.log_action(
            user_id, "ml", "dataset", body.dataset_id, f"回归分析完成（{len(results)} 个算法）"
        )
        self.db.commit()
        return {"dataset_id": body.dataset_id, "target_column": body.target_column, "results": results}

    def run_dimension_reduction(self, user_id: int, body: MlDimensionRequest) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        X, features = prepare_cluster_features(df, body.feature_columns or DEFAULT_CLUSTER_FEATURES)
        pca = pca_2d(X)
        return {"dataset_id": body.dataset_id, "feature_columns": features, "pca": pca}

    def list_tasks(self, user_id: int, dataset_id: int | None = None) -> list[dict]:
        rows = self.task_repo.list_tasks(user_id, dataset_id)
        return [self._task_summary(t) for t in rows]

    def get_task(self, user_id: int, task_id: int) -> dict:
        task = self.task_repo.get_by_id(task_id, user_id)
        if task is None:
            raise HTTPException(status_code=404, detail="分析任务不存在")
        return self._task_detail(task)

    def _task_summary(self, task) -> dict:
        return {
            "id": task.id,
            "dataset_id": task.dataset_id,
            "task_name": task.task_name,
            "analysis_type": task.analysis_type,
            "algorithm": task.algorithm,
            "created_at": task.created_at.isoformat() if task.created_at else "",
        }

    def _task_detail(self, task) -> dict:
        metrics = json.loads(task.metrics_json or "{}")
        return {
            **self._task_summary(task),
            "feature_columns": json.loads(task.feature_columns or "[]"),
            "target_column": task.target_column,
            "params": json.loads(task.params_json or "{}"),
            "metrics": metrics,
        }
