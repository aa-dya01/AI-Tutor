"""Adaptive Quiz & Difficulty Adjustment Engine for AI Tutor."""

import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import config
from database.db import (
    add_student_response,
    create_quiz_attempt,
    get_questions_by_topic,
    get_topic_by_id,
    get_topic_progress,
    upsert_learning_progress,
)
from ml_models.knowledge_tracing import BayesianKnowledgeTracer, BKTParams
from ml_models.performance_prediction import get_predictor

DIFF_ORDER = list(config.DIFFICULTY_LEVELS)  # ["beginner", "intermediate", "advanced"]


def step_difficulty(current_difficulty: str, delta: int) -> str:
    """Move difficulty up (+1) or down (-1) within ['beginner', 'intermediate', 'advanced']."""
    idx = DIFF_ORDER.index(current_difficulty) if current_difficulty in DIFF_ORDER else 0
    new_idx = max(0, min(len(DIFF_ORDER) - 1, idx + delta))
    return DIFF_ORDER[new_idx]


def compute_next_quiz_difficulty(
    current_difficulty: str,
    last_score_pct: float,
    mastery_prob: float,
    consecutive_high: int,
    consecutive_low: int,
) -> Tuple[str, str]:
    """Determine the adaptive difficulty for the next quiz based on actual performance.

    Returns (next_difficulty, human_readable_reason).
    """
    if last_score_pct >= config.PROMOTE_SCORE_THRESHOLD and (
        consecutive_high >= 1 or mastery_prob >= 0.75
    ):
        promoted = step_difficulty(current_difficulty, +1)
        if promoted != current_difficulty:
            return (
                promoted,
                f"Promoted from {current_difficulty} to {promoted} due to strong score ({last_score_pct:.0f}%) and BKT mastery ({mastery_prob:.0%}).",
            )
        return (
            current_difficulty,
            f"Maintained at {current_difficulty} (highest tier) after strong score ({last_score_pct:.0f}%).",
        )

    if last_score_pct < config.DEMOTE_SCORE_THRESHOLD or consecutive_low >= 2 or mastery_prob < 0.35:
        demoted = step_difficulty(current_difficulty, -1)
        if demoted != current_difficulty:
            return (
                demoted,
                f"Adjusted from {current_difficulty} to {demoted} to reinforce fundamentals after {last_score_pct:.0f}% score (BKT mastery {mastery_prob:.0%}).",
            )
        return (
            current_difficulty,
            f"Focused at {current_difficulty} foundational level to build confidence (BKT mastery {mastery_prob:.0%}).",
        )

    return (
        current_difficulty,
        f"Maintained at {current_difficulty} — steady progress ({last_score_pct:.0f}% score, BKT mastery {mastery_prob:.0%}).",
    )


def select_next_adaptive_question(
    topic_id: int,
    current_difficulty: str,
    asked_question_ids: List[int],
    recent_correct_streak: int,
    recent_wrong_streak: int,
    db_path: Optional[Path] = None,
    seed: Optional[int] = None,
) -> Tuple[Optional[Dict[str, Any]], str]:
    """Select the next unseen question and dynamically adapt mid-quiz difficulty.

    - 2 consecutive correct answers mid-quiz step difficulty up +1.
    - 2 consecutive wrong answers (or 1 wrong at advanced) step difficulty down -1.
    - Falls back to nearest available difficulty if all questions in target tier were used.
    """
    target_diff = current_difficulty
    if recent_correct_streak >= 2:
        target_diff = step_difficulty(current_difficulty, +1)
    elif recent_wrong_streak >= 2 or (recent_wrong_streak >= 1 and current_difficulty == "advanced"):
        target_diff = step_difficulty(current_difficulty, -1)

    rng = random.Random(seed)
    # Preference order: target_diff first, then nearest difficulties
    if target_diff == "beginner":
        search_order = ["beginner", "intermediate", "advanced"]
    elif target_diff == "intermediate":
        search_order = ["intermediate", "beginner", "advanced"]
    else:
        search_order = ["advanced", "intermediate", "beginner"]

    for diff in search_order:
        candidates = get_questions_by_topic(
            topic_id=topic_id,
            difficulty=diff,
            exclude_ids=asked_question_ids,
            db_path=db_path,
        )
        if candidates:
            chosen = rng.choice(candidates)
            return chosen, diff

    return None, target_diff


