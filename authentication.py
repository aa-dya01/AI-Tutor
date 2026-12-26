"""Student authentication, persistent sessions, and profile management."""

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import streamlit as st

import config
from database.db import (
    create_session,
    create_user,
    delete_session,
    get_student_profile,
    get_user_by_email,
    get_user_by_session_token,
    get_user_by_username,
    update_last_login,
    update_student_profile,
)
from utils.helpers import (
    generate_session_token,
    get_expiry_timestamp,
    hash_password,
    validate_email,
    validate_password,
    validate_username,
    verify_password,
)


def register_student(
    username: str,
    email: str,
    password: str,
    full_name: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str, Optional[int]]:
    """Validate inputs, hash password securely, and create a new student account."""
    ok_user, msg_user = validate_username(username)
    if not ok_user:
        return False, msg_user, None

    ok_email, msg_email = validate_email(email)
    if not ok_email:
        return False, msg_email, None

    ok_pw, msg_pw = validate_password(password)
    if not ok_pw:
        return False, msg_pw, None

    clean_name = (full_name or "").strip()
    if len(clean_name) < 2:
        return False, "Full name must be at least 2 characters.", None

    if get_user_by_username(username, db_path=db_path):
        return False, "Username is already taken.", None

    if get_user_by_email(email, db_path=db_path):
        return False, "An account with this email already exists.", None

    pw_hash = hash_password(password)
    user_id = create_user(
        username=username,
        email=email,
        password_hash=pw_hash,
        full_name=clean_name,
        db_path=db_path,
    )
    return True, "Account created successfully! You can now sign in.", user_id


def authenticate_student(
    username_or_email: str,
    password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str, Optional[Dict[str, Any]], Optional[str]]:
    """Verify credentials and issue a persistent session token."""
    identifier = (username_or_email or "").strip()
    if not identifier or not password:
        return False, "Please enter both username/email and password.", None, None

    user = get_user_by_username(identifier, db_path=db_path)
    if not user:
        user = get_user_by_email(identifier, db_path=db_path)

    if not user or not verify_password(password, user["password_hash"]):
        return False, "Invalid username/email or password.", None, None

    update_last_login(user["id"], db_path=db_path)
    token = generate_session_token()
    expires_at = get_expiry_timestamp(config.SESSION_EXPIRY_DAYS)
    create_session(user["id"], token, expires_at, db_path=db_path)
    return True, "Login successful.", user, token


def restore_session_user() -> Optional[Dict[str, Any]]:
    """Restore logged-in student from session_state or persistent URL session token."""
    if st.session_state.get("user"):
        return st.session_state["user"]

    token = st.session_state.get("session_token") or st.query_params.get("session")
    if isinstance(token, list):
        token = token[0] if token else None

    if token:
        user = get_user_by_session_token(token)
        if user:
            st.session_state["user"] = user
            st.session_state["session_token"] = token
            return user
        # Expired or invalid token
        if "session" in st.query_params:
            del st.query_params["session"]
    return None


def logout_student() -> None:
    """Invalidate persistent session token and clear Streamlit session state."""
    token = st.session_state.get("session_token") or st.query_params.get("session")
    if isinstance(token, list):
        token = token[0] if token else None
    if token:
        delete_session(token)
    for key in [
        "user",
        "session_token",
        "active_quiz",
        "last_quiz_result",
        "quiz_preset_topic_id",
        "quiz_preset_difficulty",
        "resource_preset_topic_id",
    ]:
        st.session_state.pop(key, None)
    if "session" in st.query_params:
        del st.query_params["session"]


