"""Modern Midnight-Violet Student Dashboard for AI Tutor."""

from typing import Any, Dict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database.db import (
    get_all_subjects,
    get_enrolled_subject_ids,
    get_learning_progress_for_user,
    get_learning_streak,
    get_quiz_attempts_for_user,
    get_recommendations_for_user,
    get_student_profile,
    get_today_study_minutes,
)
from ml_models.performance_prediction import get_predictor
from modules.courses import BANNER_GRADIENTS, _compute_subject_progress
from modules.recommendations import generate_and_save_recommendations
from utils.helpers import difficulty_badge, format_duration, mastery_status_label


def render_dashboard(user: Dict[str, Any]) -> None:
    """Render the interactive Student Dashboard."""
    profile = get_student_profile(user["id"]) or {}
    attempts = get_quiz_attempts_for_user(user["id"])
    progress = get_learning_progress_for_user(user["id"])
    predictor = get_predictor()
    prediction = predictor.predict_for_student(user["id"])
    streak_info = get_learning_streak(user["id"])
    today_min = get_today_study_minutes(user["id"])
    daily_goal = int(profile.get("daily_goal_minutes", 60))

    recs = get_recommendations_for_user(user["id"], include_completed=False)
    if not recs:
        recs = generate_and_save_recommendations(user["id"])

    is_dark = st.session_state.get("theme", "dark") == "dark"
    plotly_template = "plotly_dark" if is_dark else "plotly_white"

    # Hero Welcome & Quick Actions
    h1, h2 = st.columns([2.3, 1.3], gap="medium")
    with h1:
        st.markdown(f"## Welcome back, {user['full_name']}")
        st.caption(
            f"Learning Style: **{profile.get('learning_style', 'Balanced')}** | "
            f"Target Score: **{profile.get('target_score', 85):.0f}%** | "
            f"Streak: **{streak_info['streak_days']} days** | "
            f"Today's Study: **{today_min}/{daily_goal} min**"
        )
    with h2:
        qa1, qa2, qa3 = st.columns(3)
        if qa1.button("My Courses", use_container_width=True):
            st.session_state["selected_nav"] = "My Courses"
            st.rerun()
        if qa2.button("Take Quiz", type="primary", use_container_width=True):
            st.session_state["selected_nav"] = "Adaptive Quiz"
            st.rerun()
        if qa3.button("AI Tutor", use_container_width=True):
            st.session_state["selected_nav"] = "AI Tutor Assistant"
            st.rerun()

    # ------------------------------------------------------------------
    # Top KPI Metrics Row
    # ------------------------------------------------------------------
    total_quizzes = len(attempts)
    avg_score = (
        sum(float(a["score_pct"]) for a in attempts) / total_quizzes
        if total_quizzes > 0
        else 0.0
    )
    attempted_topics = [p for p in progress if p["attempts_count"] > 0]
    mastered_count = sum(1 for p in progress if p["is_mastered"])
    overall_bkt_pct = (
        (sum(float(p["mastery_probability"]) for p in attempted_topics) / len(attempted_topics)) * 100.0
        if attempted_topics
        else 0.0
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Quizzes Attempted", f"{total_quizzes}")
    k2.metric(
        "Average Quiz Score",
        f"{avg_score:.1f}%" if total_quizzes > 0 else "—",
        delta=f"Target {profile.get('target_score', 85):.0f}%" if total_quizzes > 0 else "Start 1st quiz",
    )
    k3.metric(
        "Overall Learning Progress",
        f"{overall_bkt_pct:.1f}% Mastery" if attempted_topics else "0% (Ready)",
        delta=f"{mastered_count}/{len(progress)} topics mastered",
    )

    if prediction["has_sufficient_data"]:
        pred_score = prediction["predicted_score"]
        ci_low = prediction["ci_low"]
        ci_high = prediction["ci_high"]
        k4.metric(
            "Predicted Performance (RF)",
            f"{pred_score:.1f}%",
            delta=f"95% CI: {ci_low:.0f}%–{ci_high:.0f}% (Conf {prediction['confidence_pct']:.0f}%)",
        )
    else:
        k4.metric(
            "Predicted Performance (RF)",
            "Awaiting Quiz",
            delta="Complete 1st quiz to unlock",
        )

    # ------------------------------------------------------------------
    # Active Enrolled Courses Strip (Matches Aspira Card Look)
    # ------------------------------------------------------------------
    subjects = get_all_subjects()
    enrolled_ids = set(get_enrolled_subject_ids(user["id"]))
    enrolled_subjects = [s for s in subjects if s["id"] in enrolled_ids]

    if enrolled_subjects:
        st.markdown("### Active Courses")
        c_cols = st.columns(min(3, len(enrolled_subjects)), gap="medium")
        for idx, subj in enumerate(enrolled_subjects[:3]):
            stats = _compute_subject_progress(subj["id"], progress)
            banner_bg = BANNER_GRADIENTS.get(subj["code"], BANNER_GRADIENTS["DSA"])
            diff_key = stats["difficulty"]
            with c_cols[idx]:
                st.markdown(
                    f"""
                    <div class="course-card">
                        <div class="course-banner" style="height:86px; background:{banner_bg};">
                            <div class="course-banner-bottom">
                                <span class="course-cat-pill">{subj.get('category', 'STEM')}</span>
                                <span class="diff-pill diff-{diff_key}">{difficulty_badge(diff_key)}</span>
                            </div>
                            <div style="font-weight:700; font-size:1.0rem;">{subj['name']}</div>
                        </div>
                        <div class="course-body" style="padding:0.75rem 0.9rem;">
                            <div class="course-progress-row">
                                <span>Next: {stats.get('next_topic_name', 'Start')}</span>
                                <span>{stats['progress_pct']}%</span>
                            </div>
                            <div class="goal-bar-track">
                                <div class="goal-bar-fill" style="width:{stats['progress_pct']}%;"></div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(
                    "Continue Learning",
                    key=f"dash_cont_{subj['id']}",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state["quiz_preset_topic_id"] = stats["next_topic_id"]
                    st.session_state["quiz_preset_difficulty"] = stats["difficulty"]
                    st.session_state["selected_nav"] = "Adaptive Quiz"
                    st.rerun()

    st.divider()

    # ------------------------------------------------------------------
    # Prediction & Topic Mastery Row
    # ------------------------------------------------------------------
    col_left, col_right = st.columns([1.45, 1.0], gap="large")

    with col_left:
        st.markdown("### Topic Mastery & Readiness (BKT)")
        prog_df = pd.DataFrame(progress)
        prog_df["mastery_pct"] = (prog_df["mastery_probability"] * 100).round(1)
        prog_df["status"] = prog_df["mastery_probability"].apply(mastery_status_label)

        fig_mastery = px.bar(
            prog_df.sort_values("mastery_pct", ascending=True),
            x="mastery_pct",
            y="topic_name",
            color="subject_name",
            orientation="h",
            text="mastery_pct",
            template=plotly_template,
            labels={
                "mastery_pct": "BKT Mastery Probability (%)",
                "topic_name": "Topic",
                "subject_name": "Subject",
            },
            height=400,
        )
        fig_mastery.add_vline(
            x=85,
            line_dash="dash",
            line_color="#a855f7",
            annotation_text="Mastery (85%)",
        )
        fig_mastery.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=20, t=20, b=20),
            xaxis_range=[0, 108],
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        )
        fig_mastery.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
        st.plotly_chart(fig_mastery, use_container_width=True)

    with col_right:
        st.markdown("### AI Prediction & Knowledge Profile")
        with st.container(border=True):
            if prediction["has_sufficient_data"]:
                lr_prob = prediction["lr_mastery_probability"]
                st.markdown(
                    f"- **Random Forest Expected Score:** `{prediction['predicted_score']:.1f}%` "
                    f"(95% CI: `{prediction['ci_low']:.1f}% – {prediction['ci_high']:.1f}%`)\n"
                    f"- **Logistic Regression Mastery Prob:** `{lr_prob:.1%}` "
                    f"({'Likely to Master' if prediction['lr_will_master'] else 'Needs Additional Practice'})\n"
                    f"- **Observed Quiz Average:** `{prediction['observed_avg_score']:.1f}%`"
                )
            else:
                st.info(prediction["note"])

        if attempted_topics:
            sorted_by_mastery = sorted(
                attempted_topics,
                key=lambda p: (p["mastery_probability"], p["avg_score"]),
                reverse=True,
            )
            strongest = sorted_by_mastery[:3]
            weakest = sorted(
                attempted_topics,
                key=lambda p: (p["mastery_probability"], p["avg_score"]),
            )[:3]

            c_str, c_wk = st.columns(2)
            with c_str:
                with st.container(border=True):
                    st.markdown("#### Strongest Topics")
                    for s in strongest:
                        st.markdown(
                            f"- **{s['topic_name']}**: `{s['mastery_probability']:.0%}` "
                            f"(Avg `{s['avg_score']:.0f}%`)"
                        )
            with c_wk:
                with st.container(border=True):
                    st.markdown("#### Weakest Topics")
                    for w in weakest:
                        st.markdown(
                            f"- **{w['topic_name']}**: `{w['mastery_probability']:.0%}` "
                            f"(Avg `{w['avg_score']:.0f}%`)"
                        )
        else:
            with st.container(border=True):
                st.markdown("#### Strongest & Weakest Topics")
                st.write("Take your first adaptive quiz to populate topic strengths and knowledge gaps.")
                if st.button("Take Your First Quiz", type="primary", use_container_width=True):
                    st.session_state["selected_nav"] = "Adaptive Quiz"
                    st.rerun()

    st.divider()

    # ------------------------------------------------------------------
    # Score Trajectory + Recent Activity + Top Recommendations
    # ------------------------------------------------------------------
    col_hist, col_recs = st.columns([1.2, 1.0], gap="large")

    with col_hist:
        st.markdown("### Recent Quiz Activities")
        if attempts:
            att_df = pd.DataFrame(attempts)
            att_chrono = att_df.iloc[::-1].reset_index(drop=True)
            att_chrono["attempt_num"] = att_chrono.index + 1

            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=att_chrono["attempt_num"],
                    y=att_chrono["score_pct"],
                    mode="lines+markers",
                    name="Observed Score (%)",
                    line=dict(color="#a855f7", width=3),
                    text=att_chrono["topic_name"],
                    hovertemplate="Attempt %{x}<br>Topic: %{text}<br>Score: %{y:.1f}%<extra></extra>",
                )
            )
            if att_chrono["predicted_score_before"].notna().any():
                fig_trend.add_trace(
                    go.Scatter(
                        x=att_chrono["attempt_num"],
                        y=att_chrono["predicted_score_before"],
                        mode="lines+markers",
                        name="Pre-Quiz Predicted (%)",
                        line=dict(dash="dot", color="#38bdf8"),
                    )
                )
            fig_trend.update_layout(
                template=plotly_template,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=260,
                margin=dict(l=10, r=10, t=10, b=10),
                xaxis_title="Quiz Attempt #",
                yaxis_title="Score (%)",
                yaxis_range=[0, 105],
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            )
            st.plotly_chart(fig_trend, use_container_width=True)

            recent_rows = [
                {
                    "Topic": a["topic_name"],
                    "Mode/Diff": difficulty_badge(a["difficulty"]),
                    "Score": f"{a['score_pct']:.0f}% ({a['correct_answers']}/{a['total_questions']})",
                    "Time": format_duration(a["time_taken_sec"]),
                    "Date": str(a["attempted_at"])[:16],
                }
                for a in attempts[:6]
            ]
            st.dataframe(pd.DataFrame(recent_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No quiz attempts recorded yet. Launch an adaptive quiz to begin tracking!")

    with col_recs:
        st.markdown("### Personalized Recommendations")
        for rec in recs[:3]:
            with st.container(border=True):
                st.markdown(f"**{rec['title']}**")
                st.caption(f"{rec['subject_name']} • Recommended: {difficulty_badge(rec['recommended_difficulty'])}")
                st.write(rec["reason"])
                b1, b2 = st.columns(2)
                if b1.button("Practice Now", key=f"dash_q_{rec['id']}", use_container_width=True, type="primary"):
                    st.session_state["quiz_preset_topic_id"] = rec["topic_id"]
                    st.session_state["quiz_preset_difficulty"] = rec["recommended_difficulty"]
                    st.session_state["selected_nav"] = "Adaptive Quiz"
                    st.rerun()
                if b2.button("Open Notes", key=f"dash_r_{rec['id']}", use_container_width=True):
                    st.session_state["resource_preset_topic_id"] = rec["topic_id"]
                    st.session_state["selected_nav"] = "Learning Resources"
                    st.rerun()

        if st.button("View Learning Paths & All Recommendations", use_container_width=True):
            st.session_state["selected_nav"] = "Learning Paths"
            st.rerun()
