-- SQLite Database Schema for AI Tutor Adaptive Learning System
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'instructor', 'admin')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    grade_level TEXT NOT NULL DEFAULT 'Undergraduate (3rd-4th Year)',
    learning_style TEXT NOT NULL DEFAULT 'Balanced' CHECK (learning_style IN ('Visual', 'Practice-First', 'Reading/Notes', 'Balanced')),
    target_score REAL NOT NULL DEFAULT 85.0 CHECK (target_score >= 0 AND target_score <= 100),
    study_hours_per_week REAL NOT NULL DEFAULT 6.0 CHECK (study_hours_per_week >= 0 AND study_hours_per_week <= 80),
    daily_goal_minutes INTEGER NOT NULL DEFAULT 60 CHECK (daily_goal_minutes >= 10 AND daily_goal_minutes <= 600),
    preferred_difficulty TEXT NOT NULL DEFAULT 'beginner' CHECK (preferred_difficulty IN ('beginner', 'intermediate', 'advanced')),
    theme_preference TEXT NOT NULL DEFAULT 'dark' CHECK (theme_preference IN ('light', 'dark')),
    bio TEXT DEFAULT '',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    icon TEXT NOT NULL DEFAULT 'Book',
    category TEXT NOT NULL DEFAULT 'Computer Science',
    estimated_hours INTEGER NOT NULL DEFAULT 15,
    tags TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS course_enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    enrolled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, subject_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject_id INTEGER,
    topic_id INTEGER,
    minutes_spent INTEGER NOT NULL CHECK (minutes_spent > 0),
    activity_type TEXT NOT NULL DEFAULT 'Study Session',
    notes TEXT DEFAULT '',
    logged_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE SET NULL,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS student_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Mastery',
    target_value REAL NOT NULL DEFAULT 100.0,
    current_value REAL NOT NULL DEFAULT 0.0,
    unit TEXT NOT NULL DEFAULT '%',
    is_completed INTEGER NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    prerequisite_topic_id INTEGER,
    order_index INTEGER NOT NULL DEFAULT 1,
    bkt_p_init REAL NOT NULL DEFAULT 0.25 CHECK (bkt_p_init >= 0 AND bkt_p_init <= 1),
    bkt_p_transit REAL NOT NULL DEFAULT 0.20 CHECK (bkt_p_transit >= 0 AND bkt_p_transit <= 1),
    bkt_p_guess REAL NOT NULL DEFAULT 0.25 CHECK (bkt_p_guess >= 0 AND bkt_p_guess <= 1),
    bkt_p_slip REAL NOT NULL DEFAULT 0.10 CHECK (bkt_p_slip >= 0 AND bkt_p_slip <= 1),
    UNIQUE (subject_id, name),
    FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_topic_id) REFERENCES topics (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('beginner', 'intermediate', 'advanced')),
    question_text TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
    explanation TEXT NOT NULL,
    estimated_time_sec INTEGER NOT NULL DEFAULT 45 CHECK (estimated_time_sec > 0),
    UNIQUE (topic_id, question_text),
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('beginner', 'intermediate', 'advanced', 'adaptive')),
    total_questions INTEGER NOT NULL CHECK (total_questions > 0),
    correct_answers INTEGER NOT NULL CHECK (correct_answers >= 0),
    score_pct REAL NOT NULL CHECK (score_pct >= 0 AND score_pct <= 100),
    time_taken_sec REAL NOT NULL DEFAULT 0.0 CHECK (time_taken_sec >= 0),
    predicted_score_before REAL,
    attempted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS student_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    selected_option TEXT NOT NULL CHECK (selected_option IN ('A', 'B', 'C', 'D')),
    is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
    response_time_sec REAL NOT NULL DEFAULT 0.0 CHECK (response_time_sec >= 0),
    difficulty_at_attempt TEXT NOT NULL CHECK (difficulty_at_attempt IN ('beginner', 'intermediate', 'advanced')),
    bkt_mastery_before REAL NOT NULL CHECK (bkt_mastery_before >= 0 AND bkt_mastery_before <= 1),
    bkt_mastery_after REAL NOT NULL CHECK (bkt_mastery_after >= 0 AND bkt_mastery_after <= 1),
    responded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (attempt_id) REFERENCES quiz_attempts (id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    mastery_probability REAL NOT NULL DEFAULT 0.25 CHECK (mastery_probability >= 0 AND mastery_probability <= 1),
    current_difficulty TEXT NOT NULL DEFAULT 'beginner' CHECK (current_difficulty IN ('beginner', 'intermediate', 'advanced')),
    attempts_count INTEGER NOT NULL DEFAULT 0 CHECK (attempts_count >= 0),
    correct_count INTEGER NOT NULL DEFAULT 0 CHECK (correct_count >= 0),
    total_questions_answered INTEGER NOT NULL DEFAULT 0 CHECK (total_questions_answered >= 0),
    avg_score REAL NOT NULL DEFAULT 0.0 CHECK (avg_score >= 0 AND avg_score <= 100),
    last_score REAL NOT NULL DEFAULT 0.0 CHECK (last_score >= 0 AND last_score <= 100),
    consecutive_high_scores INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_high_scores >= 0),
    consecutive_low_scores INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_low_scores >= 0),
    is_mastered INTEGER NOT NULL DEFAULT 0 CHECK (is_mastered IN (0, 1)),
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, topic_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    recommendation_type TEXT NOT NULL CHECK (
        recommendation_type IN ('prerequisite', 'remedial_quiz', 'study_material', 'advance_challenge', 'revision_plan')
    ),
    priority INTEGER NOT NULL DEFAULT 1 CHECK (priority >= 1 AND priority <= 5),
    recommended_difficulty TEXT NOT NULL CHECK (recommended_difficulty IN ('beginner', 'intermediate', 'advanced')),
    title TEXT NOT NULL,
    reason TEXT NOT NULL,
    action_plan TEXT NOT NULL,
    is_completed INTEGER NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    resource_type TEXT NOT NULL CHECK (resource_type IN ('notes', 'article', 'video', 'practice')),
    difficulty TEXT NOT NULL CHECK (difficulty IN ('beginner', 'intermediate', 'advanced')),
    summary TEXT NOT NULL,
    content_markdown TEXT NOT NULL,
    url TEXT,
    source_name TEXT NOT NULL,
    estimated_minutes INTEGER NOT NULL DEFAULT 15 CHECK (estimated_minutes > 0),
    UNIQUE (topic_id, title),
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_topics_subject ON topics (subject_id);
CREATE INDEX IF NOT EXISTS idx_questions_topic_diff ON questions (topic_id, difficulty);
CREATE INDEX IF NOT EXISTS idx_attempts_user_time ON quiz_attempts (user_id, attempted_at DESC);
CREATE INDEX IF NOT EXISTS idx_responses_user_topic ON student_responses (user_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_progress_user ON learning_progress (user_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_user ON recommendations (user_id, is_completed, priority);
CREATE INDEX IF NOT EXISTS idx_resources_topic ON learning_resources (topic_id);
CREATE INDEX IF NOT EXISTS idx_sessions_token ON user_sessions (token);
CREATE INDEX IF NOT EXISTS idx_enrollments_user ON course_enrollments (user_id);
CREATE INDEX IF NOT EXISTS idx_study_logs_user ON study_logs (user_id, logged_at DESC);
CREATE INDEX IF NOT EXISTS idx_goals_user ON student_goals (user_id);