def process_quiz_submission(
    user_id: int,
    topic_id: int,
    quiz_mode: str,
    answers: List[Dict[str, Any]],
    total_time_sec: float,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Score a completed quiz, run BKT updates, persist to SQLite, and adapt difficulty.

    Each item in `answers` must contain:
      - question: dict (from questions table)
      - selected_option: 'A' | 'B' | 'C' | 'D'
      - response_time_sec: float (optional)
    """
    if not answers:
        raise ValueError("Cannot submit an empty quiz.")

    topic = get_topic_by_id(topic_id, db_path=db_path)
    if not topic:
        raise ValueError(f"Topic {topic_id} not found.")

    progress = get_topic_progress(user_id, topic_id, db_path=db_path)
    prior_mastery = float(progress["mastery_probability"]) if progress else float(topic["bkt_p_init"])
    prev_difficulty = progress["current_difficulty"] if progress else "beginner"

    # Capture pre-attempt ML prediction for Predicted vs Actual tracking
    predictor = get_predictor()
    pre_pred = predictor.predict_for_student(user_id, db_path=db_path)
    predicted_before = pre_pred.get("predicted_score")

    bkt = BayesianKnowledgeTracer(
        BKTParams(
            p_init=float(topic["bkt_p_init"]),
            p_transit=float(topic["bkt_p_transit"]),
            p_guess=float(topic["bkt_p_guess"]),
            p_slip=float(topic["bkt_p_slip"]),
        )
    )

    total_questions = len(answers)
    correct_count = 0
    detailed_review: List[Dict[str, Any]] = []
    running_mastery = prior_mastery

    for item in answers:
        q = item["question"]
        selected = str(item["selected_option"]).upper().strip()
        is_correct = selected == str(q["correct_option"]).upper().strip()
        if is_correct:
            correct_count += 1

        mastery_before = running_mastery
        mastery_after = bkt.update(mastery_before, is_correct=is_correct)
        running_mastery = mastery_after

        detailed_review.append(
            {
                "question_id": q["id"],
                "question_text": q["question_text"],
                "difficulty": q["difficulty"],
                "selected_option": selected,
                "correct_option": q["correct_option"],
                "options": {
                    "A": q["option_a"],
                    "B": q["option_b"],
                    "C": q["option_c"],
                    "D": q["option_d"],
                },
                "is_correct": is_correct,
                "explanation": q["explanation"],
                "response_time_sec": float(item.get("response_time_sec", total_time_sec / total_questions)),
                "bkt_mastery_before": mastery_before,
                "bkt_mastery_after": mastery_after,
            }
        )

    score_pct = (correct_count / total_questions) * 100.0

    attempt_id = create_quiz_attempt(
        user_id=user_id,
        subject_id=int(topic["subject_id"]),
        topic_id=topic_id,
        difficulty=quiz_mode,
        total_questions=total_questions,
        correct_answers=correct_count,
        score_pct=score_pct,
        time_taken_sec=total_time_sec,
        predicted_score_before=predicted_before,
        db_path=db_path,
    )

    for rev in detailed_review:
        add_student_response(
            attempt_id=attempt_id,
            user_id=user_id,
            question_id=int(rev["question_id"]),
            topic_id=topic_id,
            selected_option=rev["selected_option"],
            is_correct=rev["is_correct"],
            response_time_sec=rev["response_time_sec"],
            difficulty_at_attempt=rev["difficulty"],
            bkt_mastery_before=rev["bkt_mastery_before"],
            bkt_mastery_after=rev["bkt_mastery_after"],
            db_path=db_path,
        )

    # Update aggregate learning_progress
    prev_attempts = int(progress["attempts_count"]) if progress else 0
    prev_correct_q = int(progress["correct_count"]) if progress else 0
    prev_total_q = int(progress["total_questions_answered"]) if progress else 0
    prev_avg = float(progress["avg_score"]) if progress else 0.0
    prev_consec_high = int(progress["consecutive_high_scores"]) if progress else 0
    prev_consec_low = int(progress["consecutive_low_scores"]) if progress else 0

    new_attempts = prev_attempts + 1
    new_avg = ((prev_avg * prev_attempts) + score_pct) / new_attempts
    new_consec_high = (prev_consec_high + 1) if score_pct >= config.PROMOTE_SCORE_THRESHOLD else 0
    new_consec_low = (prev_consec_low + 1) if score_pct < config.DEMOTE_SCORE_THRESHOLD else 0

    next_difficulty, adaptation_reason = compute_next_quiz_difficulty(
        current_difficulty=prev_difficulty,
        last_score_pct=score_pct,
        mastery_prob=running_mastery,
        consecutive_high=new_consec_high,
        consecutive_low=new_consec_low,
    )

    is_mastered = bkt.is_mastered(running_mastery)

    upsert_learning_progress(
        user_id=user_id,
        topic_id=topic_id,
        mastery_probability=running_mastery,
        current_difficulty=next_difficulty,
        attempts_count=new_attempts,
        correct_count=prev_correct_q + correct_count,
        total_questions_answered=prev_total_q + total_questions,
        avg_score=new_avg,
        last_score=score_pct,
        consecutive_high_scores=new_consec_high,
        consecutive_low_scores=new_consec_low,
        is_mastered=is_mastered,
        db_path=db_path,
    )

    # Refresh personalized recommendations from updated DB state
    from modules.recommendations import generate_and_save_recommendations

    generate_and_save_recommendations(user_id, db_path=db_path)

    return {
        "attempt_id": attempt_id,
        "topic_id": topic_id,
        "topic_name": topic["name"],
        "subject_name": topic["subject_name"],
        "total_questions": total_questions,
        "correct_answers": correct_count,
        "score_pct": round(score_pct, 2),
        "bkt_mastery_before": round(prior_mastery, 4),
        "bkt_mastery_after": round(running_mastery, 4),
        "is_mastered": is_mastered,
        "previous_difficulty": prev_difficulty,
        "next_difficulty": next_difficulty,
        "adaptation_reason": adaptation_reason,
        "predicted_score_before": predicted_before,
        "detailed_review": detailed_review,
    }