def render_auth_page() -> None:
    """Render role-selectable sign-in and student registration interface."""
    st.markdown(
        """
        <div class="hero-banner">
            <h1>AI Tutor</h1>
            <p>Artificial Intelligence-Based Adaptive Learning System for Personalized Prediction & Intelligent Recommendations</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Choose your workspace")
    role_options = {
        "Student": ("student", "🎓", "Register, take adaptive quizzes, view progress, goals, and recommendations."),
        "Instructor": ("instructor", "🧑‍🏫", "Review learner progress, quiz activity, and export CSV reports."),
        "Administrator": ("admin", "🛡️", "Create staff accounts, manage roles, and view the account directory."),
    }
    if "login_role" not in st.session_state:
        st.session_state["login_role"] = "student"

    role_cols = st.columns(3, gap="medium")
    for col, (label, (role_value, icon, description)) in zip(role_cols, role_options.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"### {icon} {label}")
                st.caption(description)
                is_selected = st.session_state["login_role"] == role_value
                if st.button(
                    "Selected" if is_selected else f"Continue as {label}",
                    key=f"choose_role_{role_value}",
                    type="primary" if is_selected else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["login_role"] = role_value
                    st.rerun()

    selected_role = st.session_state["login_role"]
    selected_label = next(label for label, value in role_options.items() if value[0] == selected_role)
    st.info(f"Selected workspace: **{selected_label}**. Sign in below using an account provisioned for this role.")
    st.caption(
        "Student accounts can self-register. Instructor and Administrator accounts must be created by an administrator; "
        "the first administrator is created once from the VS Code terminal using `python create_admin.py`."
    )

    col_info, col_auth = st.columns([1.1, 1.2], gap="large")
    with col_info:
        with st.container(border=True):
            st.markdown("### Platform Capabilities")
            st.markdown(
                """
                - **Adaptive Quiz Engine**: Automatically adjusts question difficulty from live performance.
                - **Bayesian Knowledge Tracing (BKT)**: Tracks topic mastery after every question response.
                - **ML Performance Prediction**: Random Forest score prediction and Logistic Regression mastery prediction.
                - **Prerequisite-Aware Recommendations**: Identifies knowledge gaps and recommends foundational lessons.
                - **Interactive Analytics**: Score trajectories, topic mastery, and predicted-vs-actual performance.
                """
            )

    with col_auth:
        tab_login, tab_register = st.tabs(["Sign In", "Create Student Account"])
        with tab_login:
            st.markdown(f"#### Sign in as {selected_label}")
            with st.form("login_form", clear_on_submit=False):
                identifier = st.text_input("Username or Email", placeholder="Enter your username or email")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

            if submitted:
                ok, msg, user, token = authenticate_student(identifier, password)
                if ok and user and token:
                    actual_role = user.get("role", "student")
                    if actual_role != selected_role:
                        delete_session(token)
                        st.error(
                            f"This account belongs to the {actual_role.title()} role, not {selected_label}. "
                            f"Choose the {actual_role.title()} workspace above and sign in again."
                        )
                    else:
                        st.session_state["user"] = user
                        st.session_state["session_token"] = token
                        st.query_params["session"] = token
                        profile = get_student_profile(user["id"])
                        if profile:
                            st.session_state["theme"] = profile.get("theme_preference", "dark")
                        st.success(f"{selected_label} sign-in successful.")
                        st.rerun()
                else:
                    st.error(msg)

            if selected_role == "admin":
                st.warning(
                    "First-time setup: stop Streamlit in VS Code, run `python create_admin.py` "
                    "from the AI_TUTOR_SEPM_Enhanced project folder, create the admin account, "
                    "then restart Streamlit and sign in here."
                )
            elif selected_role == "instructor":
                st.info("Instructor accounts are created by an Administrator in Admin Console → Staff & roles.")

        with tab_register:
            with st.form("register_form", clear_on_submit=False):
                full_name = st.text_input("Full Name", placeholder="e.g. Anish Kumar")
                username = st.text_input("Username", placeholder="3-30 letters, numbers, or _")
                email = st.text_input("Email Address", placeholder="student@university.edu")
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Min 6 characters, include letter & number",
                )
                confirm_pw = st.text_input("Confirm Password", type="password")
                reg_submit = st.form_submit_button(
                    "Create Student Account", type="primary", use_container_width=True
                )
            if reg_submit:
                if password != confirm_pw:
                    st.error("Passwords do not match.")
                else:
                    ok, msg, _uid = register_student(username, email, password, full_name)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)


def render_profile_settings(user: Dict[str, Any]) -> None:
    """Render Student Profile & Learning Preferences editor."""
    st.markdown("## Student Learning Profile")
    profile = get_student_profile(user["id"]) or {}

    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        with c1:
            grade_options = [
                "High School",
                "Undergraduate (1st-2nd Year)",
                "Undergraduate (3rd-4th Year)",
                "Postgraduate",
                "Self-Learner",
            ]
            curr_grade = profile.get("grade_level", "Undergraduate (3rd-4th Year)")
            if curr_grade not in grade_options:
                grade_options.append(curr_grade)
            grade_level = st.selectbox(
                "Academic Level",
                grade_options,
                index=grade_options.index(curr_grade),
            )

            styles = ["Balanced", "Visual", "Practice-First", "Reading/Notes"]
            curr_style = profile.get("learning_style", "Balanced")
            learning_style = st.selectbox(
                "Learning Style",
                styles,
                index=styles.index(curr_style) if curr_style in styles else 0,
            )

            diffs = list(config.DIFFICULTY_LEVELS)
            curr_diff = profile.get("preferred_difficulty", "beginner")
            preferred_difficulty = st.selectbox(
                "Starting Difficulty Preference",
                diffs,
                index=diffs.index(curr_diff) if curr_diff in diffs else 0,
                format_func=lambda x: x.title(),
            )

        with c2:
            target_score = st.slider(
                "Target Academic Score (%)",
                min_value=50,
                max_value=100,
                value=int(profile.get("target_score", 85)),
            )
            study_hours = st.number_input(
                "Weekly Study Hours",
                min_value=1.0,
                max_value=60.0,
                value=float(profile.get("study_hours_per_week", 6.0)),
                step=0.5,
            )
            daily_goal_minutes = st.number_input(
                "Daily Study Goal (minutes)",
                min_value=15,
                max_value=360,
                value=int(profile.get("daily_goal_minutes", 60)),
                step=15,
            )
            themes = ["dark", "light"]
            curr_theme = profile.get("theme_preference", "dark")
            theme_preference = st.selectbox(
                "Interface Theme",
                themes,
                index=themes.index(curr_theme) if curr_theme in themes else 0,
                format_func=lambda x: f"{x.title()} Mode",
            )

        bio = st.text_area(
            "Learning Goals / Notes",
            value=profile.get("bio", ""),
            placeholder="e.g., Preparing for 3rd-year CSE AIML exams and DSA interviews.",
        )
        saved = st.form_submit_button("Save Profile", type="primary")

    if saved:
        update_student_profile(
            user_id=user["id"],
            grade_level=grade_level,
            learning_style=learning_style,
            target_score=target_score,
            study_hours_per_week=study_hours,
            preferred_difficulty=preferred_difficulty,
            theme_preference=theme_preference,
            bio=bio,
            daily_goal_minutes=int(daily_goal_minutes),
        )
        st.session_state["theme"] = theme_preference
        st.success("Student profile updated and persisted to SQLite.")
        st.rerun()
