"""Reproducible ML training & evaluation pipeline for AI Tutor.

Trains:
1. Random Forest Regressor (expected academic score 0-100%)
2. Logistic Regression Classifier (topic/course mastery probability)
3. Evaluates Bayesian Knowledge Tracing on sequential interaction data

All preprocessing happens strictly inside Scikit-learn Pipelines fitted on
X_train only, preventing data leakage.
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import config
from data.download_datasets import ensure_sample_datasets
from ml_models.knowledge_tracing import evaluate_bkt_on_interactions
from utils.preprocessing import FEATURE_COLUMNS, run_preprocessing_pipeline


def train_and_evaluate_all() -> Dict[str, Any]:
    """Run data preprocessing, train RF & LR models, evaluate BKT, and persist artifacts."""
    config.MODEL_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    sample_paths = ensure_sample_datasets()

    df_clean, eda_summary = run_preprocessing_pipeline()
    X = df_clean[FEATURE_COLUMNS].copy()
    y_reg = df_clean["final_score_pct"].astype(float)
    y_cls = df_clean["is_mastered"].astype(int)

    # Single unified stratified train/test split (80% train, 20% test)
    (
        X_train,
        X_test,
        y_reg_train,
        y_reg_test,
        y_cls_train,
        y_cls_test,
    ) = train_test_split(
        X,
        y_reg,
        y_cls,
        test_size=0.20,
        random_state=42,
        stratify=y_cls,
    )

    # ------------------------------------------------------------------
    # Model 1: Random Forest Regressor (Academic Performance Prediction)
    # ------------------------------------------------------------------
    rf_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            (
                "rf",
                RandomForestRegressor(
                    n_estimators=200,
                    max_depth=8,
                    min_samples_leaf=4,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    rf_pipeline.fit(X_train, y_reg_train)
    rf_test_pred = rf_pipeline.predict(X_test)
    rf_train_pred = rf_pipeline.predict(X_train)

    rf_cv_r2 = cross_val_score(
        rf_pipeline, X_train, y_reg_train, cv=5, scoring="r2"
    )

    rf_model = rf_pipeline.named_steps["rf"]
    feature_importances = {
        col: round(float(imp), 4)
        for col, imp in sorted(
            zip(FEATURE_COLUMNS, rf_model.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }

    rf_metrics = {
        "algorithm": "RandomForestRegressor",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "train_r2": round(float(r2_score(y_reg_train, rf_train_pred)), 4),
        "cv_r2_mean": round(float(np.mean(rf_cv_r2)), 4),
        "cv_r2_std": round(float(np.std(rf_cv_r2)), 4),
        "test_mae": round(float(mean_absolute_error(y_reg_test, rf_test_pred)), 4),
        "test_rmse": round(float(root_mean_squared_error(y_reg_test, rf_test_pred)), 4),
        "test_r2": round(float(r2_score(y_reg_test, rf_test_pred)), 4),
        "feature_importances": feature_importances,
    }

    # ------------------------------------------------------------------
    # Model 2: Logistic Regression (Mastery / Proficiency Classifier)
    # ------------------------------------------------------------------
    lr_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "lr",
                LogisticRegression(
                    C=1.0,
                    max_iter=1000,
                    random_state=42,
                ),
            ),
        ]
    )
    lr_pipeline.fit(X_train, y_cls_train)
    lr_test_pred = lr_pipeline.predict(X_test)
    lr_test_prob = lr_pipeline.predict_proba(X_test)[:, 1]

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    lr_cv_acc = cross_val_score(lr_pipeline, X_train, y_cls_train, cv=skf, scoring="accuracy")
    lr_cv_auc = cross_val_score(lr_pipeline, X_train, y_cls_train, cv=skf, scoring="roc_auc")

    lr_model = lr_pipeline.named_steps["lr"]
    lr_coefs = {
        col: round(float(coef), 4)
        for col, coef in sorted(
            zip(FEATURE_COLUMNS, lr_model.coef_[0]),
            key=lambda x: abs(x[1]),
            reverse=True,
        )
    }

    lr_metrics = {
        "algorithm": "LogisticRegression",
        "target_definition": "Proficiency / Mastery (G3 >= 12 out of 20, i.e. >= 60%)",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "cv_accuracy_mean": round(float(np.mean(lr_cv_acc)), 4),
        "cv_roc_auc_mean": round(float(np.mean(lr_cv_auc)), 4),
        "test_accuracy": round(float(accuracy_score(y_cls_test, lr_test_pred)), 4),
        "test_precision": round(float(precision_score(y_cls_test, lr_test_pred, zero_division=0)), 4),
        "test_recall": round(float(recall_score(y_cls_test, lr_test_pred, zero_division=0)), 4),
        "test_f1": round(float(f1_score(y_cls_test, lr_test_pred, zero_division=0)), 4),
        "test_roc_auc": round(float(roc_auc_score(y_cls_test, lr_test_prob)), 4),
        "confusion_matrix": confusion_matrix(y_cls_test, lr_test_pred).tolist(),
        "standardized_coefficients": lr_coefs,
    }

    # ------------------------------------------------------------------
    # Model 3: Bayesian Knowledge Tracing (BKT) evaluation
    # ------------------------------------------------------------------
    bkt_metrics = evaluate_bkt_on_interactions(sample_paths["sample_interactions"])
    bkt_metrics["dataset_note"] = (
        "Evaluated on explicitly labeled synthetic ASSISTments-schema sample "
        "(data/sample/sample_student_interactions.csv); live student mastery updates "
        "in real time on SQLite student_responses."
    )

    # Persist artifacts
    joblib.dump(rf_pipeline, config.RF_MODEL_PATH)
    joblib.dump(lr_pipeline, config.LR_MODEL_PATH)

    metrics_payload = {
        "trained_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_source": eda_summary["dataset_source"],
        "feature_columns": FEATURE_COLUMNS,
        "random_forest": rf_metrics,
        "logistic_regression": lr_metrics,
        "bayesian_knowledge_tracing": bkt_metrics,
    }
    config.MODEL_METRICS_PATH.write_text(
        json.dumps(metrics_payload, indent=2), encoding="utf-8"
    )
    return metrics_payload


if __name__ == "__main__":
    results = train_and_evaluate_all()
    print("=== Random Forest Test Metrics ===")
    print(json.dumps(results["random_forest"], indent=2))
    print("=== Logistic Regression Test Metrics ===")
    print(json.dumps(results["logistic_regression"], indent=2))
    print("=== BKT Sample Sequence Metrics ===")
    print(json.dumps(results["bayesian_knowledge_tracing"], indent=2))
