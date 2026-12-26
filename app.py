"""AI Tutor — Main Streamlit Application Entry Point."""

import streamlit as st

import config
from database.db import (
    get_learning_streak,
    get_student_profile,
    get_today_study_minutes,
    init_db,
    update_user_theme,
)
from ml_models.performance_prediction import get_predictor
from modules.analytics import render_analytics
from modules.authentication import (
    logout_student,
    render_auth_page,
    render_profile_settings,
    restore_session_user,
)
from modules.courses import render_courses
from modules.dashboard import render_dashboard
from modules.goals import render_goals
from modules.quiz import render_quiz_module
from modules.recommendations import render_recommendations
from modules.resources import render_resources
from modules.role_portal import get_role_navigation, render_role_dashboard, render_role_portal
from modules.tutor_chat import render_tutor_chat

st.set_page_config(
    page_title="AI Tutor — Adaptive Learning System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def _bootstrap_platform() -> bool:
    """Initialize SQLite schema/seed data and verify trained ML artifacts once per process."""
    init_db(seed=True)
    get_predictor()._ensure_loaded()
    return True


def _apply_theme_and_styles(theme: str) -> None:
    """Load custom CSS plus professional Navy-and-Teal Dark or Light theme overrides."""
    css = config.STYLES_PATH.read_text(encoding="utf-8") if config.STYLES_PATH.exists() else ""
    if theme == "dark":
        theme_css = """
        .stApp {
            background: radial-gradient(circle at top right, #173b4b 0%, #0d1b2a 48%, #091321 100%);
            color: #e8f0f5;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #10263f 0%, #132d43 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.18);
            color: #e8f0f5;
        }
        """
    else:
        theme_css = """
        .stApp {
            background: linear-gradient(180deg, #eef4f6 0%, #f7fafb 48%, #ffffff 100%);
            color: #172536;
        }
        section[data-testid="stSidebar"] {
            background: #edf3f5;
            border-right: 1px solid rgba(15, 118, 110, 0.14);
        }
        """
    st.markdown(f"<style>{css}\n{theme_css}</style>", unsafe_allow_html=True)


def _render_sidebar_widgets(user: dict) -> None:
    """Render Aspira-style Streak Card and Today's Study Goal Card in the sidebar."""
    streak_info = get_learning_streak(user["id"])
    profile = get_student_profile(user["id"]) or {}
    daily_goal = int(profile.get("daily_goal_minutes", 60))
    today_min = get_today_study_minutes(user["id"])
    pct = min(100, int(round((today_min / max(1, daily_goal)) * 100)))
    remaining = max(0, daily_goal - today_min)

    dots_html = "".join(
        f"<span class='streak-dot {'streak-dot-active' if d['active'] else 'streak-dot-idle'}'>{d['day_num']}</span>"
        for d in streak_info["last_7_days"]
    )
    st.markdown(
        f"""
        <div class="sidebar-widget-card">
            <div class="sidebar-widget-title">🔥 {streak_info['streak_days']}-Day Streak!</div>
            <div class="sidebar-widget-sub">Keep it going with daily quizzes or study logs!</div>
            <div class="streak-dots">{dots_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    goal_msg = (
        f"{remaining} more min to reach your daily goal!"
        if remaining > 0
        else "Daily goal achieved! Great work!"
    )
    st.markdown(
        f"""
        <div class="sidebar-widget-card">
            <div class="sidebar-widget-title">Today's Goal</div>
            <div class="course-progress-row">
                <span>{today_min}/{daily_goal} min</span>
                <span>{pct}%</span>
            </div>
            <div class="goal-bar-track">
                <div class="goal-bar-fill" style="width: {pct}%;"></div>
            </div>
            <div class="sidebar-widget-sub" style="margin-bottom:0;">{goal_msg}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    _bootstrap_platform()

    user = restore_session_user()
    if user and "theme" not in st.session_state:
        profile = get_student_profile(user["id"])
        st.session_state["theme"] = (profile or {}).get("theme_preference", "dark")

    current_theme = st.session_state.get("theme", "dark")
    _apply_theme_and_styles(current_theme)

    if not user:
        render_auth_page()
        return

    role = user.get("role", "student")
    nav_options = get_role_navigation(role)
    if not nav_options:
        st.error("This account has an unrecognized role. Please contact the administrator.")
        logout_student()
        st.rerun()
    if st.session_state.get("selected_nav") not in nav_options:
        st.session_state["selected_nav"] = "Dashboard"

    wrapper_cls = "light-mode" if current_theme == "light" else "dark-mode"
    st.markdown(f"<div class='{wrapper_cls}'>", unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <h2>🎓 AI Tutor</h2>
                <p>Signed in as <strong>{user['full_name']}</strong> (@{user['username']})</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            nav_options,
            index=nav_options.index(st.session_state["selected_nav"]),
            label_visibility="collapsed",
        )
        if selected_page != st.session_state["selected_nav"]:
            st.session_state["selected_nav"] = selected_page
            st.rerun()

        if role == "student":
            _render_sidebar_widgets(user)
        else:
            st.caption("Role: " + ("Instructor" if role == "instructor" else "Administrator"))
            st.caption("Access is limited to your assigned workspace.")

        st.divider()
        dark_enabled = st.toggle("Professional Dark Theme", value=(current_theme == "dark"))
        new_theme = "dark" if dark_enabled else "light"
        if new_theme != current_theme:
            st.session_state["theme"] = new_theme
            update_user_theme(user["id"], new_theme)
            st.rerun()

        if st.button("Sign Out", use_container_width=True):
            logout_student()
            st.rerun()

    # Top Header Bar
    top_left, top_right = st.columns([3.5, 1.5])
    with top_left:
        st.markdown(
            f"""
            <div class="top-header-bar">
                <div class="top-header-brand">
                    <span class="brand-pill-icon">🎓</span>
                    <span>AI Tutor</span>
                    <span style="opacity:0.5; font-weight:400;">/</span>
                    <span style="font-size:0.95rem; opacity:0.85;">{st.session_state['selected_nav']}</span>
                </div>
                <span style="font-size:0.82rem; opacity:0.8;">Adaptive BKT + Random Forest Engine</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with top_right:
        if role == "student":
            t1, t2 = st.columns(2)
            if t1.button("Quick Quiz", type="primary", use_container_width=True):
                st.session_state["selected_nav"] = "Adaptive Quiz"
                st.rerun()
            if t2.button("Profile", use_container_width=True):
                st.session_state["selected_nav"] = "Student Profile"
                st.rerun()
        elif role == "instructor":
            if st.button("Open Academic Workspace", type="primary", use_container_width=True):
                st.session_state["selected_nav"] = "Academic Workspace"
                st.rerun()
        else:
            if st.button("Open Admin Console", type="primary", use_container_width=True):
                st.session_state["selected_nav"] = "Admin Console"
                st.rerun()

    page = st.session_state["selected_nav"]
    if page == "Dashboard":
        if role == "student":
            render_dashboard(user)
        else:
            render_role_dashboard(user)
    elif page == "My Courses":
        render_courses(user)
    elif page == "Adaptive Quiz":
        render_quiz_module(user)
    elif page == "Learning Paths":
        render_recommendations(user)
    elif page == "Goals & Streaks":
        render_goals(user)
    elif page == "AI Tutor Assistant":
        render_tutor_chat(user)
    elif page == "Learning Resources":
        render_resources(user)
    elif page == "Analytics & ML Insights":
        render_analytics(user)
    elif page == "Student Profile":
        render_profile_settings(user)
    elif page in ("Academic Workspace", "Admin Console"):
        render_role_portal(user)

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
