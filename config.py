"""Configuration settings for the AI Tutor Adaptive Learning System."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Database
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "ai_tutor.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"

# Data directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SAMPLE_DATA_DIR = DATA_DIR / "sample"

# ML Model artifacts
ML_DIR = BASE_DIR / "ml_models"
MODEL_ARTIFACTS_DIR = ML_DIR / "artifacts"
RF_MODEL_PATH = MODEL_ARTIFACTS_DIR / "rf_performance_model.joblib"
LR_MODEL_PATH = MODEL_ARTIFACTS_DIR / "lr_mastery_model.joblib"
MODEL_METRICS_PATH = MODEL_ARTIFACTS_DIR / "model_metrics.json"
EDA_SUMMARY_PATH = PROCESSED_DATA_DIR / "eda_summary.json"

# Assets
ASSETS_DIR = BASE_DIR / "assets"
STYLES_PATH = ASSETS_DIR / "styles.css"

# Public dataset URLs
UCI_STUDENT_PERF_URL = (
    "https://archive.ics.uci.edu/static/public/320/student+performance.zip"
)
OULAD_INFO_URL = "https://analyse.kmi.open.ac.uk/open_dataset"
ASSISTMENTS_INFO_URL = "https://sites.google.com/site/assistmentsdata/"

# Difficulty levels
DIFFICULTY_LEVELS = ("beginner", "intermediate", "advanced")
DIFFICULTY_LABELS = {
    "beginner": "Beginner",
    "intermediate": "Intermediate",
    "advanced": "Advanced",
}

# Bayesian Knowledge Tracing (BKT) defaults
BKT_DEFAULTS = {
    "p_init": 0.25,
    "p_transit": 0.20,
    "p_guess": 0.25,  # 4-option MCQ baseline guess probability
    "p_slip": 0.10,
}
MASTERY_THRESHOLD = 0.85
WEAK_TOPIC_MASTERY_THRESHOLD = 0.55
PREREQUISITE_MASTERY_THRESHOLD = 0.70

# Adaptive Engine Thresholds
PROMOTE_SCORE_THRESHOLD = 80.0
DEMOTE_SCORE_THRESHOLD = 50.0
DEFAULT_QUIZ_LENGTH = 5

# Session configuration
SESSION_EXPIRY_DAYS = 7

# App metadata
APP_TITLE = "AI Tutor"
APP_SUBTITLE = "Adaptive Learning System for Personalized Prediction & Intelligent Recommendations"
