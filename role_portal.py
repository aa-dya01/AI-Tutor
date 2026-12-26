"""Instructor and administrator workspaces for academic oversight."""
from typing import Any, Dict

import pandas as pd
import streamlit as st

from database.db import db_session, create_user, get_user_by_email, get_user_by_username
from utils.helpers import hash_password, validate_email, validate_password, validate_username


def get_role_navigation(role: str) -> list[str]:
    """Return only the navigation entries permitted for an account role."""
    if role == "student":
        return [
            "Dashboard", "My Courses", "Adaptive Quiz", "Learning Paths",
            "Goals & Streaks", "AI Tutor Assistant", "Learning Resources",
            "Analytics & ML Insights", "Student Profile",
        ]
    if role == "instructor":
        return ["Dashboard", "Academic Workspace"]
    if role == "admin":
        return ["Dashboard", "Admin Console"]
    return []


def _require_role(user: Dict[str, Any], allowed: tuple[str, ...]) -> bool:
    role = user.get("role", "student")
    if role not in allowed:
        st.error("You do not have permission to open this workspace.")
        return False
    return True


def _overview_data() -> dict:
    with db_session() as conn:
        students = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role='student'"
        ).fetchone()[0]
        instructors = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role='instructor'"
        ).fetchone()[0]
        courses = conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
        attempts = conn.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0]
        average = conn.execute("SELECT AVG(score_pct) FROM quiz_attempts").fetchone()[0]
        learners = conn.execute("""
            SELECT u.id, u.full_name, u.username, u.email,
                   COUNT(q.id) AS quiz_attempts,
                   ROUND(AVG(q.score_pct), 1) AS average_score,
                   MAX(q.attempted_at) AS last_activity
            FROM users u LEFT JOIN quiz_attempts q ON q.user_id=u.id
            WHERE u.role='student'
            GROUP BY u.id ORDER BY last_activity DESC, u.full_name
        """).fetchall()
        recent = conn.execute("""
            SELECT u.full_name, s.name AS subject, t.name AS topic,
                   q.score_pct, q.attempted_at
            FROM quiz_attempts q
            JOIN users u ON u.id=q.user_id
            JOIN subjects s ON s.id=q.subject_id
            JOIN topics t ON t.id=q.topic_id
            ORDER BY q.attempted_at DESC LIMIT 15
        """).fetchall()
        users = conn.execute(
            "SELECT id, full_name, username, email, role, created_at, last_login FROM users ORDER BY created_at DESC"
        ).fetchall()
    return {
        "students": students, "instructors": instructors, "courses": courses,
        "attempts": attempts, "average": average or 0,
        "learners": [dict(r) for r in learners],
        "recent": [dict(r) for r in recent], "users": [dict(r) for r in users],
    }


def _create_staff_account() -> None:
    with st.form("staff_account_form", clear_on_submit=True):
        st.markdown("#### Create staff account")
        name = st.text_input("Full name")
        username = st.text_input("Username")
        email = st.text_input("Email")
        password = st.text_input("Temporary password", type="password")
        role = st.selectbox("Role", ["instructor", "admin"])
        submitted = st.form_submit_button("Create account", type="primary")
    if submitted:
        ok_u, msg_u = validate_username(username)
        ok_e, msg_e = validate_email(email)
        ok_p, msg_p = validate_password(password)
        if not ok_u:
            st.error(msg_u)
        elif not ok_e:
            st.error(msg_e)
        elif not ok_p:
            st.error(msg_p)
        elif len(name.strip()) < 2:
            st.error("Enter a full name with at least two characters.")
        elif get_user_by_username(username) or get_user_by_email(email):
            st.error("That username or email is already registered.")
        else:
            create_user(username, email, hash_password(password), name.strip(), role=role)
            st.success(f"{role.title()} account created. Share the temporary password securely.")


def _manage_roles(current_user_id: int, users: list[dict]) -> None:
    st.markdown("#### User role management")
    editable = [u for u in users if u["id"] != current_user_id]
    if not editable:
        st.info("No other accounts are available yet.")
        return
    labels = {f"{u['full_name']} (@{u['username']}) — {u['role']}": u for u in editable}
    selected_label = st.selectbox("Select account", list(labels))
    selected = labels[selected_label]
    new_role = st.selectbox(
        "Assign role", ["student", "instructor", "admin"],
        index=["student", "instructor", "admin"].index(selected["role"]),
        key=f"role_{selected['id']}",
    )
    if st.button("Save role", type="primary", key="save_role"):
        with db_session() as conn:
            conn.execute("UPDATE users SET role=? WHERE id=?", (new_role, selected["id"]))
        st.success("Role updated. The user should sign out and sign in again.")
        st.rerun()


