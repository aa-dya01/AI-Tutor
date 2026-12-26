"""End-to-end tests for adaptive difficulty, prerequisite recommendations, and persistence."""

from pathlib import Path

from database.db import (
    get_all_topics,
    get_questions_by_topic,
    get_quiz_attempts_for_user,
    get_recommendations_for_user,
    get_topic_progress,
)
from ml_models.adaptive_engine import process_quiz_submission, select_next_adaptive_question
from modules.authentication import register_student


def _wrong_option(correct: str) -> str:
    for opt in ("A", "B", "C", "D"):
        if opt != correct:
            return opt
    return "A"


def test_adaptive_difficulty_progression_and_demotion(temp_db: Path) -> None:
    ok, _, uid = register_student("adapt_user", "adapt@example.edu", "Pass1234", "Adapt User", db_path=temp_db)
    assert ok and uid is not None

    topics = {t["name"]: t for t in get_all_topics(db_path=temp_db)}
    algebra = topics["Algebra"]

    # 1. Fail Algebra beginner quiz (0/3) -> stays beginner & recommends prerequisite Arithmetic
    beg_qs = get_questions_by_topic(algebra["id"], difficulty="beginner", db_path=temp_db)[:3]
    wrong_answers = [
        {"question": q, "selected_option": _wrong_option(q["correct_option"]), "response_time_sec": 15.0}
        for q in beg_qs
    ]
    res_fail = process_quiz_submission(uid, algebra["id"], "adaptive", wrong_answers, 45.0, db_path=temp_db)
    assert res_fail["score_pct"] == 0.0
    assert res_fail["next_difficulty"] == "beginner"

    # Check prerequisite recommendation generated for Arithmetic & Linear Equations
    recs = get_recommendations_for_user(uid, db_path=temp_db)
    rec_types = [r["recommendation_type"] for r in recs]
    assert "prerequisite" in rec_types
    prereq_recs = [r for r in recs if r["recommendation_type"] == "prerequisite"]
    assert "Arithmetic & Linear Equations" in prereq_recs[0]["title"]

    # 2. Score 100% on Algebra beginner -> promotes to intermediate
    good_answers = [
        {"question": q, "selected_option": q["correct_option"], "response_time_sec": 12.0}
        for q in beg_qs
    ]
    res_pass = process_quiz_submission(uid, algebra["id"], "adaptive", good_answers, 36.0, db_path=temp_db)
    assert res_pass["score_pct"] == 100.0
    assert res_pass["next_difficulty"] == "intermediate"

    # 3. Score 100% on Algebra intermediate -> promotes to advanced
    int_qs = get_questions_by_topic(algebra["id"], difficulty="intermediate", db_path=temp_db)[:3]
    int_answers = [
        {"question": q, "selected_option": q["correct_option"], "response_time_sec": 14.0}
        for q in int_qs
    ]
    res_adv = process_quiz_submission(uid, algebra["id"], "adaptive", int_answers, 42.0, db_path=temp_db)
    assert res_adv["next_difficulty"] == "advanced"

    # 4. Score 0% on Algebra advanced -> demotes back to intermediate
    adv_qs = get_questions_by_topic(algebra["id"], difficulty="advanced", db_path=temp_db)[:3]
    adv_fail = [
        {"question": q, "selected_option": _wrong_option(q["correct_option"]), "response_time_sec": 20.0}
        for q in adv_qs
    ]
    res_demote = process_quiz_submission(uid, algebra["id"], "adaptive", adv_fail, 60.0, db_path=temp_db)
    assert res_demote["next_difficulty"] == "intermediate"

    # Verify DB persistence
    attempts = get_quiz_attempts_for_user(uid, db_path=temp_db)
    assert len(attempts) == 4
    prog = get_topic_progress(uid, algebra["id"], db_path=temp_db)
    assert prog["attempts_count"] == 4
    assert prog["current_difficulty"] == "intermediate"


def test_mid_quiz_adaptive_question_selection(temp_db: Path) -> None:
    topics = get_all_topics(db_path=temp_db)
    topic_id = topics[0]["id"]

    # After 2 consecutive correct answers at beginner, next question should be intermediate
    q_next, chosen_diff = select_next_adaptive_question(
        topic_id=topic_id,
        current_difficulty="beginner",
        asked_question_ids=[],
        recent_correct_streak=2,
        recent_wrong_streak=0,
        db_path=temp_db,
        seed=42,
    )
    assert q_next is not None
    assert chosen_diff == "intermediate"
    assert q_next["difficulty"] == "intermediate"
