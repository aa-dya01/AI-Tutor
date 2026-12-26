"""Interactive Analytics, Performance Tracking & ML/Dataset Insights."""

import json
from typing import Any, Dict

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from database.db import (
    get_all_responses_for_user,
    get_learning_progress_for_user,
    get_quiz_attempts_for_user,
)
from ml_models.performance_prediction import get_predictor
from utils.helpers import difficulty_badge, mastery_status_label


def render_analytics(user: Dict[str, Any]) -> None:
    """Render student analytics & ML evaluation explorer."""
    st.markdown("## Analytics & AI Model Insights")
    is_dark = st.session_state.get("theme", "dark") == "dark"
    plotly_template = "plotly_dark" if is_dark else "plotly_white"

    tab_student, tab_ml = st.tabs(
        ["My Performance Analytics", "ML Models & Dataset Insights"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Student Performance & BKT Progression
    # ------------------------------------------------------------------
    with tab_student:
        attempts = get_quiz_attempts_for_user(user["id"])
        responses = get_all_responses_for_user(user["id"])
        progress = get_learning_progress_for_user(user["id"])
        predictor = get_predictor()
        topic_preds = predictor.predict_topic_mastery_probabilities(user["id"])

        if not attempts:
            st.info(
                "No quiz history recorded yet. Complete at least one Adaptive Quiz to visualize "
                "your score progression, topic mastery trajectory, and predicted vs actual performance."
            )
        else:
            att_df = pd.DataFrame(attempts).iloc[::-1].reset_index(drop=True)
            att_df["attempt_index"] = att_df.index + 1

            total_q = int(att_df["total_questions"].sum())
            total_corr = int(att_df["correct_answers"].sum())
            overall_acc = (total_corr / total_q * 100.0) if total_q else 0.0

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Overall Accuracy", f"{overall_acc:.1f}%", delta=f"{total_corr}/{total_q} questions")
            c2.metric("Average Quiz Score", f"{att_df['score_pct'].mean():.1f}%")
            c3.metric("Best Quiz Score", f"{att_df['score_pct'].max():.1f}%")
            latest_delta = (
                float(att_df["score_pct"].iloc[-1] - att_df["score_pct"].iloc[0])
                if len(att_df) >= 2
                else 0.0
            )
            c4.metric(
                "Improvement (First -> Latest)",
                f"{att_df['score_pct'].iloc[-1]:.1f}%",
                delta=f"{latest_delta:+.1f}%",
            )

            col_a, col_b = st.columns(2, gap="large")
            with col_a:
                st.markdown("### Quiz Score History & Improvement")
                fig_score = go.Figure()
                fig_score.add_trace(
                    go.Scatter(
                        x=att_df["attempt_index"],
                        y=att_df["score_pct"],
                        mode="lines+markers",
                        name="Actual Observed Score (%)",
                        text=att_df["topic_name"],
                        hovertemplate="Quiz #%{x}<br>Topic: %{text}<br>Score: %{y:.1f}%<extra></extra>",
                    )
                )
                pred_valid = att_df[att_df["predicted_score_before"].notna()]
                if not pred_valid.empty:
                    fig_score.add_trace(
                        go.Scatter(
                            x=pred_valid["attempt_index"],
                            y=pred_valid["predicted_score_before"],
                            mode="lines+markers",
                            name="Pre-Attempt Predicted Score (%)",
                            line=dict(dash="dash"),
                        )
                    )
                fig_score.update_layout(
                    template=plotly_template,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    height=330,
                    xaxis_title="Quiz Attempt #",
                    yaxis_title="Score (%)",
                    yaxis_range=[0, 105],
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                )
                st.plotly_chart(fig_score, use_container_width=True)

            with col_b:
                st.markdown("### Topic-wise Performance & Mastery")
                prog_df = pd.DataFrame(progress)
                attempted_df = prog_df[prog_df["attempts_count"] > 0].copy()
                if not attempted_df.empty:
                    attempted_df["mastery_pct"] = (attempted_df["mastery_probability"] * 100).round(1)
                    fig_topic = px.bar(
                        attempted_df,
                        x="topic_name",
                        y=["avg_score", "mastery_pct"],
                        barmode="group",
                        template=plotly_template,
                        labels={"value": "Percentage (%)", "topic_name": "Topic", "variable": "Metric"},
                        height=330,
                    )
                    fig_topic.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        yaxis_range=[0, 105],
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                    )
                    st.plotly_chart(fig_topic, use_container_width=True)
                else:
                    st.info("Attempt quizzes across topics to compare topic-wise averages.")

            # BKT Progression per response & Difficulty Breakdown
            col_c, col_d = st.columns([1.3, 1.0], gap="large")
            with col_c:
                st.markdown("### BKT Topic Mastery Progression Over Responses")
                if responses:
                    resp_df = pd.DataFrame(responses)
                    resp_df["step"] = resp_df.groupby("topic_name").cumcount() + 1
                    resp_df["mastery_pct"] = (resp_df["bkt_mastery_after"] * 100).round(1)
                    fig_bkt = px.line(
                        resp_df,
                        x="step",
                        y="mastery_pct",
                        color="topic_name",
                        markers=True,
                        template=plotly_template,
                        labels={
                            "step": "Question # in Topic",
                            "mastery_pct": "BKT Mastery (%)",
                            "topic_name": "Topic",
                        },
                        height=320,
                    )
                    fig_bkt.add_hline(y=85, line_dash="dash", line_color="#10b981")
                    fig_bkt.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        yaxis_range=[0, 105],
                    )
                    st.plotly_chart(fig_bkt, use_container_width=True)

            with col_d:
                st.markdown("### Accuracy by Question Difficulty")
                if responses:
                    resp_df = pd.DataFrame(responses)
                    diff_summary = (
                        resp_df.groupby("difficulty_at_attempt")["is_correct"]
                        .agg(["count", "mean"])
                        .reset_index()
                    )
                    diff_summary["accuracy_pct"] = (diff_summary["mean"] * 100).round(1)
                    diff_summary["difficulty_label"] = diff_summary["difficulty_at_attempt"].apply(
                        difficulty_badge
                    )
                    fig_diff = px.bar(
                        diff_summary,
                        x="difficulty_label",
                        y="accuracy_pct",
                        text="accuracy_pct",
                        color="difficulty_label",
                        template=plotly_template,
                        labels={"difficulty_label": "Difficulty", "accuracy_pct": "Accuracy (%)"},
                        height=320,
                    )
                    fig_diff.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
                    fig_diff.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        yaxis_range=[0, 110],
                        showlegend=False,
                    )
                    st.plotly_chart(fig_diff, use_container_width=True)

            st.markdown("### Per-Topic ML Readiness & Knowledge Gap Table")
            rows = [
                {
                    "Subject": t["subject_name"],
                    "Topic": t["topic_name"],
                    "Attempts": t["attempts_count"],
                    "Observed Avg": f"{t['observed_avg_score']:.1f}%" if t["attempts_count"] else "—",
                    "BKT Mastery": f"{t['bkt_mastery_prob']:.1%}",
                    "LR Mastery Prob": f"{t['lr_mastery_prob']:.1%}" if t["lr_mastery_prob"] is not None else "—",
                    "RF Expected Score": f"{t['rf_predicted_score']:.1f}%" if t["rf_predicted_score"] is not None else "—",
                    "Adaptive Level": difficulty_badge(t["current_difficulty"]),
                    "Status": mastery_status_label(t["bkt_mastery_prob"]),
                }
                for t in topic_preds
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Tab 2: ML Models & Real Dataset EDA
    # ------------------------------------------------------------------
    with tab_ml:
        predictor = get_predictor()
        metrics = predictor.get_model_metrics()
        rf_m = metrics["random_forest"]
        lr_m = metrics["logistic_regression"]
        bkt_m = metrics["bayesian_knowledge_tracing"]

        st.markdown("### Model Evaluation Summary (Held-Out 20% Test Split)")
        st.caption(f"Training Dataset: **{metrics['dataset_source']}** | Last Trained (UTC): `{metrics['trained_at_utc']}`")

        m1, m2, m3 = st.columns(3)
        with m1:
            with st.container(border=True):
                st.markdown("#### 1. Random Forest Regressor")
                st.write(
                    f"- **Test R²:** `{rf_m['test_r2']:.4f}`\n"
                    f"- **5-Fold CV R²:** `{rf_m['cv_r2_mean']:.4f} ± {rf_m['cv_r2_std']:.4f}`\n"
                    f"- **Test MAE:** `{rf_m['test_mae']:.2f}%`\n"
                    f"- **Test RMSE:** `{rf_m['test_rmse']:.2f}%`\n"
                    f"- **Train / Test N:** `{rf_m['train_samples']} / {rf_m['test_samples']}`"
                )
        with m2:
            with st.container(border=True):
                st.markdown("#### 2. Logistic Regression")
                st.write(
                    f"- **Test Accuracy:** `{lr_m['test_accuracy']:.2%}`\n"
                    f"- **Test ROC-AUC:** `{lr_m['test_roc_auc']:.4f}`\n"
                    f"- **Test F1-Score:** `{lr_m['test_f1']:.4f}`\n"
                    f"- **Precision / Recall:** `{lr_m['test_precision']:.2%} / {lr_m['test_recall']:.2%}`\n"
                    f"- **Target:** `{lr_m['target_definition']}`"
                )
        with m3:
            with st.container(border=True):
                st.markdown("#### 3. Bayesian Knowledge Tracing")
                st.write(
                    f"- **Next-Step Accuracy:** `{bkt_m['next_step_accuracy']:.2%}`\n"
                    f"- **Next-Step ROC-AUC:** `{bkt_m['next_step_roc_auc']:.4f}`\n"
                    f"- **Sequences Evaluated:** `{bkt_m['total_interactions']}` interactions"
                )
                st.caption(bkt_m["dataset_note"])

        # Feature Importances & Confusion Matrix
        col_fi, col_cm = st.columns(2, gap="large")
        with col_fi:
            st.markdown("#### Random Forest Feature Importances")
            fi_df = pd.DataFrame(
                list(rf_m["feature_importances"].items()),
                columns=["Feature", "Importance"],
            ).sort_values("Importance", ascending=True)
            fig_fi = px.bar(
                fi_df,
                x="Importance",
                y="Feature",
                orientation="h",
                template=plotly_template,
                height=320,
            )
            fig_fi.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_fi, use_container_width=True)

        with col_cm:
            st.markdown("#### Logistic Regression Confusion Matrix (Test Set)")
            cm = lr_m["confusion_matrix"]
            fig_cm, ax = plt.subplots(figsize=(4.5, 3.6))
            im = ax.imshow(cm, cmap="Blues")
            ax.set_xticks([0, 1])
            ax.set_yticks([0, 1])
            ax.set_xticklabels(["Pred: Practice", "Pred: Mastered"])
            ax.set_yticklabels(["Actual: Practice", "Actual: Mastered"])
            for i in range(2):
                for j in range(2):
                    ax.text(j, i, str(cm[i][j]), ha="center", va="center", color="black", fontsize=12, fontweight="bold")
            ax.set_title("Held-Out Test Confusion Matrix")
            fig_cm.colorbar(im, ax=ax, fraction=0.046)
            plt.tight_layout()
            st.pyplot(fig_cm)
            plt.close(fig_cm)

        # UCI Exploratory Data Analysis Section
        cleaned_csv = config.PROCESSED_DATA_DIR / "uci_student_cleaned.csv"
        if cleaned_csv.exists() and config.EDA_SUMMARY_PATH.exists():
            eda = json.loads(config.EDA_SUMMARY_PATH.read_text(encoding="utf-8"))
            df_uci = pd.read_csv(cleaned_csv)

            st.markdown("### Exploratory Data Analysis (UCI Student Performance Dataset)")
            cr = eda["cleaning_report"]
            ss = eda["summary_stats"]
            st.caption(
                f"Records: `{cr['initial_rows']}` raw -> `{cr['cleaned_rows']}` cleaned "
                f"(`{cr['duplicates_removed']}` duplicates removed, `{cr['inconsistent_rows_removed']}` invalid rows removed). "
                f"Mean Final Score: `{ss['mean_final_score_pct']}%`, Mastery Rate (>=60%): `{ss['mastery_rate_pct']}%`."
            )

            e1, e2 = st.columns(2, gap="large")
            with e1:
                fig_dist = px.histogram(
                    df_uci,
                    x="final_score_pct",
                    color="course",
                    nbins=20,
                    barmode="overlay",
                    template=plotly_template,
                    title="Distribution of Final Academic Scores (%)",
                    labels={"final_score_pct": "Final Score (%)"},
                    height=320,
                )
                fig_dist.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_dist, use_container_width=True)
            with e2:
                fig_box = px.box(
                    df_uci,
                    x="past_failures",
                    y="final_score_pct",
                    color="course",
                    template=plotly_template,
                    title="Impact of Past Failures on Final Academic Score",
                    labels={"past_failures": "Past Failures", "final_score_pct": "Final Score (%)"},
                    height=320,
                )
                fig_box.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_box, use_container_width=True)
