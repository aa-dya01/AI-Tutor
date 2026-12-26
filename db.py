"""SQLite database management and data access layer for AI Tutor."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import config


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys enabled and Row factory."""
    target = Path(db_path or config.DB_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Optional[Path] = None):
    """Context manager for safe SQLite transactions."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_column_migrations(conn: sqlite3.Connection) -> None:
    """Safely add new columns to existing SQLite tables if upgrading an older DB."""
    migrations = [
        ("users", "role", "TEXT NOT NULL DEFAULT 'student'"),
        ("student_profiles", "daily_goal_minutes", "INTEGER NOT NULL DEFAULT 60"),
        ("subjects", "category", "TEXT NOT NULL DEFAULT 'Computer Science'"),
        ("subjects", "estimated_hours", "INTEGER NOT NULL DEFAULT 15"),
        ("subjects", "tags", "TEXT NOT NULL DEFAULT ''"),
    ]
    for table, col, definition in migrations:
        cols = {
            r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()
        }
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")


def init_db(db_path: Optional[Path] = None, seed: bool = True) -> None:
    """Initialize SQLite schema and optionally seed curriculum data."""
    schema_sql = config.SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session(db_path) as conn:
        conn.executescript(schema_sql)
        _ensure_column_migrations(conn)

    if seed:
        from database.seed_data import seed_curriculum_data

        seed_curriculum_data(db_path=db_path)


# ---------------------------------------------------------------------------
# Users & Sessions
# ---------------------------------------------------------------------------

def create_user(
    username: str,
    email: str,
    password_hash: str,
    full_name: str,
    role: str = "student",
    db_path: Optional[Path] = None,
) -> int:
    """Insert a new user and create their default student profile."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username.strip(), email.strip().lower(), password_hash, full_name.strip(), role),
        )
        user_id = int(cursor.lastrowid)
        conn.execute(
            """
            INSERT INTO student_profiles (user_id)
            VALUES (?)
            """,
            (user_id,),
        )
    ensure_user_learning_progress(user_id, db_path=db_path)
    ensure_starter_enrollments(user_id, db_path=db_path)
    return user_id


def get_user_by_username(username: str, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?)",
            (username.strip(),),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_email(email: str, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
            (email.strip(),),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def update_last_login(user_id: int, db_path: Optional[Path] = None) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with db_session(db_path) as conn:
        conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now, user_id))


def create_session(
    user_id: int, token: str, expires_at: str, db_path: Optional[Path] = None
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO user_sessions (token, user_id, expires_at)
            VALUES (?, ?, ?)
            """,
            (token, user_id, expires_at),
        )


def get_user_by_session_token(
    token: str, db_path: Optional[Path] = None
) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT u.*
            FROM user_sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token, now),
        ).fetchone()
        return dict(row) if row else None


def delete_session(token: str, db_path: Optional[Path] = None) -> None:
    if not token:
        return
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM user_sessions WHERE token = ?", (token,))


# ---------------------------------------------------------------------------
# Student Profiles
# ---------------------------------------------------------------------------

def get_student_profile(user_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None


def update_student_profile(
    user_id: int,
    grade_level: str,
    learning_style: str,
    target_score: float,
    study_hours_per_week: float,
    preferred_difficulty: str,
    theme_preference: str,
    bio: str,
    daily_goal_minutes: int = 60,
    db_path: Optional[Path] = None,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE student_profiles
            SET grade_level = ?,
                learning_style = ?,
                target_score = ?,
                study_hours_per_week = ?,
                daily_goal_minutes = ?,
                preferred_difficulty = ?,
                theme_preference = ?,
                bio = ?,
                updated_at = ?
            WHERE user_id = ?
            """,
            (
                grade_level,
                learning_style,
                float(target_score),
                float(study_hours_per_week),
                int(daily_goal_minutes),
                preferred_difficulty,
                theme_preference,
                bio.strip(),
                now,
                user_id,
            ),
        )


def update_user_theme(user_id: int, theme: str, db_path: Optional[Path] = None) -> None:
    if theme not in ("light", "dark"):
        return
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE student_profiles SET theme_preference = ? WHERE user_id = ?",
            (theme, user_id),
        )


# ---------------------------------------------------------------------------
# Curriculum: Subjects, Topics, Questions
# ---------------------------------------------------------------------------

