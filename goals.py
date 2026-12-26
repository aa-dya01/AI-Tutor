"""Goals, Daily Study Tracker, and Learning Streaks Module."""

from typing import Any, Dict

import pandas as pd
import streamlit as st

from database.db import (
    create_student_goal,
    delete_student_goal,
    get_all_subjects,
    get_learning_streak,
    get_student_goals,
    get_student_profile,
    get_study_logs_for_user,
    get_today_study_minutes,
    log_study_session,
    toggle_goal_completed,
    update_goal_progress,
)


def render_goals(user: Dict[str, Any]) -> None:
    """Render interactive Goals, Daily Study Progress, and 7-Day Streak tracker."""
    st.markdown("## Learning Goals & Study Streaks")
    st.caption("Track daily study targets, maintain your learning streak, and manage custom academic milestones.")

    profile = get_student_profile(user["id"]) or {}
    daily_target_min = int(profile.get("daily_goal_minutes", 60))
    today_min = get_today_study_minutes(user["id"])
    streak_info = get_learning_streak(user["id"])

    pct_goal = min(100, int(round((today_min / max(1, daily_target_min)) * 100)))
    remaining_min = max(0, daily_target_min - today_min)

    # Top Summary Cards
    c1, c2, c3 = st.columns(3, gap="medium")
    c1.metric(
        "Current Learning Streak",
        f"{streak_info['streak_days']} Days",
        delta=f"{streak_info['total_active_days']} total active days",
    )
    c2.metric(
        "Today's Study Progress",
        f"{today_min} / {daily_target_min} min",
        delta=f"{pct_goal}% complete" if remaining_min > 0 else "Daily goal achieved!",
    )
    goals = get_student_goals(user["id"])
    completed_goals = sum(1 for g in goals if g["is_completed"])
    c3.metric(
        "Personal Goals",
        f"{completed_goals} / {len(goals)} Completed",
        delta=f"{len(goals) - completed_goals} active",
    )

    st.divider()

    col_log, col_goals = st.columns([1.0, 1.35], gap="large")

    # Left: Log Study Session & Recent Logs
    with col_log:
        st.markdown("### Log Study Activity")
        subjects = get_all_subjects()
        with st.form("log_study_form", clear_on_submit=True):
            subj = st.selectbox(
                "Subject",
                subjects,
                format_func=lambda s: s["name"],
            )
            activity_type = st.selectbox(
                "Activity Type",
                ["Study Notes & Reading", "Practice Problems", "Video Lesson", "Revision Session"],
            )
            minutes = st.number_input("Minutes Studied", min_value=5, max_value=300, value=30, step=5)
            notes = st.text_input("Session Notes (optional)", placeholder="e.g., Reviewed Quadratic equations")
            submitted = st.form_submit_button("Log Study Session", type="primary", use_container_width=True)

        if submitted:
            log_study_session(
                user_id=user["id"],
                minutes_spent=int(minutes),
                subject_id=subj["id"],
                activity_type=activity_type,
                notes=notes,
            )
            st.success(f"Logged {int(minutes)} minutes for {subj['name']}!")
            st.rerun()

        st.markdown("### Recent Study Logs")
        logs = get_study_logs_for_user(user["id"], limit=8)
        if logs:
            df_logs = pd.DataFrame(
                [
                    {
                        "Subject": l["subject_name"] or "General",
                        "Activity": l["activity_type"],
                        "Minutes": l["minutes_spent"],
                        "Date": str(l["logged_at"])[:16],
                    }
                    for l in logs
                ]
            )
            st.dataframe(df_logs, use_container_width=True, hide_index=True)
        else:
            st.info("No manual study sessions logged yet. Completing quizzes also counts toward your daily minutes and streak!")

    # Right: Personal Learning Goals CRUD
    with col_goals:
        st.markdown("### Custom Learning Goals")
        with st.expander("+ Create a New Learning Goal", expanded=(len(goals) == 0)):
            with st.form("new_goal_form", clear_on_submit=True):
                g_title = st.text_input(
                    "Goal Title",
                    placeholder="e.g., Reach 85% BKT Mastery in Algebra",
                )
                g_col1, g_col2, g_col3 = st.columns(3)
                g_cat = g_col1.selectbox("Category", ["Mastery", "Quizzes", "Study Hours", "Exam Prep"])
                g_target = g_col2.number_input("Target Value", min_value=1.0, max_value=500.0, value=85.0)
                g_unit = g_col3.text_input("Unit", value="%")
                g_submit = st.form_submit_button("Add Goal", type="primary", use_container_width=True)

            if g_submit:
                if len(g_title.strip()) < 3:
                    st.error("Please enter a descriptive goal title.")
                else:
                    create_student_goal(
                        user_id=user["id"],
                        title=g_title,
                        category=g_cat,
                        target_value=g_target,
                        unit=g_unit or "%",
                    )
                    st.success("Goal added!")
                    st.rerun()

        if not goals:
            st.info("Create your first learning goal above to track milestones.")
        else:
            for goal in goals:
                pct = min(100, int(round((goal["current_value"] / max(1e-6, goal["target_value"])) * 100)))
                with st.container(border=True):
                    top_r1, top_r2 = st.columns([3.2, 1])
                    status_str = "Completed" if goal["is_completed"] else f"{pct}%"
                    top_r1.markdown(
                        f"**{'✅ ' if goal['is_completed'] else ''}{goal['title']}**  \n"
                        f"`{goal['category']}` • Progress: `{goal['current_value']:.0f} / {goal['target_value']:.0f} {goal['unit']}` ({status_str})"
                    )
                    if top_r2.button(
                        "Reopen" if goal["is_completed"] else "Complete",
                        key=f"goal_toggle_{goal['id']}",
                        use_container_width=True,
                    ):
                        toggle_goal_completed(goal["id"], user["id"], not bool(goal["is_completed"]))
                        st.rerun()

                    st.progress(pct / 100.0)

                    u1, u2, u3 = st.columns([2, 1, 1])
                    new_val = u1.number_input(
                        "Update progress",
                        min_value=0.0,
                        max_value=float(goal["target_value"]) * 2,
                        value=float(goal["current_value"]),
                        key=f"goal_val_{goal['id']}",
                        label_visibility="collapsed",
                    )
                    if u2.button("Save", key=f"goal_save_{goal['id']}", use_container_width=True):
                        update_goal_progress(goal["id"], user["id"], new_val)
                        st.rerun()
                    if u3.button("Delete", key=f"goal_del_{goal['id']}", use_container_width=True):
                        delete_student_goal(goal["id"], user["id"])
                        st.rerun()
