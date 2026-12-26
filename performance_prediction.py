"""Live academic performance & mastery prediction engine using trained RF & LR models."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

import config
from database.db import (
    get_learning_progress_for_user,
    get_quiz_attempts_for_user,
    get_student_profile,
)
from utils.helpers import clamp
from utils.preprocessing import FEATURE_COLUMNS


class PerformancePredictor:
    """Loads trained Scikit-learn pipelines and predicts student performance & mastery."""

    def __init__(self) -> None:
        self._rf_pipeline = None
        self._lr_pipeline = None
        self._metrics: Dict[str, Any] = {}

    def _ensure_loaded(self) -> None:
        if (
            not config.RF_MODEL_PATH.exists()
            or not config.LR_MODEL_PATH.exists()
            or not config.MODEL_METRICS_PATH.exists()
        ):
            from ml_models.train_models import train_and_evaluate_all

            train_and_evaluate_all()

        if self._rf_pipeline is None:
            self._rf_pipeline = joblib.load(config.RF_MODEL_PATH)
        if self._lr_pipeline is None:
            self._lr_pipeline = joblib.load(config.LR_MODEL_PATH)
        if not self._metrics and config.MODEL_METRICS_PATH.exists():
            self._metrics = json.loads(
                config.MODEL_METRICS_PATH.read_text(encoding="utf-8")
            )

    def get_model_metrics(self) -> Dict[str, Any]:
        """Return saved held-out evaluation metrics for all models."""
        self._ensure_loaded()
        return self._metrics

    @staticmethod
    def _build_feature_row(
        attempts_chrono: List[Dict[str, Any]],
        profile: Optional[Dict[str, Any]],
        topic_avg_override: Optional[float] = None,
        topic_recent_override: Optional[float] = None,
        topic_failures_override: Optional[int] = None,
    ) -> pd.DataFrame:
        """Map live student quiz history & profile into the UCI-aligned feature schema."""
        study_hours = float((profile or {}).get("study_hours_per_week", 6.0))
        scores = [float(a["score_pct"]) for a in attempts_chrono]

        if topic_avg_override is not None and topic_recent_override is not None:
            g1_pct = float(topic_avg_override)
            g2_pct = float(topic_recent_override)
            avg_prior = (g1_pct + g2_pct) / 2.0
            trend = g2_pct - g1_pct
            failures = int(topic_failures_override or 0)
        elif len(scores) == 1:
            g1_pct = scores[0]
            g2_pct = scores[0]
            avg_prior = scores[0]
            trend = 0.0
            failures = 1 if scores[0] < 50.0 else 0
        else:
            split_idx = max(1, len(scores) // 2)
            early_scores = scores[:split_idx]
            recent_scores = scores[split_idx:]
            g1_pct = float(np.mean(early_scores))
            g2_pct = float(np.mean(recent_scores))
            avg_prior = float(np.mean(scores))
            trend = scores[-1] - g1_pct
            failures = sum(1 for s in scores if s < 50.0)

        # In live app usage, low quiz engagement (< 2h/wk) acts as proxy for study consistency
        absences_proxy = max(0.0, (4.0 - min(study_hours, 4.0)) * 2.0)

        row = {
            "g1_pct": round(g1_pct, 2),
            "g2_pct": round(g2_pct, 2),
            "avg_prior_pct": round(avg_prior, 2),
            "score_trend": round(trend, 2),
            "study_hours_per_week": round(study_hours, 2),
            "past_failures": float(failures),
            "absences": round(absences_proxy, 2),
            "support_flag": 1,
            "higher_ed_goal": 1,
        }
        return pd.DataFrame([row], columns=FEATURE_COLUMNS)

    def predict_for_student(
        self, user_id: int, db_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """Predict overall expected academic score, mastery probability, and confidence."""
        self._ensure_loaded()
        attempts_desc = get_quiz_attempts_for_user(user_id, db_path=db_path)
        attempts_chrono = list(reversed(attempts_desc))
        profile = get_student_profile(user_id, db_path=db_path)
        progress = get_learning_progress_for_user(user_id, db_path=db_path)

        if not attempts_chrono:
            return {
                "has_sufficient_data": False,
                "attempts_count": 0,
                "observed_avg_score": None,
                "predicted_score": None,
                "ci_low": None,
                "ci_high": None,
                "confidence_pct": None,
                "lr_mastery_probability": None,
                "lr_will_master": None,
                "mean_bkt_mastery": round(
                    float(np.mean([p["mastery_probability"] for p in progress]))
                    if progress
                    else config.BKT_DEFAULTS["p_init"],
                    4,
                ),
                "note": "Complete at least one quiz so Random Forest & Logistic Regression can generate predictions from your observed performance.",
            }

        features_df = self._build_feature_row(attempts_chrono, profile)

        # Random Forest prediction + ensemble tree variance for 95% prediction interval
        imputer = self._rf_pipeline.named_steps["imputer"]
        rf_model = self._rf_pipeline.named_steps["rf"]
        X_imp = imputer.transform(features_df)
        tree_preds = np.array([tree.predict(X_imp)[0] for tree in rf_model.estimators_])

        pred_mean = float(np.mean(tree_preds))
        pred_std = float(np.std(tree_preds))
        ci_low = clamp(pred_mean - 1.96 * pred_std, 0.0, 100.0)
        ci_high = clamp(pred_mean + 1.96 * pred_std, 0.0, 100.0)

        # Confidence combines ensemble agreement and sample size maturity
        interval_penalty = min(40.0, pred_std * 2.2)
        sample_bonus = min(15.0, len(attempts_chrono) * 2.5)
        confidence_pct = clamp(85.0 - interval_penalty + sample_bonus, 35.0, 96.0)

        # Logistic Regression mastery probability
        lr_prob = float(self._lr_pipeline.predict_proba(features_df)[0, 1])

        observed_avg = float(np.mean([float(a["score_pct"]) for a in attempts_chrono]))
        attempted_progress = [p for p in progress if p["attempts_count"] > 0]
        mean_bkt = (
            float(np.mean([p["mastery_probability"] for p in attempted_progress]))
            if attempted_progress
            else config.BKT_DEFAULTS["p_init"]
        )

        return {
            "has_sufficient_data": True,
            "attempts_count": len(attempts_chrono),
            "observed_avg_score": round(observed_avg, 2),
            "predicted_score": round(clamp(pred_mean, 0.0, 100.0), 2),
            "prediction_std": round(pred_std, 2),
            "ci_low": round(ci_low, 2),
            "ci_high": round(ci_high, 2),
            "confidence_pct": round(confidence_pct, 1),
            "lr_mastery_probability": round(lr_prob, 4),
            "lr_will_master": lr_prob >= 0.5,
            "mean_bkt_mastery": round(mean_bkt, 4),
            "feature_snapshot": features_df.iloc[0].to_dict(),
        }

    def predict_topic_mastery_probabilities(
        self, user_id: int, db_path: Optional[Path] = None
    ) -> List[Dict[str, Any]]:
        """Combine Logistic Regression readiness & BKT mastery per topic."""
        self._ensure_loaded()
        attempts_desc = get_quiz_attempts_for_user(user_id, db_path=db_path)
        attempts_chrono = list(reversed(attempts_desc))
        profile = get_student_profile(user_id, db_path=db_path)
        progress_list = get_learning_progress_for_user(user_id, db_path=db_path)

        results: List[Dict[str, Any]] = []
        for item in progress_list:
            if item["attempts_count"] > 0:
                feat_df = self._build_feature_row(
                    attempts_chrono=attempts_chrono,
                    profile=profile,
                    topic_avg_override=float(item["avg_score"]),
                    topic_recent_override=float(item["last_score"]),
                    topic_failures_override=int(item["consecutive_low_scores"]),
                )
                lr_prob = float(self._lr_pipeline.predict_proba(feat_df)[0, 1])
                rf_expected = float(self._rf_pipeline.predict(feat_df)[0])
            else:
                lr_prob = None
                rf_expected = None

            results.append(
                {
                    "topic_id": item["topic_id"],
                    "topic_name": item["topic_name"],
                    "subject_name": item["subject_name"],
                    "attempts_count": item["attempts_count"],
                    "observed_avg_score": item["avg_score"],
                    "bkt_mastery_prob": item["mastery_probability"],
                    "lr_mastery_prob": round(lr_prob, 4) if lr_prob is not None else None,
                    "rf_predicted_score": round(clamp(rf_expected, 0.0, 100.0), 2)
                    if rf_expected is not None
                    else None,
                    "current_difficulty": item["current_difficulty"],
                    "is_mastered": bool(item["is_mastered"]),
                }
            )
        return results


_PREDICTOR_SINGLETON: Optional[PerformancePredictor] = None


def get_predictor() -> PerformancePredictor:
    """Return a cached PerformancePredictor instance."""
    global _PREDICTOR_SINGLETON
    if _PREDICTOR_SINGLETON is None:
        _PREDICTOR_SINGLETON = PerformancePredictor()
    return _PREDICTOR_SINGLETON