def get_all_subjects(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute("SELECT * FROM subjects ORDER BY id").fetchall()
        return [dict(r) for r in rows]


def get_topics_by_subject(
    subject_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT t.*, p.name AS prerequisite_name
            FROM topics t
            LEFT JOIN topics p ON t.prerequisite_topic_id = p.id
            WHERE t.subject_id = ?
            ORDER BY t.order_index, t.id
            """,
            (subject_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_topics(db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT t.*, s.name AS subject_name, s.code AS subject_code, p.name AS prerequisite_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.id
            LEFT JOIN topics p ON t.prerequisite_topic_id = p.id
            ORDER BY s.id, t.order_index, t.id
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_topic_by_id(topic_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT t.*, s.name AS subject_name, p.name AS prerequisite_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.id
            LEFT JOIN topics p ON t.prerequisite_topic_id = p.id
            WHERE t.id = ?
            """,
            (topic_id,),
        ).fetchone()
        return dict(row) if row else None


def get_questions_by_topic(
    topic_id: int,
    difficulty: Optional[str] = None,
    exclude_ids: Optional[Iterable[int]] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    query = "SELECT * FROM questions WHERE topic_id = ?"
    params: List[Any] = [topic_id]
    if difficulty and difficulty in config.DIFFICULTY_LEVELS:
        query += " AND difficulty = ?"
        params.append(difficulty)
    exclude_list = list(exclude_ids or [])
    if exclude_list:
        placeholders = ",".join("?" for _ in exclude_list)
        query += f" AND id NOT IN ({placeholders})"
        params.extend(exclude_list)
    query += " ORDER BY id"

    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Quiz Attempts & Responses
# ---------------------------------------------------------------------------

def create_quiz_attempt(
    user_id: int,
    subject_id: int,
    topic_id: int,
    difficulty: str,
    total_questions: int,
    correct_answers: int,
    score_pct: float,
    time_taken_sec: float,
    predicted_score_before: Optional[float] = None,
    db_path: Optional[Path] = None,
) -> int:
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO quiz_attempts (
                user_id, subject_id, topic_id, difficulty,
                total_questions, correct_answers, score_pct,
                time_taken_sec, predicted_score_before
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                subject_id,
                topic_id,
                difficulty,
                total_questions,
                correct_answers,
                round(float(score_pct), 2),
                round(float(time_taken_sec), 2),
                round(float(predicted_score_before), 2)
                if predicted_score_before is not None
                else None,
            ),
        )
        return int(cursor.lastrowid)


def add_student_response(
    attempt_id: int,
    user_id: int,
    question_id: int,
    topic_id: int,
    selected_option: str,
    is_correct: bool,
    response_time_sec: float,
    difficulty_at_attempt: str,
    bkt_mastery_before: float,
    bkt_mastery_after: float,
    db_path: Optional[Path] = None,
) -> int:
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO student_responses (
                attempt_id, user_id, question_id, topic_id,
                selected_option, is_correct, response_time_sec,
                difficulty_at_attempt, bkt_mastery_before, bkt_mastery_after
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                attempt_id,
                user_id,
                question_id,
                topic_id,
                selected_option,
                1 if is_correct else 0,
                round(float(response_time_sec), 2),
                difficulty_at_attempt,
                round(float(bkt_mastery_before), 4),
                round(float(bkt_mastery_after), 4),
            ),
        )
        return int(cursor.lastrowid)