def render_role_dashboard(user: Dict[str, Any]) -> None:
    """Render a dedicated landing dashboard for instructor and administrator accounts."""
    role = user.get("role", "student")
    if not _require_role(user, ("instructor", "admin")):
        return

    data = _overview_data()
    is_admin = role == "admin"
    st.title("Administrator Dashboard" if is_admin else "Instructor Dashboard")
    st.caption(
        "Manage platform access and monitor academic activity."
        if is_admin else
        "Monitor learner progress, review quiz activity, and export academic reports."
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Registered students", data["students"])
    m2.metric("Courses", data["courses"])
    m3.metric("Quiz attempts", data["attempts"])
    m4.metric("Average quiz score", f"{data['average']:.1f}%")

    st.markdown("### Your workspace")
    if is_admin:
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.container(border=True):
                st.markdown("#### 👥 User directory")
                st.write(f"{len(data['users'])} total accounts are registered.")
                st.caption("Review account names, email addresses, roles, and login activity.")
                if st.button("Open user directory", key="admin_dash_directory", use_container_width=True):
                    st.session_state["selected_nav"] = "Admin Console"
                    st.rerun()
        with c2:
            with st.container(border=True):
                st.markdown("#### 🛡️ Staff & roles")
                st.write(f"{data['instructors']} instructor account(s) currently exist.")
                st.caption("Create instructor accounts and assign student, instructor, or admin roles.")
                if st.button("Manage staff & roles", key="admin_dash_roles", type="primary", use_container_width=True):
                    st.session_state["selected_nav"] = "Admin Console"
                    st.rerun()
        with c3:
            with st.container(border=True):
                st.markdown("#### 📊 Platform activity")
                st.write("Review recent quiz submissions and overall learner outcomes.")
                st.caption("Use aggregated academic data; student passwords are never shown.")
                if st.button("View platform activity", key="admin_dash_activity", use_container_width=True):
                    st.session_state["selected_nav"] = "Admin Console"
                    st.rerun()
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            with st.container(border=True):
                st.markdown("#### 🎓 Learner progress")
                st.write(f"{data['students']} student account(s) are available for academic review.")
                st.caption("Review quiz totals, average scores, and recent learner activity.")
                if st.button("Review learners", key="instructor_dash_learners", type="primary", use_container_width=True):
                    st.session_state["selected_nav"] = "Academic Workspace"
                    st.rerun()
        with c2:
            with st.container(border=True):
                st.markdown("#### 📝 Recent quiz activity")
                st.write(f"{len(data['recent'])} recent quiz record(s) are shown in the workspace.")
                st.caption("Track course and topic performance from submitted quizzes.")
                if st.button("View quiz activity", key="instructor_dash_activity", use_container_width=True):
                    st.session_state["selected_nav"] = "Academic Workspace"
                    st.rerun()
        with c3:
            with st.container(border=True):
                st.markdown("#### 📥 Learner reports")
                st.write("Export an aggregated learner progress report as CSV.")
                st.caption("Useful for academic reviews and project demonstrations.")
                if st.button("Open reports", key="instructor_dash_reports", use_container_width=True):
                    st.session_state["selected_nav"] = "Academic Workspace"
                    st.rerun()

    st.markdown("### Latest academic activity")
    if data["recent"]:
        activity = pd.DataFrame(data["recent"]).rename(columns={
            "full_name": "Student", "subject": "Course", "topic": "Topic",
            "score_pct": "Score (%)", "attempted_at": "Submitted at",
        })
        st.dataframe(activity.head(8), use_container_width=True, hide_index=True)
    else:
        st.info("No quiz submissions yet. Activity will appear here after students complete quizzes.")

    if is_admin:
        st.info("Administrator access includes account management. Use **Admin Console** to create instructor accounts and assign roles.")
    else:
        st.info("Instructor access is limited to academic oversight. Account creation and role assignment are reserved for administrators.")


def render_role_portal(user: Dict[str, Any]) -> None:
    """Render role-aware instructor or administrator workspace."""
    role = user.get("role", "student")
    if not _require_role(user, ("instructor", "admin")):
        return
    data = _overview_data()
    st.title("Academic Workspace" if role == "instructor" else "Platform Administration")
    st.caption("Review learner progress and quiz outcomes. Student passwords and private profile fields are never displayed.")

    metrics = st.columns(4)
    metrics[0].metric("Students", data["students"])
    metrics[1].metric("Courses", data["courses"])
    metrics[2].metric("Quiz attempts", data["attempts"])
    metrics[3].metric("Average quiz score", f"{data['average']:.1f}%")

    tab_labels = ["Learner overview", "Recent quiz activity"]
    if role == "admin":
        tab_labels.extend(["User directory", "Staff & roles"])
    tabs = st.tabs(tab_labels)
    with tabs[0]:
        st.subheader("Student progress overview")
        if data["learners"]:
            frame = pd.DataFrame(data["learners"]).rename(columns={
                "full_name": "Student", "username": "Username", "email": "Email",
                "quiz_attempts": "Quiz attempts", "average_score": "Average score (%)",
                "last_activity": "Last activity", "id": "Student ID",
            })
            st.dataframe(frame, use_container_width=True, hide_index=True)
            st.download_button("Download learner report (CSV)", frame.to_csv(index=False).encode("utf-8"),
                               file_name="ai_tutor_learner_report.csv", mime="text/csv")
        else:
            st.info("No student accounts have registered yet.")
        st.caption(f"Active instructor accounts: {data['instructors']}")
    with tabs[1]:
        st.subheader("Latest quiz attempts")
        if data["recent"]:
            recent = pd.DataFrame(data["recent"]).rename(columns={
                "full_name": "Student", "subject": "Course", "topic": "Topic",
                "score_pct": "Score (%)", "attempted_at": "Submitted at",
            })
            st.dataframe(recent, use_container_width=True, hide_index=True)
        else:
            st.info("Quiz activity will appear here after students complete quizzes.")
    if role == "admin":
        with tabs[2]:
            st.subheader("Registered accounts")
            directory = pd.DataFrame(data["users"]).drop(columns=["id"], errors="ignore")
            st.dataframe(directory, use_container_width=True, hide_index=True)
        with tabs[3]:
            _create_staff_account()
            st.divider()
            _manage_roles(user["id"], data["users"])
