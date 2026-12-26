"""Data cleaning, feature engineering, and exploratory data analysis utilities."""

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

import config

FEATURE_COLUMNS = [
    "g1_pct",
    "g2_pct",
    "avg_prior_pct",
    "score_trend",
    "study_hours_per_week",
    "past_failures",
    "absences",
    "support_flag",
    "higher_ed_goal",
]

STUDYTIME_TO_HOURS = {
    1: 1.5,   # <2 hours
    2: 3.5,   # 2 to 5 hours
    3: 7.5,   # 5 to 10 hours
    4: 12.0,  # >10 hours
}


def load_raw_uci_dataset(
    raw_dir: Path = config.RAW_DATA_DIR,
    sample_dir: Path = config.SAMPLE_DATA_DIR,
) -> Tuple[pd.DataFrame, str]:
    """Load real UCI Student Performance CSVs, falling back to sample only if absent."""
    mat_path = raw_dir / "student-mat.csv"
    por_path = raw_dir / "student-por.csv"

    if mat_path.exists() and por_path.exists():
        df_mat = pd.read_csv(mat_path, sep=";")
        df_mat["course"] = "Mathematics"
        df_por = pd.read_csv(por_path, sep=";")
        df_por["course"] = "Portuguese"
        combined = pd.concat([df_mat, df_por], ignore_index=True)
        return combined, "UCI Student Performance Dataset (Real Public Data: student-mat + student-por)"

    sample_path = sample_dir / "sample_uci_student_performance.csv"
    if sample_path.exists():
        df_sample = pd.read_csv(sample_path)
        df_sample["course"] = df_sample.get("subject_source", "sample")
        return df_sample, "Synthetic Sample Fallback (UCI schema)"

    raise FileNotFoundError(
        "No dataset found in data/raw/ or data/sample/. Run data/download_datasets.py first."
    )


def clean_and_engineer_features(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Clean raw records, handle missing/inconsistent values, and engineer leak-free ML features."""
    df = df_raw.copy()
    initial_rows = len(df)

    # Strip whitespace/quotes on string columns
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip().str.strip('"')

    numeric_cols = ["studytime", "failures", "absences", "G1", "G2", "G3"]
    missing_before = int(df[numeric_cols].isna().sum().sum())

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    coerced_missing = int(df[numeric_cols].isna().sum().sum())

    # Drop rows missing critical targets G1, G2, or G3
    df = df.dropna(subset=["G1", "G2", "G3"]).copy()

    # Validate domain ranges (0..20 for UCI grades, >= 0 for absences/failures)
    valid_mask = (
        df["G1"].between(0, 20)
        & df["G2"].between(0, 20)
        & df["G3"].between(0, 20)
        & (df["absences"] >= 0)
        & (df["failures"] >= 0)
    )
    inconsistent_removed = int((~valid_mask).sum())
    df = df[valid_mask].copy()

    # Impute any remaining non-target numeric missing values with median
    for col in ["studytime", "failures", "absences"]:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())

    # Remove exact duplicate records across key behavioral/grade columns
    before_dedup = len(df)
    dedup_subset = [c for c in ["course", "studytime", "failures", "absences", "G1", "G2", "G3", "age", "sex"] if c in df.columns]
    df = df.drop_duplicates(subset=dedup_subset).copy()
    duplicates_removed = before_dedup - len(df)

    # Feature engineering (strictly derived from inputs available PRIOR to G3)
    df["g1_pct"] = (df["G1"] * 5.0).round(2)
    df["g2_pct"] = (df["G2"] * 5.0).round(2)
    df["avg_prior_pct"] = ((df["g1_pct"] + df["g2_pct"]) / 2.0).round(2)
    df["recent_pct"] = df["g2_pct"]
    df["score_trend"] = (df["g2_pct"] - df["g1_pct"]).round(2)
    df["study_hours_per_week"] = (
        df["studytime"].round().astype(int).map(STUDYTIME_TO_HOURS).fillna(3.5)
    )
    df["past_failures"] = df["failures"].astype(float)
    df["absences"] = df["absences"].astype(float)
    df["support_flag"] = (
        (df.get("schoolsup", "no") == "yes") | (df.get("famsup", "no") == "yes")
    ).astype(int)
    df["higher_ed_goal"] = (df.get("higher", "yes") == "yes").astype(int)

    # Targets
    df["final_score_pct"] = (df["G3"] * 5.0).round(2)
    df["is_mastered"] = (df["G3"] >= 12).astype(int)  # >= 60% proficiency threshold

    cleaning_report = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(df),
        "missing_values_before": missing_before,
        "coerced_missing": coerced_missing,
        "inconsistent_rows_removed": inconsistent_removed,
        "duplicates_removed": duplicates_removed,
    }
    return df, cleaning_report


def generate_eda_summary(
    df_clean: pd.DataFrame,
    cleaning_report: Dict[str, Any],
    dataset_source: str,
) -> Dict[str, Any]:
    """Compute exploratory data analysis statistics from the cleaned dataset."""
    corr_cols = [
        "g1_pct",
        "g2_pct",
        "avg_prior_pct",
        "study_hours_per_week",
        "past_failures",
        "absences",
        "final_score_pct",
    ]
    corr_matrix = df_clean[corr_cols].corr().round(3).to_dict()

    studytime_summary = (
        df_clean.groupby("study_hours_per_week")["final_score_pct"]
        .agg(["count", "mean", "median", "std"])
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    failures_summary = (
        df_clean.groupby("past_failures")["final_score_pct"]
        .agg(["count", "mean", "median"])
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    course_summary = (
        df_clean.groupby("course")["final_score_pct"]
        .agg(["count", "mean", "std"])
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    return {
        "dataset_source": dataset_source,
        "cleaning_report": cleaning_report,
        "summary_stats": {
            "total_records": int(len(df_clean)),
            "mean_final_score_pct": round(float(df_clean["final_score_pct"].mean()), 2),
            "median_final_score_pct": round(float(df_clean["final_score_pct"].median()), 2),
            "std_final_score_pct": round(float(df_clean["final_score_pct"].std()), 2),
            "mastery_rate_pct": round(float(df_clean["is_mastered"].mean() * 100), 2),
            "mean_g1_pct": round(float(df_clean["g1_pct"].mean()), 2),
            "mean_g2_pct": round(float(df_clean["g2_pct"].mean()), 2),
            "mean_absences": round(float(df_clean["absences"].mean()), 2),
        },
        "correlations_with_final_score": corr_matrix.get("final_score_pct", {}),
        "correlation_matrix": corr_matrix,
        "by_study_hours": studytime_summary,
        "by_past_failures": failures_summary,
        "by_course": course_summary,
    }


def run_preprocessing_pipeline() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Execute full data load -> clean -> feature engineering -> EDA save pipeline."""
    config.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df_raw, source = load_raw_uci_dataset()
    df_clean, cleaning_report = clean_and_engineer_features(df_raw)
    eda = generate_eda_summary(df_clean, cleaning_report, source)

    cleaned_path = config.PROCESSED_DATA_DIR / "uci_student_cleaned.csv"
    df_clean.to_csv(cleaned_path, index=False)
    config.EDA_SUMMARY_PATH.write_text(json.dumps(eda, indent=2), encoding="utf-8")
    return df_clean, eda


if __name__ == "__main__":
    df_out, eda_out = run_preprocessing_pipeline()
    print("Dataset source:", eda_out["dataset_source"])
    print("Cleaning report:", eda_out["cleaning_report"])
    print("Summary stats:", eda_out["summary_stats"])