def get_quiz_attempts_for_user(
    user_id: int, limit: Optional[int] = None, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    query = """
        SELECT qa.*, s.name AS subject_name, t.name AS topic_name
        FROM quiz_attempts qa
        JOIN subjects s ON qa.subject_id = s.id
        JOIN topics t ON qa.topic_id = t.id
        WHERE qa.user_id = ?
        ORDER BY qa.attempted_at DESC, qa.id DESC
    """
    params: List[Any] = [user_id]
    if limit:
        query += " LIMIT ?"
        params.append(int(limit))
    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_all_responses_for_user(
    user_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sr.*, t.name AS topic_name, s.name AS subject_name, q.question_text
            FROM student_responses sr
            JOIN topics t ON sr.topic_id = t.id
            JOIN subjects s ON t.subject_id = s.id
            JOIN questions q ON sr.question_id = q.id
            WHERE sr.user_id = ?
            ORDER BY sr.responded_at ASC, sr.id ASC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Learning Progress
# ---------------------------------------------------------------------------

def ensure_user_learning_progress(
    user_id: int, db_path: Optional[Path] = None
) -> None:
    """Create initial learning_progress rows for all topics if missing."""
    with db_session(db_path) as conn:
        topics = conn.execute("SELECT id, bkt_p_init FROM topics").fetchall()
        for t in topics:
            conn.execute(
                """
                INSERT OR IGNORE INTO learning_progress (
                    user_id, topic_id, mastery_probability, current_difficulty
                )
                VALUES (?, ?, ?, 'beginner')
                """,
                (user_id, t["id"], t["bkt_p_init"]),
            )


def get_learning_progress_for_user(
    user_id: int, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    ensure_user_learning_progress(user_id, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT lp.*,
                   t.name AS topic_name,
                   t.subject_id,
                   t.prerequisite_topic_id,
                   t.order_index,
                   t.bkt_p_init,
                   t.bkt_p_transit,
                   t.bkt_p_guess,
                   t.bkt_p_slip,
                   s.name AS subject_name,
                   p.name AS prerequisite_name
            FROM learning_progress lp
            JOIN topics t ON lp.topic_id = t.id
            JOIN subjects s ON t.subject_id = s.id
            LEFT JOIN topics p ON t.prerequisite_topic_id = p.id
            WHERE lp.user_id = ?
            ORDER BY s.id, t.order_index, t.id
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_topic_progress(
    user_id: int, topic_id: int, db_path: Optional[Path] = None
) -> Optional[Dict[str, Any]]:
    ensure_user_learning_progress(user_id, db_path=db_path)
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT lp.*,
                   t.name AS topic_name,
                   t.subject_id,
                   t.prerequisite_topic_id,
                   t.bkt_p_init,
                   t.bkt_p_transit,
                   t.bkt_p_guess,
                   t.bkt_p_slip,
                   s.name AS subject_name
            FROM learning_progress lp
            JOIN topics t ON lp.topic_id = t.id
            JOIN subjects s ON t.subject_id = s.id
            WHERE lp.user_id = ? AND lp.topic_id = ?
            """,
            (user_id, topic_id),
        ).fetchone()
        return dict(row) if row else None


def upsert_learning_progress(
    user_id: int,
    topic_id: int,
    mastery_probability: float,
    current_difficulty: str,
    attempts_count: int,
    correct_count: int,
    total_questions_answered: int,
    avg_score: float,
    last_score: float,
    consecutive_high_scores: int,
    consecutive_low_scores: int,
    is_mastered: bool,
    db_path: Optional[Path] = None,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO learning_progress (
                user_id, topic_id, mastery_probability, current_difficulty,
                attempts_count, correct_count, total_questions_answered,
                avg_score, last_score, consecutive_high_scores,
                consecutive_low_scores, is_mastered, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, topic_id) DO UPDATE SET
                mastery_probability = excluded.mastery_probability,
                current_difficulty = excluded.current_difficulty,
                attempts_count = excluded.attempts_count,
                correct_count = excluded.correct_count,
                total_questions_answered = excluded.total_questions_answered,
                avg_score = excluded.avg_score,
                last_score = excluded.last_score,
                consecutive_high_scores = excluded.consecutive_high_scores,
                consecutive_low_scores = excluded.consecutive_low_scores,
                is_mastered = excluded.is_mastered,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                topic_id,
                round(float(mastery_probability), 4),
                current_difficulty,
                int(attempts_count),
                int(correct_count),
                int(total_questions_answered),
                round(float(avg_score), 2),
                round(float(last_score), 2),
                int(consecutive_high_scores),
                int(consecutive_low_scores),
                1 if is_mastered else 0,
                now,
            ),
        )


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------

def replace_user_recommendations(
    user_id: int, recs: List[Dict[str, Any]], db_path: Optional[Path] = None
) -> None:
    """Replace active (uncompleted) recommendations for a student."""
    with db_session(db_path) as conn:
        conn.execute(
            "DELETE FROM recommendations WHERE user_id = ? AND is_completed = 0",
            (user_id,),
        )
        for rec in recs:
            conn.execute(
                """
                INSERT INTO recommendations (
                    user_id, topic_id, recommendation_type, priority,
                    recommended_difficulty, title, reason, action_plan, is_completed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    user_id,
                    rec["topic_id"],
                    rec["recommendation_type"],
                    int(rec["priority"]),
                    rec["recommended_difficulty"],
                    rec["title"],
                    rec["reason"],
                    rec["action_plan"],
                ),
            )


def get_recommendations_for_user(
    user_id: int, include_completed: bool = False, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    query = """
        SELECT r.*, t.name AS topic_name, t.subject_id, s.name AS subject_name
        FROM recommendations r
        JOIN topics t ON r.topic_id = t.id
        JOIN subjects s ON t.subject_id = s.id
        WHERE r.user_id = ?
    """
    if not include_completed:
        query += " AND r.is_completed = 0"
    query += " ORDER BY r.is_completed ASC, r.priority ASC, r.created_at DESC"

    with db_session(db_path) as conn:
        rows = conn.execute(query, (user_id,)).fetchall()
        return [dict(r) for r in rows]


def mark_recommendation_completed(
    rec_id: int, user_id: int, completed: bool = True, db_path: Optional[Path] = None
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE recommendations SET is_completed = ? WHERE id = ? AND user_id = ?",
            (1 if completed else 0, rec_id, user_id),
        )


# ---------------------------------------------------------------------------
# Learning Resources
# ---------------------------------------------------------------------------

def get_resources_by_topic(
    topic_id: int,
    difficulty: Optional[str] = None,
    resource_type: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    query = """
        SELECT lr.*, t.name AS topic_name, s.name AS subject_name
        FROM learning_resources lr
        JOIN topics t ON lr.topic_id = t.id
        JOIN subjects s ON t.subject_id = s.id
        WHERE lr.topic_id = ?
    """
    params: List[Any] = [topic_id]
    if difficulty:
        query += " AND lr.difficulty = ?"
        params.append(difficulty)
    if resource_type:
        query += " AND lr.resource_type = ?"
        params.append(resource_type)
    query += " ORDER BY lr.difficulty, lr.id"
    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_all_resources(
    subject_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    difficulty: Optional[str] = None,
    resource_type: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    query = """
        SELECT lr.*, t.name AS topic_name, t.subject_id, s.name AS subject_name
        FROM learning_resources lr
        JOIN topics t ON lr.topic_id = t.id
        JOIN subjects s ON t.subject_id = s.id
        WHERE 1=1
    """
    params: List[Any] = []
    if subject_id:
        query += " AND t.subject_id = ?"
        params.append(int(subject_id))
    if topic_id:
        query += " AND lr.topic_id = ?"
        params.append(int(topic_id))
    if difficulty and difficulty != "all":
        query += " AND lr.difficulty = ?"
        params.append(difficulty)
    if resource_type and resource_type != "all":
        query += " AND lr.resource_type = ?"
        params.append(resource_type)
    query += " ORDER BY s.id, t.order_index, lr.difficulty, lr.id"

    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Course Enrollments, Study Logs, Streaks & Goals
# ---------------------------------------------------------------------------

def ensure_starter_enrollments(user_id: int, db_path: Optional[Path] = None) -> None:
    """Enroll new students in the first two foundational subjects if they have none."""
    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT COUNT(*) AS cnt FROM course_enrollments WHERE user_id = ?",
            (user_id,),
        ).fetchone()["cnt"]
        if existing == 0:
            starter_subjects = conn.execute(
                "SELECT id FROM subjects ORDER BY id LIMIT 2"
            ).fetchall()
            for subj in starter_subjects:
                conn.execute(
                    "INSERT OR IGNORE INTO course_enrollments (user_id, subject_id) VALUES (?, ?)",
                    (user_id, subj["id"]),
                )


def get_enrolled_subject_ids(user_id: int, db_path: Optional[Path] = None) -> List[int]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT subject_id FROM course_enrollments WHERE user_id = ? ORDER BY enrolled_at",
            (user_id,),
        ).fetchall()
        return [int(r["subject_id"]) for r in rows]


def enroll_in_course(user_id: int, subject_id: int, db_path: Optional[Path] = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO course_enrollments (user_id, subject_id) VALUES (?, ?)",
            (user_id, int(subject_id)),
        )


def unenroll_course(user_id: int, subject_id: int, db_path: Optional[Path] = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "DELETE FROM course_enrollments WHERE user_id = ? AND subject_id = ?",
            (user_id, int(subject_id)),
        )


def log_study_session(
    user_id: int,
    minutes_spent: int,
    subject_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    activity_type: str = "Study Session",
    notes: str = "",
    db_path: Optional[Path] = None,
) -> int:
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_logs (user_id, subject_id, topic_id, minutes_spent, activity_type, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, subject_id, topic_id, int(minutes_spent), activity_type, notes.strip()),
        )
        return int(cursor.lastrowid)


def get_study_logs_for_user(
    user_id: int, limit: int = 20, db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sl.*, s.name AS subject_name, t.name AS topic_name
            FROM study_logs sl
            LEFT JOIN subjects s ON sl.subject_id = s.id
            LEFT JOIN topics t ON sl.topic_id = t.id
            WHERE sl.user_id = ?
            ORDER BY sl.logged_at DESC, sl.id DESC
            LIMIT ?
            """,
            (user_id, int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]


def get_today_study_minutes(user_id: int, db_path: Optional[Path] = None) -> int:
    """Compute today's total learning minutes from study_logs and quiz_attempts."""
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with db_session(db_path) as conn:
        log_mins = conn.execute(
            """
            SELECT COALESCE(SUM(minutes_spent), 0) AS mins
            FROM study_logs
            WHERE user_id = ? AND DATE(logged_at) = ?
            """,
            (user_id, today_str),
        ).fetchone()["mins"]
        quiz_secs = conn.execute(
            """
            SELECT COALESCE(SUM(time_taken_sec), 0) AS secs
            FROM quiz_attempts
            WHERE user_id = ? AND DATE(attempted_at) = ?
            """,
            (user_id, today_str),
        ).fetchone()["secs"]
    return int(log_mins) + int(round(float(quiz_secs) / 60.0))


def get_learning_streak(user_id: int, db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Compute current consecutive day streak and last 7 days activity flags."""
    with db_session(db_path) as conn:
        quiz_dates = conn.execute(
            "SELECT DISTINCT DATE(attempted_at) AS d FROM quiz_attempts WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        study_dates = conn.execute(
            "SELECT DISTINCT DATE(logged_at) AS d FROM study_logs WHERE user_id = ?",
            (user_id,),
        ).fetchall()

    active_days = {r["d"] for r in quiz_dates if r["d"]} | {
        r["d"] for r in study_dates if r["d"]
    }
    today = datetime.now(timezone.utc).date()

    # Consecutive streak ending today (or yesterday if today hasn't started yet)
    streak = 0
    cursor_day = today if today.isoformat() in active_days else (today - timedelta(days=1))
    while cursor_day.isoformat() in active_days:
        streak += 1
        cursor_day -= timedelta(days=1)

    last_7 = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        last_7.append(
            {
                "date": d.isoformat(),
                "label": d.strftime("%a")[0],
                "day_num": 7 - offset,
                "active": d.isoformat() in active_days,
            }
        )

    return {
        "streak_days": streak,
        "total_active_days": len(active_days),
        "last_7_days": last_7,
    }


def create_student_goal(
    user_id: int,
    title: str,
    category: str,
    target_value: float,
    unit: str,
    db_path: Optional[Path] = None,
) -> int:
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO student_goals (user_id, title, category, target_value, current_value, unit)
            VALUES (?, ?, ?, ?, 0.0, ?)
            """,
            (user_id, title.strip(), category, float(target_value), unit.strip()),
        )
        return int(cursor.lastrowid)


def get_student_goals(user_id: int, db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM student_goals
            WHERE user_id = ?
            ORDER BY is_completed ASC, created_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def update_goal_progress(
    goal_id: int, user_id: int, current_value: float, db_path: Optional[Path] = None
) -> None:
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT target_value FROM student_goals WHERE id = ? AND user_id = ?",
            (goal_id, user_id),
        ).fetchone()
        if not row:
            return
        completed = 1 if float(current_value) >= float(row["target_value"]) else 0
        conn.execute(
            """
            UPDATE student_goals
            SET current_value = ?, is_completed = ?
            WHERE id = ? AND user_id = ?
            """,
            (float(current_value), completed, goal_id, user_id),
        )


def toggle_goal_completed(
    goal_id: int, user_id: int, completed: bool, db_path: Optional[Path] = None
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE student_goals SET is_completed = ? WHERE id = ? AND user_id = ?",
            (1 if completed else 0, goal_id, user_id),
        )


def delete_student_goal(goal_id: int, user_id: int, db_path: Optional[Path] = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "DELETE FROM student_goals WHERE id = ? AND user_id = ?",
            (goal_id, user_id),
        )
