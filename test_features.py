"""Tests for Course Enrollments, Study Logs, Streaks, Goals, and AI Tutor Assistant."""

from pathlib import Path

from database.db import (
    create_student_goal,
    delete_student_goal,
    enroll_in_course,
    get_all_subjects,
    get_enrolled_subject_ids,
    get_learning_streak,
    get_student_goals,
    get_today_study_minutes,
    log_study_session,
    update_goal_progress,
)
from modules.authentication import authenticate_student, register_student
from modules.tutor_chat import generate_tutor_response


def test_courses_goals_streaks_and_tutor_assistant(temp_db: Path, monkeypatch) -> None:
    import config
    monkeypatch.setattr(config, "DB_PATH", temp_db)
    ok, _, uid = register_student(
        "feat_student", "feat@example.edu", "Pass1234", "Feature Student", db_path=temp_db
    )
    assert ok and uid is not None
    _, _, user, _ = authenticate_student("feat_student", "Pass1234", db_path=temp_db)
    assert user is not None

    # Starter enrollments should have 2 subjects
    subjects = get_all_subjects(db_path=temp_db)
    enrolled = get_enrolled_subject_ids(uid, db_path=temp_db)
    assert len(enrolled) == 2

    # Enroll in 3rd subject
    enroll_in_course(uid, subjects[2]["id"], db_path=temp_db)
    assert len(get_enrolled_subject_ids(uid, db_path=temp_db)) == 3

    # Log study session -> updates today's study minutes and streak
    log_study_session(
        user_id=uid,
        minutes_spent=35,
        subject_id=subjects[0]["id"],
        activity_type="Study Notes",
        notes="Algebra practice",
        db_path=temp_db,
    )
    assert get_today_study_minutes(uid, db_path=temp_db) >= 35
    streak = get_learning_streak(uid, db_path=temp_db)
    assert streak["streak_days"] >= 1
    assert len(streak["last_7_days"]) == 7

    # Goals CRUD
    gid = create_student_goal(uid, "Master Algebra", "Mastery", 85.0, "%", db_path=temp_db)
    goals = get_student_goals(uid, db_path=temp_db)
    assert len(goals) == 1
    update_goal_progress(gid, uid, 85.0, db_path=temp_db)
    goals_after = get_student_goals(uid, db_path=temp_db)
    assert goals_after[0]["is_completed"] == 1
    delete_student_goal(gid, uid, db_path=temp_db)
    assert len(get_student_goals(uid, db_path=temp_db)) == 0

    # Local AI Tutor Assistant response generation
    reply_topic = generate_tutor_response(user, "Explain Algebra")
    assert "Algebra" in reply_topic
    reply_next = generate_tutor_response(user, "What should I study next?")
    assert "Recommended" in reply_next
