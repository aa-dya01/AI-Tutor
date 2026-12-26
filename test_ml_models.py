"""Tests for BKT, Random Forest, Logistic Regression, and live Prediction Engine."""

from pathlib import Path

from database.db import get_all_topics, get_questions_by_topic
from ml_models.adaptive_engine import process_quiz_submission
from ml_models.knowledge_tracing import BayesianKnowledgeTracer, BKTParams
from ml_models.performance_prediction import PerformancePredictor
from modules.authentication import register_student


def test_bkt_updates_monotonically() -> None:
    bkt = BayesianKnowledgeTracer(BKTParams(p_init=0.25, p_transit=0.2, p_guess=0.25, p_slip=0.1))
    after_correct = bkt.update(0.25, is_correct=True)
    after_wrong = bkt.update(0.25, is_correct=False)
    assert after_correct > 0.25
    assert after_wrong < after_correct

    # Repeated correct answers drive mastery toward >= 0.85
    p = 0.25
    for _ in range(6):
        p = bkt.update(p, is_correct=True)
    assert p >= 0.85
    assert bkt.is_mastered(p) is True


def test_prediction_cold_start_and_live_inference(temp_db: Path) -> None:
    ok, _, uid = register_student("ml_student", "ml@example.edu", "Pass1234", "ML Student", db_path=temp_db)
    assert ok and uid is not None

    predictor = PerformancePredictor()
    cold_pred = predictor.predict_for_student(uid, db_path=temp_db)
    assert cold_pred["has_sufficient_data"] is False
    assert cold_pred["predicted_score"] is None

    # Complete one quiz with all correct answers
    topic = get_all_topics(db_path=temp_db)[0]
    qs = get_questions_by_topic(topic["id"], difficulty="beginner", db_path=temp_db)[:3]
    answers = [{"question": q, "selected_option": q["correct_option"], "response_time_sec": 12.0} for q in qs]
    process_quiz_submission(uid, topic["id"], "adaptive", answers, 36.0, db_path=temp_db)

    live_pred = predictor.predict_for_student(uid, db_path=temp_db)
    assert live_pred["has_sufficient_data"] is True
    assert 0.0 <= live_pred["predicted_score"] <= 100.0
    assert live_pred["ci_low"] <= live_pred["predicted_score"] <= live_pred["ci_high"]
    assert 0.0 <= live_pred["lr_mastery_probability"] <= 1.0
    assert live_pred["observed_avg_score"] == 100.0

    # Verify held-out metrics loaded
    metrics = predictor.get_model_metrics()
    assert metrics["random_forest"]["test_r2"] > 0.70
    assert metrics["logistic_regression"]["test_accuracy"] > 0.80
